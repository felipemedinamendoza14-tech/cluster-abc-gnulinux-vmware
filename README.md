# Clúster Beowulf con ABC GNU/Linux en VMware Workstation

Práctica 4.2 de **Arquitectura de Computadoras (SCD-1003)**, Tema 4: Procesamiento Paralelo. Instituto Tecnológico de Colima, diciembre de 2026.

Se arma un clúster Beowulf virtualizado con **ABC GNU/Linux 1.0rev2** (*Automated Beowulf Cluster*) en **VMware Workstation Pro 26** sobre Windows 11. Tiene un nodo maestro instalado en disco y dos nodos de cómputo **sin disco** que arrancan por **PXE** desde el maestro. Se comprueba con un cálculo de π distribuido con **MPI** (LAM/MPI 7.1.2).

📄 Reporte completo: [`Reporte-Practica-4.2-Cluster-ABC.pdf`](Reporte-Practica-4.2-Cluster-ABC.pdf)

![Topología](reporte/topologia.png)

## Resultado

Cálculo de π con 600 000 000 de intervalos:

| Procesos | Nodos | Tiempo | Aceleración | Eficiencia |
|---|---|---|---|---|
| 1 | master | 5.378 s | 1.00× | 100 % |
| 3 | master, node3, node4 | **1.828 s** | **2.94×** | **98 %** |

![mpirun](capturas/27-mpirun-pi-1-vs-3-procesos.png)

## Equipo anfitrión

| | |
|---|---|
| Equipo | Laptop MACHENIKE L16P |
| CPU | AMD Ryzen 7 7735H, 8 núcleos / 16 hilos, AMD-V |
| RAM | 24 GB |
| SO | Windows 11 Pro 64 bits (10.0.26200) |
| Hipervisor | VMware Workstation Pro 26.0.0 |
| ISO | `ABC_GNULinux_1.0rev2_x86.iso`, MD5 `8372589d7a54a602094255862b60aa1e` |

## Topología

| VM | vCPU / RAM / disco | Adaptadores | IP | Hostname |
|---|---|---|---|---|
| ABC-Master | 2 / 2048 MB / 20 GB IDE | 1: Segmento LAN "ClusterABC" (eth0)<br>2: NAT VMnet8 (eth1) | 192.168.0.1 fija<br>192.168.118.132 (DHCP de VMware) | master |
| ABC-Nodo1 | 1 / 1024 MB / sin disco | 1: Segmento LAN, PXE primero | 192.168.0.3 (DHCP del maestro) | node3 |
| ABC-Nodo2 | 1 / 1024 MB / sin disco | 1: Segmento LAN, PXE primero | 192.168.0.4 (DHCP del maestro) | node4 |

- La red interna es un **segmento LAN de VMware** (`connectionType = "pvn"`). No tiene conexión con el anfitrión ni DHCP propio, así que el único servidor DHCP de esa red es el maestro.
- Las tarjetas son Intel **E1000**; su ROM de VMware incluye el arranque PXE.
- Las MAC son estáticas: `00:50:56:3A:BC:01/02` (maestro), `:11` y `:12` (nodos).
- ABC trae fija la red **192.168.0.0/24 en eth0** (primer adaptador) y usa eth1 para Internet. Por eso no se usó el 192.168.100.0/24 del enunciado.

Servicios del maestro:

| Servicio | Detalle |
|---|---|
| DHCP | `dhcpd3`, rango .2-.254, `filename "pxelinux.0"` |
| TFTP | `in.tftpd`, `/tftpboot` (pxelinux.0, kernel 2.6.27-17, initrd) |
| NFS | `/node/nfs/node` (raíz de los nodos) y `/home/master` |
| SSH | sin contraseña hacia los nodos |
| MPI | LAM/MPI 7.1.2 |
| Monitoreo | Ganglia en http://localhost/ganglia |

## Estructura del repositorio

```
├── Reporte-Practica-4.2-Cluster-ABC.pdf   reporte técnico final
├── pi_mpi.c                               programa MPI (cálculo de π)
├── fuerza_mpi.c                           programa MPI (búsqueda de contraseña por fuerza bruta)
├── capturas/                              evidencias numeradas (00-30)
├── reporte/
│   ├── reporte.html                       plantilla del reporte
│   ├── datos.json                         portada y conclusión
│   ├── generar.py                         arma el HTML final y lo imprime a PDF con Chrome
│   ├── topologia.drawio                   diagrama editable (diagrams.net)
│   └── topologia.svg / .png               diagrama exportado
├── vm/                                    .vmx de las 3 máquinas virtuales
└── scripts/
    ├── maestro/                           se ejecutan dentro del maestro ABC
    │   ├── aplicar-ajustes.sh             hostname por nodo, /etc/hosts, zona horaria
    │   ├── rc.local.nodos                 → /node/nfs/node/etc/rc.local
    │   └── servicios.sh, dhcp.sh, nodos.sh   evidencias para las capturas
    └── anfitrion/                         herramientas usadas desde Windows
        ├── cluster.ps1                    arranca / apaga / estado del clúster con un comando
        ├── vnc.py                         cliente VNC mínimo (teclado, ratón y capturas de la VM)
        ├── win.ps1                        trae al frente y captura la ventana de VMware
        ├── crop_summary.py                recorta el resumen de hardware de VMware
        └── make_drawio.py                 genera topologia.drawio
```

## Procedimiento

### 1. Crear las VMs en VMware

Los archivos de configuración completos están en [`vm/`](vm). Lo esencial:

```
ABC-Master: memsize 2048, numvcpus 2, disco IDE 20 GB, CD con la ISO
            ethernet0 = pvn (segmento LAN, e1000)   ethernet1 = nat (e1000)
            bios.bootOrder = "cdrom,hdd"  (después de instalar: "hdd,cdrom")
ABC-Nodo1/2: memsize 1024, numvcpus 1, SIN disco
            ethernet0 = pvn (mismo segmento LAN, e1000)
            bios.bootOrder = "ethernet0"   (PXE primero)
Las tres:   rtc.diffFromUTC = "0"   (reloj en UTC, ver bitácora)
```

El disco del maestro se crea con:

```
vmware-vdiskmanager -c -s 20GB -a ide -t 0 ABC-Master.vmdk
```

### 2. Instalar ABC en el maestro

1. Arranca desde la ISO. En el menú `boot:` escribe `install`.
2. En el instalador elige idioma Español, zona America/Mexico_City y teclado Latin American, y usa todo el disco.
3. Pon **usuario `master`, contraseña `master` y equipo `master`**. ABC lo exige así.
4. Reinicia con el orden de arranque `hdd,cdrom` y la ISO desconectada.

### 3. Ajustes antes de encender los nodos

Desde el maestro:

```
sh scripts/maestro/aplicar-ajustes.sh
```

El script hace tres cambios y guarda los originales como `.orig`:

- **Hostname único por nodo** (`node<último octeto>`). Los nodos comparten raíz NFS y LAM/MPI guarda su sesión por hostname; con el mismo nombre se pisan.
- **`/etc/hosts`** con master y node2…node20. El `resolv.conf` de ABC apunta a DNS de España que no se alcanzan.
- **Zona horaria de los nodos**: America/Mexico_City (venía Europe/Madrid).

### 4. Encender los nodos por PXE

Cada nodo pide su IP por DHCP, descarga `pxelinux.0`, el kernel y el initrd por TFTP, y monta `/` por NFS. Al arrancar se registra en `~/clusterhosts`.

```
cat ~/clusterhosts        # 192.168.0.1, 192.168.0.3, 192.168.0.4
```

### 5. Prueba MPI

```
lamboot -v ~/clusterhosts
lamnodes                          # n0 master, n1 node3, n2 node4
mpicc pi_mpi.c -o pi_mpi -lm
mpirun -np 1 ./pi_mpi 600000000
mpirun -np 3 ./pi_mpi 600000000
```

## Arrancar y apagar el clúster con un comando

[`scripts/anfitrion/cluster.ps1`](scripts/anfitrion/cluster.ps1) hace todo desde Windows, igual que el `cluster.sh` del repositorio de referencia:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\anfitrion\cluster.ps1 arranca
```

- `arranca`: enciende el maestro y espera a que responda por SSH. Limpia `~/clusterhosts`, enciende los dos nodos por PXE y espera a que los 3 equipos queden registrados.
- `estado`: muestra qué VMs están encendidas y el contenido de `~/clusterhosts`.
- `apaga`: detiene LAM y apaga los nodos y luego el maestro desde el sistema operativo. Si alguna VM sigue encendida después de 60 s, la apaga a la fuerza.
- `-SinVentana`: arranca las VMs sin abrir la ventana de VMware.

Después de `arranca`, en la terminal del maestro: `lamboot -v ~/clusterhosts`, `lamnodes`, `mpirun -np 3 ./pi_mpi 600000000`.

## Bitácora de incidencias

1. **El orden de adaptadores y la red no coinciden con el enunciado.**
   - Causa: ABC usa 192.168.0.0/24 en el primer adaptador y la segunda tarjeta para Internet.
   - Solución: Adaptador 1 en el segmento LAN y Adaptador 2 en NAT.
2. **El reloj iba 6 horas desfasado.**
   - Causa: VMware entrega el RTC en hora local y Ubuntu lo lee como UTC.
   - Solución: `rtc.diffFromUTC = "0"` en los `.vmx`.
3. **Archivos de configuración vaciados.**
   - Causa: `echo pass | sudo -S tee archivo <<EOF` mandó la contraseña a `tee`. Además `cp -n` no existe en el coreutils de 2009, así que no hubo respaldos.
   - Solución: escribir en un archivo temporal y copiar con `sudo cp`.
4. **`lamboot … | tail` nunca terminaba.**
   - Causa: el `lamd` local heredaba la tubería y la mantenía abierta.
   - Solución: redirigir la salida de `lamboot` a un archivo.
5. **Nodos con el mismo hostname.**
   - Causa: al compartir la raíz NFS todos se llamaban `node`.
   - Solución: `rc.local.nodos`.

Otra nota técnica: VMware no acepta clics ni teclas simulados dentro de la consola de la VM. Por eso las VMs se manejaron con el servidor VNC integrado de VMware (`RemoteDisplay.vnc.enabled`, solo en 127.0.0.1) y [`scripts/anfitrion/vnc.py`](scripts/anfitrion/vnc.py). Ese servidor VNC traduce *keysyms* a *scancodes* US sin agregar Shift, así que el script envía Shift explícito para `_ * | ~ :` y los demás símbolos con Shift.

## Regenerar el reporte

Edita `reporte/datos.json` (portada y conclusión) y ejecuta:

```
python reporte/generar.py
```

Se necesita Google Chrome; el script lo usa en modo *headless* para imprimir el PDF.

## Créditos

- ABC GNU/Linux: Iker Castaños Chavarri, Dpto. de Ingeniería de Sistemas y Automática, UPV/EHU.
- Referencia consultada: [DuranEmilio/cluster-abc-gnulinux](https://github.com/DuranEmilio/cluster-abc-gnulinux). Es la misma práctica hecha con QEMU en macOS.
