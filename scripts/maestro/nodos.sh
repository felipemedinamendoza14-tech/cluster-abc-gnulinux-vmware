#!/bin/sh
# Evidencia: nodos registrados, SSH sin contrasena y raiz NFS montada
echo "== $(hostname) - $(date) =="
echo "--- Nodos registrados en ~/clusterhosts ---"
cat ~/clusterhosts
echo "--- SSH sin contrasena hacia cada nodo ---"
for n in $(tail -n +2 ~/clusterhosts); do ssh -o BatchMode=yes $n 'echo "$(hostname)  $(/sbin/ip -4 addr show eth0 | grep -o "inet [0-9.]*")  up: $(uptime | sed "s/.*up *//; s/,.*//")  $(date +%H:%M:%S)"'; done
echo "--- Raiz NFS montada en los nodos ---"
ssh -o BatchMode=yes $(sed -n 2p ~/clusterhosts) 'mount | grep -E "nfs"'
