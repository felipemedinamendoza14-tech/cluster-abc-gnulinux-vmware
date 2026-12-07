"""Arma reporte_final.html (con datos, codigo y capturas del hipervisor) y lo imprime a PDF con Chrome.

Uso:  python generar.py
Edita datos.json para la portada y la conclusion.
"""
import html, json, os, subprocess, glob

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'

datos = json.load(open(os.path.join(AQUI, 'datos.json'), encoding='utf-8-sig'))
plantilla = open(os.path.join(AQUI, 'reporte.html'), encoding='utf-8').read()

codigo = open(os.path.join(RAIZ, 'pi_mpi.c'), encoding='utf-8').read()
plantilla = plantilla.replace('{{CODIGO}}', html.escape(codigo.rstrip()))
codigo2 = open(os.path.join(RAIZ, 'fuerza_mpi.c'), encoding='utf-8').read()
plantilla = plantilla.replace('{{CODIGO2}}', html.escape(codigo2.rstrip()))

conclusion = '</p><p>'.join(html.escape(p) for p in datos.pop('CONCLUSION').split('\n\n'))
plantilla = plantilla.replace('{{CONCLUSION}}', conclusion)
for k, v in datos.items():
    plantilla = plantilla.replace('{{%s}}' % k, html.escape(v))

# Capturas de la configuracion de VMware (01-*, 02-*, ...) si existen
PIES = {
    '00': 'ABC-Master en VMware: 2 GB de RAM, 2 procesadores, disco IDE de 20 GB, CD/DVD con la ISO de ABC, '
          'Adaptador de red = Segmento LAN (red interna, eth0) y Adaptador de red 2 = NAT (eth1).',
    '01': 'ABC-Nodo1 en VMware: 1 GB de RAM, 1 procesador, sin disco duro y un solo adaptador conectado al '
          'Segmento LAN; arranca por red (PXE).',
    '02': 'ABC-Nodo2 en VMware: misma configuración que el Nodo 1 (1 GB, 1 CPU, sin disco, Segmento LAN, arranque PXE).',
}
caps = sorted(glob.glob(os.path.join(RAIZ, 'capturas', '0[0-2]-*.png')))
bloque = '<div class="grid2">' if len(caps) > 1 else ''
for i, c in enumerate(caps):
    nombre = os.path.basename(c)
    pie = PIES.get(nombre[:2], html.escape(os.path.splitext(nombre)[0][3:].replace('-', ' ')))
    bloque += ('<figure><img src="../capturas/%s"><figcaption>Figura %d. %s</figcaption></figure>\n'
               % (nombre, i + 2, pie))
if len(caps) > 1:
    bloque += '</div>'
plantilla = plantilla.replace('<!--HIPERVISOR_CAPTURAS-->', bloque)

final = os.path.join(AQUI, 'reporte_final.html')
open(final, 'w', encoding='utf-8').write(plantilla)

pdf = os.path.join(RAIZ, 'Reporte-Practica-4.2-Cluster-ABC.pdf')
subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                '--print-to-pdf=' + pdf, 'file:///' + final.replace('\\', '/')],
               check=True, stderr=subprocess.DEVNULL)
print('PDF:', pdf, os.path.getsize(pdf), 'bytes')
