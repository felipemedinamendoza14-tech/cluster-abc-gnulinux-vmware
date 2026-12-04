/*
 * pi_mpi.c - Calculo distribuido de PI con MPI (regla del punto medio)
 *
 *   PI = integral de 0 a 1 de 4/(1+x^2) dx
 *
 * Los n intervalos se reparten de forma ciclica entre los procesos:
 * el proceso r suma los intervalos r, r+p, r+2p, ...
 * El proceso 0 difunde n (MPI_Bcast) y recoge las sumas parciales
 * (MPI_Reduce). Cada proceso reporta su hostname e IP del cluster.
 *
 * Compilar:  mpicc pi_mpi.c -o pi_mpi
 * Ejecutar:  lamboot -v ~/clusterhosts
 *            mpirun -np 3 ./pi_mpi 60000000
 */
#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <unistd.h>
#include <ifaddrs.h>
#include <netinet/in.h>
#include <arpa/inet.h>

#define PI_REAL 3.141592653589793238462643

/* Devuelve la IP 192.168.0.x de la red interna del cluster */
static void ip_cluster(char *buf, size_t len)
{
    struct ifaddrs *ifa, *p;
    strncpy(buf, "?", len);
    if (getifaddrs(&ifa) != 0) return;
    for (p = ifa; p; p = p->ifa_next) {
        if (p->ifa_addr && p->ifa_addr->sa_family == AF_INET) {
            const char *ip = inet_ntoa(((struct sockaddr_in *)p->ifa_addr)->sin_addr);
            if (strncmp(ip, "192.168.0.", 10) == 0) { strncpy(buf, ip, len); break; }
        }
    }
    freeifaddrs(ifa);
}

int main(int argc, char *argv[])
{
    int rank, size, i;
    long n = 20000000, k, mis_intervalos = 0;
    double h, x, suma = 0.0, mi_pi, pi, t0, t1, mi_t;
    char host[64], ip[32];

    MPI_Init(&argc, &argv);
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    gethostname(host, sizeof(host));
    ip_cluster(ip, sizeof(ip));

    if (rank == 0 && argc > 1) n = atol(argv[1]);
    MPI_Barrier(MPI_COMM_WORLD);
    t0 = MPI_Wtime();

    MPI_Bcast(&n, 1, MPI_LONG, 0, MPI_COMM_WORLD);

    h = 1.0 / (double)n;
    for (k = rank; k < n; k += size) {
        x = h * ((double)k + 0.5);
        suma += 4.0 / (1.0 + x * x);
        mis_intervalos++;
    }
    mi_pi = h * suma;
    mi_t = MPI_Wtime() - t0;

    /* Cada proceso reporta su parte, en orden de rango */
    for (i = 0; i < size; i++) {
        if (i == rank) {
            printf("Proceso %d de %d en %-8s (%s): %ld intervalos, suma parcial = %.12f, %.3f s\n",
                   rank, size, host, ip, mis_intervalos, mi_pi, mi_t);
            fflush(stdout);
        }
        MPI_Barrier(MPI_COMM_WORLD);
    }

    MPI_Reduce(&mi_pi, &pi, 1, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);
    t1 = MPI_Wtime();

    if (rank == 0) {
        printf("--------------------------------------------------------------\n");
        printf("PI calculado = %.16f\n", pi);
        printf("PI real      = %.16f\n", PI_REAL);
        printf("Error        = %.3e\n", fabs(pi - PI_REAL));
        printf("Intervalos   = %ld   Procesos = %d\n", n, size);
        printf("Tiempo total = %.3f s\n", t1 - t0);
    }

    MPI_Finalize();
    return 0;
}
