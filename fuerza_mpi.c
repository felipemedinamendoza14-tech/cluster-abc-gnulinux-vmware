/*
 * fuerza_mpi.c - Busqueda de una contrasena por fuerza bruta, repartida con MPI
 *
 * El proceso 0 recibe una contrasena (1 a 6 letras minusculas), calcula su
 * huella (hash FNV-1a de 64 bits) y solo reparte la huella: ningun proceso
 * conoce la contrasena. Cada proceso prueba combinaciones (a, b, ..., z, aa,
 * ab, ..., zzzzzz), les calcula la huella y la compara.
 *
 * Reparto: el espacio de combinaciones se corta en bloques de BLOQUE
 * candidatos. En la ronda r, el proceso p prueba el bloque r*size + p.
 * Al terminar cada ronda todos comparan resultados con MPI_Allreduce:
 * en cuanto uno la encuentra, todos se detienen.
 *
 * Compilar:  mpicc fuerza_mpi.c -o fuerza_mpi
 * Ejecutar:  lamboot -v clusterhosts
 *            mpirun -np 4 ./fuerza_mpi zorros
 */
#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <ifaddrs.h>
#include <netinet/in.h>
#include <arpa/inet.h>

#define MAXLEN  6          /* hasta 6 letras: 321 272 406 combinaciones */
#define BLOQUE  1000000L   /* candidatos por proceso en cada ronda */

typedef unsigned long long u64;

/* Huella FNV-1a de 64 bits */
static u64 huella(const char *s, int len)
{
    u64 h = 1469598103934665603ULL;
    int i;
    for (i = 0; i < len; i++) {
        h ^= (unsigned char)s[i];
        h *= 1099511628211ULL;
    }
    return h;
}

/* Convierte un numero de candidato (0 = "a") a su texto y regresa su largo */
static int candidato(long k, char *s)
{
    long cuantos = 26;
    int len = 1, i;
    while (k >= cuantos) { k -= cuantos; cuantos *= 26; len++; }
    for (i = len - 1; i >= 0; i--) { s[i] = 'a' + (char)(k % 26); k /= 26; }
    s[len] = '\0';
    return len;
}

/* Pasa al siguiente candidato: "az" -> "ba", "zz" -> "aaa" */
static int siguiente(char *s, int len)
{
    int i = len - 1;
    while (i >= 0 && s[i] == 'z') { s[i] = 'a'; i--; }
    if (i >= 0) { s[i]++; return len; }
    s[len] = 'a'; s[len + 1] = '\0';   /* todas eran z: crece una letra */
    return len + 1;
}

/* IP 192.168.0.x de la red interna del cluster */
static void ip_cluster(char *buf, size_t n)
{
    struct ifaddrs *ifa, *p;
    strncpy(buf, "?", n);
    if (getifaddrs(&ifa) != 0) return;
    for (p = ifa; p; p = p->ifa_next)
        if (p->ifa_addr && p->ifa_addr->sa_family == AF_INET) {
            const char *ip = inet_ntoa(((struct sockaddr_in *)p->ifa_addr)->sin_addr);
            if (strncmp(ip, "192.168.0.", 10) == 0) { strncpy(buf, ip, n); break; }
        }
    freeifaddrs(ifa);
}

int main(int argc, char *argv[])
{
    int rank, size, i, len, ok = 1, quien = -1, mio = -1;
    long total = 0, potencia = 1, ronda, inicio, fin, k, encontrado = -1, mi_hallazgo = -1;
    long probados = 0, todos = 0;
    unsigned int partes[2];
    u64 objetivo;
    double t0, t1, mi_t;
    char host[64], ip[32], s[MAXLEN + 2];

    MPI_Init(&argc, &argv);
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);
    gethostname(host, sizeof(host));
    ip_cluster(ip, sizeof(ip));

    for (i = 1; i <= MAXLEN; i++) { potencia *= 26; total += potencia; }

    /* El proceso 0 valida la contrasena y reparte solo su huella */
    if (rank == 0) {
        const char *clave = argc > 1 ? argv[1] : "";
        len = (int)strlen(clave);
        if (len < 1 || len > MAXLEN) ok = 0;
        for (i = 0; i < len; i++) if (clave[i] < 'a' || clave[i] > 'z') ok = 0;
        if (!ok) {
            printf("Uso: mpirun -np N ./fuerza_mpi <contrasena de 1 a %d letras minusculas>\n", MAXLEN);
        } else {
            objetivo = huella(clave, len);
            partes[0] = (unsigned int)(objetivo >> 32);
            partes[1] = (unsigned int)(objetivo & 0xFFFFFFFFu);
            printf("Huella a romper (FNV-1a 64 bits): %08x%08x\n", partes[0], partes[1]);
            printf("Espacio de busqueda: %ld combinaciones (a ... zzzzzz) entre %d procesos\n", total, size);
            printf("--------------------------------------------------------------\n");
            fflush(stdout);
        }
    }
    MPI_Bcast(&ok, 1, MPI_INT, 0, MPI_COMM_WORLD);
    if (!ok) { MPI_Finalize(); return 1; }
    MPI_Bcast(partes, 2, MPI_UNSIGNED, 0, MPI_COMM_WORLD);
    objetivo = ((u64)partes[0] << 32) | partes[1];

    MPI_Barrier(MPI_COMM_WORLD);
    t0 = MPI_Wtime();

    for (ronda = 0; encontrado < 0; ronda++) {
        inicio = (ronda * size + rank) * BLOQUE;
        if (ronda * size * BLOQUE >= total) break;          /* ya se recorrio todo */
        if (inicio < total) {
            fin = inicio + BLOQUE < total ? inicio + BLOQUE : total;
            len = candidato(inicio, s);
            for (k = inicio; k < fin; k++) {
                if (huella(s, len) == objetivo) { mi_hallazgo = k; break; }
                len = siguiente(s, len);
            }
            probados += (mi_hallazgo >= 0 ? mi_hallazgo + 1 : fin) - inicio;
        }
        /* Todos comparan: si alguien la encontro, todos paran */
        MPI_Allreduce(&mi_hallazgo, &encontrado, 1, MPI_LONG, MPI_MAX, MPI_COMM_WORLD);
    }
    mi_t = MPI_Wtime() - t0;

    mio = mi_hallazgo >= 0 ? rank : -1;
    MPI_Allreduce(&mio, &quien, 1, MPI_INT, MPI_MAX, MPI_COMM_WORLD);
    MPI_Reduce(&probados, &todos, 1, MPI_LONG, MPI_SUM, 0, MPI_COMM_WORLD);

    /* Cada proceso reporta su trabajo, en orden de rango */
    for (i = 0; i < size; i++) {
        if (i == rank) {
            printf("Proceso %d de %d en %-8s (%s): %10ld combinaciones probadas, %.3f s%s\n",
                   rank, size, host, ip, probados, mi_t,
                   rank == quien ? "   <-- LA ENCONTRO" : "");
            fflush(stdout);
        }
        MPI_Barrier(MPI_COMM_WORLD);
    }
    t1 = MPI_Wtime();

    if (rank == 0) {
        printf("--------------------------------------------------------------\n");
        if (encontrado >= 0) {
            candidato(encontrado, s);
            printf("Contrasena encontrada: \"%s\"  (combinacion numero %ld)\n", s, encontrado + 1);
        } else {
            printf("No se encontro la contrasena.\n");
        }
        printf("Combinaciones probadas en total: %ld   Procesos = %d\n", todos, size);
        printf("Tiempo total = %.3f s   (%.1f millones de combinaciones por segundo)\n",
               t1 - t0, todos / (t1 - t0) / 1e6);
    }

    MPI_Finalize();
    return 0;
}
