#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paso2_batimetria.py
Convierte archivo NetCDF de GEBCO a formato ASCII simple (3 columnas)
Lee coordenadas.txt para obtener el nombre del archivo .nc y el nombre de salida
"""

import os
import sys

# ============================================================
# CONFIGURACIÓN
# ============================================================
ARCHIVO_COORDENADAS = "coordenadas.txt"

# ============================================================
# VERIFICACIONES
# ============================================================
if not os.path.exists(ARCHIVO_COORDENADAS):
    print(f"[ERROR] No se encontró: {ARCHIVO_COORDENADAS}")
    sys.exit(1)

try:
    import xarray as xr
    import numpy as np
except ImportError:
    print("[ERROR] Faltan librerías. Instálalas con:")
    print("  pip install xarray numpy netCDF4")
    sys.exit(1)

print("=" * 60)
print("PASO 2: CONVERSIÓN DE BATIMETRÍA GEBCO → ASCII (3 columnas)")
print("=" * 60)

# ============================================================
# LEER COORDENADAS.TXT
# ============================================================
print(f"\n[INFO] Leyendo: {ARCHIVO_COORDENADAS}")

with open(ARCHIVO_COORDENADAS, "r", encoding="utf-8") as f:
    lineas = f.readlines()

# Buscar la primera línea válida (no comentario)
archivo_nc = None
nombre_salida = None

for linea in lineas:
    linea = linea.strip()
    if not linea or linea.startswith("#"):
        continue
    
    partes = [p.strip() for p in linea.split(",")]
    if len(partes) == 6:
        N, W, S, E, nombre, carpeta = partes
        
        # Buscar el archivo .nc en la carpeta
        if os.path.isdir(carpeta):
            for archivo in os.listdir(carpeta):
                if archivo.lower().endswith(".nc"):
                    archivo_nc = os.path.join(carpeta, archivo)
                    nombre_salida = nombre
                    break
        
        if archivo_nc:
            break

if archivo_nc is None:
    print("[ERROR] No se encontró ningún archivo .nc")
    print("        Ejecuta primero paso1.py para organizar los archivos")
    sys.exit(1)

print(f"[OK] Archivo .nc: {archivo_nc}")
print(f"[OK] Nombre de salida: {nombre_salida}")
# adciones carpeta,

# ============================================================
# LEER Y CONVERTIR EL ARCHIVO .NC
# ============================================================
print(f"\n[INFO] Leyendo archivo NetCDF...")
ds = xr.open_dataset(archivo_nc)

# Identificar variable de elevación
if 'elevation' in ds.data_vars:
    var_elev = 'elevation'
elif 'Band1' in ds.data_vars:
    var_elev = 'Band1'
else:
    print(f"[ERROR] No se encontró variable de elevación")
    sys.exit(1)

print(f"[INFO] Usando variable: {var_elev}")

# Obtener coordenadas
lat = ds.latitude.values if 'latitude' in ds.coords else ds.lat.values
lon = ds.longitude.values if 'longitude' in ds.coords else ds.lon.values
elevacion = ds[var_elev].values

print(f"[INFO] Rango latitud: {lat.min():.6f} a {lat.max():.6f}")
print(f"[INFO] Rango longitud: {lon.min():.6f} a {lon.max():.6f}")
print(f"[INFO] Tamaño: {elevacion.shape}")

# Crear malla de coordenadas
lon_mesh, lat_mesh = np.meshgrid(lon, lat)

# Aplanar arrays
lon_flat = lon_mesh.flatten()
lat_flat = lat_mesh.flatten()
elev_flat = elevacion.flatten()

# Convertir elevación a profundidad (valores positivos hacia abajo)
profundidad = -elev_flat

# Filtrar solo puntos válidos (no NaN)
mask_valido = ~np.isnan(profundidad)
lon_valido = lon_flat[mask_valido]
lat_valido = lat_flat[mask_valido]
prof_valida = profundidad[mask_valido]

print(f"\n[INFO] Puntos válidos: {len(prof_valida)}")
print(f"[INFO] Rango de profundidad: {prof_valida.min():.2f} a {prof_valida.max():.2f} m")

# ============================================================
# ESCRIBIR ARCHIVO DE SALIDA
# ============================================================
# Determinar carpeta de salida
from datetime import datetime
fecha = datetime.now().strftime("%Y%m%d")
carpeta_salida = f"salida_{fecha}"

if not os.path.exists(carpeta_salida):
    os.makedirs(carpeta_salida)

archivo_salida = os.path.join(carpeta_salida, f"{nombre_salida}_ascii.dat")

print(f"\n[INFO] Escribiendo archivo: {archivo_salida}")
with open(archivo_salida, 'w') as f:
    f.write("# Batimetría generada desde GEBCO\n")
    f.write("# Columnas: longitud latitud profundidad(m)\n")
    f.write(f"# Puntos totales: {len(prof_valida)}\n")
    
    for i in range(len(prof_valida)):
        f.write(f"{lon_valido[i]:.6f} {lat_valido[i]:.6f} {prof_valida[i]:.2f}\n")

tamaño = os.path.getsize(archivo_salida) / (1024 * 1024)
print(f"[OK] Archivo creado: {archivo_salida} ({tamaño:.2f} MB)")
print(f"[OK] Total de puntos: {len(prof_valida)}")

print("\n" + "=" * 60)
print("PASO 2 FINALIZADO")
print("=" * 60)
print(f"\nArchivo generado:")
print(f"  {archivo_salida}")
print(f"\nFormato: 3 columnas (longitud latitud profundidad)")
print("Listo para usar en otros programas o visualización")
print("=" * 60)