#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paso1.py
Lee coordenadas.txt para obtener:
  - La carpeta externa donde está el archivo .nc (columna 6)
  - El nombre de la zona (columna 5)
Busca el .nc en esa carpeta y lo copia a:
  salida_YYYYMMDD/<nombre_zona>.nc
Así paso3.py podrá encontrarlo.
"""

import os
import sys
import shutil
from datetime import datetime

# ============================================================
# CONFIGURACIÓN
# ============================================================
ARCHIVO_COORDENADAS = "coordenadas.txt"

# ============================================================
# VERIFICACIONES INICIALES
# ============================================================
if not os.path.exists(ARCHIVO_COORDENADAS):
    print(f"[ERROR] No se encontró: {ARCHIVO_COORDENADAS}")
    print("        Crea el archivo con el formato:")
    print("        N, W, S, E, nombre_zona, carpeta_origen")
    sys.exit(1)

print("=" * 60)
print("PASO 1: COPIAR ARCHIVO .NC DESDE CARPETA EXTERNA")
print("=" * 60)

# ============================================================
# CREAR CARPETA DE SALIDA (salida_YYYYMMDD)
# ============================================================
fecha = datetime.now().strftime("%Y%m%d")
carpeta_salida = f"salida_{fecha}"

if not os.path.exists(carpeta_salida):
    os.makedirs(carpeta_salida)
    print(f"\n[INFO] Carpeta de salida creada: {carpeta_salida}/")
else:
    print(f"\n[INFO] Carpeta de salida existente: {carpeta_salida}/")

# ============================================================
# LEER COORDENADAS.TXT
# ============================================================
print(f"\n[INFO] Leyendo: {ARCHIVO_COORDENADAS}")

with open(ARCHIVO_COORDENADAS, "r", encoding="utf-8") as f:
    lineas = f.readlines()

# ============================================================
# PROCESAR CADA ZONA
# ============================================================
zonas_procesadas = 0
zonas_con_error = 0

for linea in lineas:
    linea = linea.strip()
    if not linea or linea.startswith("#"):
        continue
    
    partes = [p.strip() for p in linea.split(",")]
    if len(partes) != 6:
        print(f"[WARN] Línea inválida (se ignorará): {linea}")
        continue
    
    N, W, S, E, nombre_zona, carpeta_origen = partes
    
    print(f"\n{'='*60}")
    print(f"Procesando zona: {nombre_zona}")
    print(f"{'='*60}")
    print(f"[INFO] Carpeta origen: {carpeta_origen}")
    
    # --------------------------------------------------------
    # 1. Verificar que la carpeta origen exista
    # --------------------------------------------------------
    if not os.path.isdir(carpeta_origen):
        print(f"[ERROR] La carpeta no existe: {carpeta_origen}")
        print(f"        Verifica la ruta en {ARCHIVO_COORDENADAS}")
        zonas_con_error += 1
        continue
    
    # --------------------------------------------------------
    # 2. Buscar el archivo .nc dentro de esa carpeta
    # --------------------------------------------------------
    archivo_nc_origen = None
    archivos_nc_encontrados = []
    
    for archivo in os.listdir(carpeta_origen):
        if archivo.lower().endswith(".nc"):
            archivos_nc_encontrados.append(archivo)
    
    if len(archivos_nc_encontrados) == 0:
        print(f"[ERROR] No hay archivos .nc en: {carpeta_origen}")
        zonas_con_error += 1
        continue
    
    if len(archivos_nc_encontrados) == 1:
        archivo_nc_origen = os.path.join(carpeta_origen, archivos_nc_encontrados[0])
    else:
        # Si hay varios, tomar el primero (puedes mejorar esto buscando por nombre)
        print(f"[WARN] Se encontraron {len(archivos_nc_encontrados)} archivos .nc:")
        for i, a in enumerate(archivos_nc_encontrados, 1):
            print(f"       {i}. {a}")
        archivo_nc_origen = os.path.join(carpeta_origen, archivos_nc_encontrados[0])
        print(f"[INFO] Usando el primero: {archivos_nc_encontrados[0]}")
    
    print(f"[OK] Archivo .nc encontrado: {archivo_nc_origen}")
    
    # --------------------------------------------------------
    # 3. Definir ruta de destino
    # --------------------------------------------------------
    archivo_nc_destino = os.path.join(carpeta_salida, f"{nombre_zona}.nc")
    
    # --------------------------------------------------------
    # 4. Copiar el archivo
    # --------------------------------------------------------
    try:
        print(f"[INFO] Copiando a: {archivo_nc_destino}")
        shutil.copy2(archivo_nc_origen, archivo_nc_destino)
        
        tamaño_mb = os.path.getsize(archivo_nc_destino) / (1024 * 1024)
        print(f"[OK] Copia exitosa ({tamaño_mb:.2f} MB)")
        zonas_procesadas += 1
    except Exception as e:
        print(f"[ERROR] No se pudo copiar: {e}")
        zonas_con_error += 1

# ============================================================
# REPORTE FINAL
# ============================================================
print("\n" + "=" * 60)
print("PASO 1 FINALIZADO")
print("=" * 60)
print(f"\nResumen:")
print(f"  ✓ Zonas procesadas correctamente: {zonas_procesadas}")
print(f"  ✗ Zonas con error: {zonas_con_error}")
print(f"\nCarpeta de salida: {os.path.abspath(carpeta_salida)}")

if zonas_procesadas > 0:
    print(f"\nArchivos .nc disponibles para paso3.py:")
    for archivo in os.listdir(carpeta_salida):
        if archivo.lower().endswith(".nc"):
            print(f"  - {archivo}")
    
    print(f"\nSiguiente paso:")
    print(f"  python paso3.py")
else:
    print(f"\n[ERROR] No se procesó ninguna zona.")
    print(f"        Revisa las rutas en {ARCHIVO_COORDENADAS}")

print("=" * 60)