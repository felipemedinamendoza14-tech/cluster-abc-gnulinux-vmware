#!/bin/sh
# Ajustes al ABC GNU/Linux instalado, ejecutar en el maestro como usuario master:
#   sh aplicar-ajustes.sh
# Escribe primero en un directorio temporal y despues copia con sudo
# (no usar "echo pass | sudo -S tee archivo <<EOF": tee recibe la contrasena, ver bitacora).
set -e
T=$(mktemp -d)
D=$(dirname "$0")

# Respaldos de los originales (cp -n no existe en el coreutils de 2009)
for f in /etc/hosts /node/nfs/node/etc/hosts /node/nfs/node/etc/rc.local; do
  [ -e "$f.orig" ] || sudo cp "$f" "$f.orig"
done

# 1) nombre unico por nodo
sudo cp "$D/rc.local.nodos" /node/nfs/node/etc/rc.local
sudo chmod 755 /node/nfs/node/etc/rc.local

# 2) /etc/hosts con maestro y nodos (maestro e imagen de los nodos)
{ printf '127.0.0.1\tlocalhost\n192.168.0.1\tmaster master.cluster\n'
  for i in $(seq 2 20); do printf '192.168.0.%s\tnode%s node%s.cluster\n' $i $i $i; done
  printf '\n::1     ip6-localhost ip6-loopback\n'; } > $T/hosts
sudo cp $T/hosts /etc/hosts
sudo cp $T/hosts /node/nfs/node/etc/hosts

# 3) zona horaria de los nodos (venia Europe/Madrid)
echo America/Mexico_City > $T/timezone
sudo cp $T/timezone /node/nfs/node/etc/timezone
sudo cp /usr/share/zoneinfo/America/Mexico_City /node/nfs/node/etc/localtime

rm -r $T
echo "Ajustes aplicados. Enciende los nodos por PXE."
