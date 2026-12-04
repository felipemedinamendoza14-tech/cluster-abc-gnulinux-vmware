"""Generate topologia.drawio (native draw.io shapes) mirroring topologia.svg."""
import sys
from xml.sax.saxutils import escape

out = sys.argv[1]
cells = []
n = [1]


def nid():
    n[0] += 1
    return 'c%d' % n[0]


def box(x, y, w, h, html, style):
    i = nid()
    cells.append('<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1"><mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/></mxCell>'
                 % (i, escape(html, {'"': '&quot;'}), style, x, y, w, h))
    return i


def edge(a, b, label, color, extra=''):
    i = nid()
    cells.append('<mxCell id="%s" value="%s" style="endArrow=classic;html=1;strokeWidth=3;strokeColor=%s;fontColor=%s;fontSize=12;edgeStyle=orthogonalEdgeStyle;%s" edge="1" parent="1" source="%s" target="%s"><mxGeometry relative="1" as="geometry"/></mxCell>'
                 % (i, escape(label, {'"': '&quot;'}), color, color, extra, a, b))


base = 'rounded=1;whiteSpace=wrap;html=1;arcSize=6;align=left;verticalAlign=top;spacingLeft=10;spacingTop=4;fontSize=13;'
box(20, 20, 1560, 60, '<b style="font-size:24px;color:#1a237e">Topología virtual del clúster Beowulf ABC GNU/Linux</b><br>Práctica 4.2 · Arquitectura de Computadoras (SCD-1003) · Instituto Tecnológico de Colima',
    'text;html=1;align=center;verticalAlign=middle;fontSize=14;')
box(40, 110, 1180, 900, '<b style="font-size:18px">Equipo anfitrión: MACHENIKE L16P · Windows 11 Pro 64 bits</b><br>AMD Ryzen 7 7735H (8 núcleos / 16 hilos, AMD-V) · 24 GB RAM · Hipervisor: VMware Workstation Pro 26.0',
    base + 'dashed=1;dashPattern=10 6;fillColor=#fafafa;strokeColor=#607d8b;strokeWidth=2;')
inet = box(1250, 98, 280, 104, '<b style="font-size:18px">Internet</b><br>(red física del anfitrión)',
           'ellipse;whiteSpace=wrap;html=1;fillColor=#e3f2fd;strokeColor=#1e88e5;fontColor=#0d47a1;strokeWidth=2;')
nat = box(880, 200, 300, 140, '<b style="font-size:16px">VMnet8 · NAT de VMware</b><br>Red 192.168.118.0/24<br>Gateway 192.168.118.2 · DHCP de VMware<br><br><span style="color:#e65100">eth1 del maestro: 192.168.118.132 (DHCP)<br>MAC 00:50:56:3A:BC:02</span>',
          'rounded=1;whiteSpace=wrap;html=1;fillColor=#fff8e1;strokeColor=#f9a825;strokeWidth=2;fontColor=#5d4037;align=center;')
master = box(270, 210, 580, 330,
             '<b style="font-size:17px">VM ABC-Master · hostname: master (Head Node)</b><br>2 vCPU · 2048 MB RAM · disco IDE 20 GB · ABC GNU/Linux 1.0rev2 (Ubuntu 9.04)<br>Kernel 2.6.28-16 · usuario master · zona America/Mexico_City<br><br><b>Servicios del clúster:</b><br>'
             '• DHCP (dhcpd3) — UDP 67 — rango 192.168.0.2-254, filename pxelinux.0<br>• TFTP (in.tftpd /tftpboot) — UDP 69 — pxelinux.0, vmlinuz, initrd<br>'
             '• NFS (nfsd, mountd, portmap) — 2049/111 — /node/nfs/node y /home/master<br>• SSH (sshd) — TCP 22 — acceso sin contraseña a los nodos<br>'
             '• LAM/MPI 7.1.2 (lamd) — gestor de procesos MPI<br>• DNS (bind9) · Ganglia (gmond/gmetad) + Apache — monitoreo<br><br>'
             'Adaptador 1 = eth0 (red interna) · Adaptador 2 = eth1 (NAT)',
             base + 'fillColor=#e8eaf6;strokeColor=#3949ab;strokeWidth=2;fontColor=#1a237e;')
lan = box(140, 610, 980, 64, '<b style="font-size:16px">Red interna aislada · Segmento LAN de VMware "ClusterABC"</b><br>192.168.0.0/24 · sin salida al anfitrión ni a Internet · un único servidor DHCP (el maestro)',
          'rounded=1;whiteSpace=wrap;html=1;fillColor=#e8f5e9;strokeColor=#2e7d32;strokeWidth=2;fontColor=#1b5e20;align=center;')
node_txt = ('<b style="font-size:16px">VM ABC-Nodo%d · hostname: node%d</b><br>1 vCPU · 1024 MB RAM · sin disco duro<br>Arranque: red (PXE) como primera opción<br>'
            'eth0 · Adaptador 1 · MAC 00:50:56:3A:BC:1%d<br>IP 192.168.0.%d asignada por DHCP del maestro<br>Raíz / por NFS: 192.168.0.1:/node/nfs/node<br>Kernel 2.6.27-17 cargado por TFTP')
nstyle = base + 'fillColor=#fce4ec;strokeColor=#ad1457;strokeWidth=2;fontColor=#263238;'
n1 = box(170, 780, 420, 190, node_txt % (1, 3, 1, 3), nstyle)
n2 = box(670, 780, 420, 190, node_txt % (2, 4, 2, 4), nstyle)
box(1250, 320, 320, 660,
    '<b style="font-size:17px">Protocolos y flujo</b><br><br>'
    '<b style="color:#1e88e5">1. PXE + DHCP (UDP 67/68)</b><br>La BIOS del nodo (Intel E1000 Boot Agent) pide IP; el maestro responde IP + "pxelinux.0".<br><br>'
    '<b style="color:#8e24aa">2. TFTP (UDP 69)</b><br>Descarga pxelinux.0, pxelinux.cfg/default, vmlinuz e initrd desde /tftpboot.<br><br>'
    '<b style="color:#2e7d32">3. NFS (2049, portmap 111)</b><br>El nodo monta su raíz / desde /node/nfs/node y comparte /home/master.<br><br>'
    '<b style="color:#ef6c00">4. SSH (TCP 22)</b><br>Llaves sin contraseña: el maestro inicia lamd en cada nodo.<br><br>'
    '<b style="color:#c62828">5. MPI (LAM/MPI 7.1.2)</b><br>lamboot ~/clusterhosts arranca los demonios; mpirun -np 3 reparte pi_mpi entre master, node3 y node4.<br><br>'
    '<b style="color:#546e7a">6. Ganglia (UDP 8649)</b><br>gmond en cada nodo; gmetad y la web en http://localhost/ganglia (Cluster Monitor).<br><br>'
    '<span style="color:#546e7a">Administración: SSH desde Windows a 192.168.118.132 por VMnet8.</span>',
    base + 'fillColor=#ffffff;strokeColor=#37474f;strokeWidth=2;')
edge(master, lan, 'eth0 · 192.168.0.1/24 (fija) · 00:50:56:3A:BC:01', '#2e7d32', 'endArrow=none;exitX=0.2;exitY=1;entryX=0.26;entryY=0;')
edge(master, nat, 'eth1 · NAT', '#f9a825', 'exitX=1;exitY=0.92;entryX=0;entryY=0.3;')
edge(nat, inet, '', '#f9a825', 'exitX=1;exitY=0.2;entryX=0;entryY=0.65;')
edge(lan, n1, 'PXE/DHCP · TFTP · NFS · SSH · MPI', '#2e7d32', 'endArrow=none;exitX=0.245;exitY=1;entryX=0.5;entryY=0;')
edge(lan, n2, 'PXE/DHCP · TFTP · NFS · SSH · MPI', '#2e7d32', 'endArrow=none;exitX=0.755;exitY=1;entryX=0.5;entryY=0;')

xml = ('<mxfile host="app.diagrams.net"><diagram id="topologia" name="Topología clúster ABC">'
       '<mxGraphModel dx="1600" dy="1040" grid="1" gridSize="10" guides="1" page="1" pageWidth="1600" pageHeight="1040" math="0" shadow="1">'
       '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + ''.join(cells) + '</root></mxGraphModel></diagram></mxfile>')
open(out, 'w', encoding='utf-8').write(xml)
print('ok', out, len(cells), 'cells')
