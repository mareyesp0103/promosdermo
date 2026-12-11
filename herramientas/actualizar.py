"""Genera el index.html protegido del mes a partir del Excel de promociones.

Uso (desde la carpeta del repositorio):
    python herramientas/actualizar.py RUTA_DEL_EXCEL.xlsx --anio 2027 --mes 2 --clave "NuevaClave"

Crea index.html en la raíz del repositorio. Los datos sin cifrar se borran al terminar.
"""
import argparse, os, subprocess, sys

aqui = os.path.dirname(os.path.abspath(__file__))
raiz = os.path.dirname(aqui)
plantilla = os.path.join(aqui, 'plantilla')
datos = os.path.join(plantilla, 'data.json')

ap = argparse.ArgumentParser(description='Actualiza la app de promociones PDV')
ap.add_argument('excel', help='Ruta al Excel del mes (no lo copies dentro del repositorio)')
ap.add_argument('--anio', type=int, required=True)
ap.add_argument('--mes', type=int, required=True, help='Número de mes, 1 a 12')
ap.add_argument('--clave', required=True, help='Contraseña para abrir la app')
a = ap.parse_args()

try:
    subprocess.run([sys.executable, os.path.join(aqui, 'build_data.py'), a.excel, str(a.anio), str(a.mes), datos], check=True)
    subprocess.run([sys.executable, os.path.join(aqui, 'build_export.py'), plantilla, os.path.join(raiz, 'index.html'), a.clave], check=True)
finally:
    if os.path.exists(datos):
        os.remove(datos)
print('Listo: index.html actualizado. Súbelo a GitHub para publicar.')
