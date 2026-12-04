#!/bin/sh
# Evidencia: configuracion DHCP/PXE y concesiones entregadas a los nodos de la practica
echo "== $(hostname) - $(date) =="
echo "--- /etc/dhcp3/dhcpd.conf (sin comentarios) ---"
grep -v '^#' /etc/dhcp3/dhcpd.conf | grep -v '^$'
echo "--- Concesiones DHCP entregadas a los nodos (dhcpd.leases) ---"
awk '/^lease/{ip=$2} /hardware ethernet/{m[ip]=$3} END{for (i in m) print "  " i "  <-  MAC " m[i]}' /var/lib/dhcp3/dhcpd.leases | tr -d ';' | grep '00:50:56:3a:bc' | sort
echo "--- /tftpboot/pxelinux.cfg/default ---"
cat /tftpboot/pxelinux.cfg/default
