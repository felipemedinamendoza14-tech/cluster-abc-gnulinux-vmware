#!/bin/sh
# Evidencia: servicios del cluster activos en el maestro
echo "== $(hostname) - $(date) =="
echo "--- Procesos de los servicios del cluster ---"
ps -eo pid,user,args | grep -E 'dhcpd|tftpd|nfsd\]|mountd|portmap|sshd$|/usr/sbin/sshd|gmond|gmetad|named' | grep -v grep | sort -k3 -u
echo "--- Puertos en escucha (DHCP 67, TFTP 69, SSH 22, portmap 111, NFS 2049) ---"
netstat -lnu 2>/dev/null | grep -E ':(67|69|111|2049) ' | awk '{print "UDP", $4}'
netstat -lnt 2>/dev/null | grep -E ':(22|111|2049) ' | awk '{print "TCP", $4}'
echo "--- NFS exportado (showmount -e) ---"
/sbin/showmount -e localhost 2>/dev/null || showmount -e localhost
echo "--- Archivos PXE servidos por TFTP ---"
ls /tftpboot/pxelinux.0 /tftpboot/vmlinuz-2.6.27-17-generic /tftpboot/initrd.img-2.6.27-17-generic /tftpboot/pxelinux.cfg/default
