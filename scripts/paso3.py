#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paso3_batimetria_aem3d.py
Genera batimetría en CRUDO para AEM3D.
Lee coordenadas.txt para obtener el nombre del archivo .nc y el nombre de salida.
Lee config.txt para obtener los parámetros del modelo (resolución, capas, metadata).
Solo dos valores: 999.00 (tierra) y profundidad real negativa (agua).
NO usa 888.00. Eso se hace en el paso 4.
"""

import os
import sys
import numpy as np
from datetime import datetime

# ============================================================
# CONFIGURACIÓN
# ============================================================
ARCHIVO_COORDENADAS = "coordenadas.txt"
ARCHIVO_CONFIG = "config.txt"

LAND_VALUE = 999.00
# NO se usa OPEN_VALUE aquí. Eso es tarea del paso 4.

# ============================================================
# VERIFICACIONES
# ============================================================
if not os.path.exists(ARCHIVO_COORDENADAS):
    print(f"[ERROR] No se encontró: {ARCHIVO_COORDENADAS}")
    sys.exit(1)

if not os.path.exists(ARCHIVO_CONFIG):
    print(f"[ERROR] No se encontró: {ARCHIVO_CONFIG}")
    print("Crea el archivo config.txt con los parámetros del modelo")
    sys.exit(1)

try:
    import xarray as xr
    from scipy import interpolate
except ImportError:
    print("[ERROR] Faltan librerías. Ejecuta: pip install xarray numpy netCDF4 scipy")
    sys.exit(1)

print("=" * 60)
print("PASO 3: BATIMETRÍA EN CRUDO (sin fronteras abiertas)")
print("=" * 60)

# ============================================================
# LEER CONFIG.TXT
# ============================================================
print(f"\n[INFO] Leyendo configuración desde: {ARCHIVO_CONFIG}")

config = {}
with open(ARCHIVO_CONFIG, 'r', encoding='utf-8') as f:
    for linea in f:
        linea = linea.strip()
        # Ignorar comentarios y líneas vacías
        if not linea or linea.startswith('#'):
            continue
        
        # Buscar líneas con formato: CLAVE = VALOR
        if '=' in linea:
            partes = linea.split('=', 1)
            if len(partes) == 2:
                clave = partes[0].strip()
                valor = partes[1].strip()
                
                # Intentar convertir a número
                try:
                    if '.' in valor:
                        config[clave] = float(valor)
                    else:
                        config[clave] = int(valor)
                except ValueError:
                    # Si no es número, dejarlo como string
                    config[clave] = valor

# Verificar que estén todos los parámetros necesarios
parametros_requeridos = ['DX', 'DY', 'Z_LAYERS', 'DZ', 'TITLE', 'ANALYST', 'ORGANIZATION', 'COMMENT']
faltantes = [p for p in parametros_requeridos if p not in config]

if faltantes:
    print(f"[ERROR] Faltan parámetros en config.txt: {faltantes}")
    sys.exit(1)

# Asignar valores
DX_DEFAULT = config['DX']
DY_DEFAULT = config['DY']
Z_LAYERS = config['Z_LAYERS']
DZ_DEFAULT = config['DZ']
TITLE = config['TITLE']
ANALYST = config['ANALYST']
ORGANIZATION = config['ORGANIZATION']
COMMENT = config['COMMENT']

print(f"[OK] Configuración cargada:")
print(f"     Resolución horizontal: {DX_DEFAULT}m × {DY_DEFAULT}m")
print(f"     Capas verticales: {Z_LAYERS} × {DZ_DEFAULT}m = {Z_LAYERS * DZ_DEFAULT}m")
print(f"     Título: {TITLE}")

# ============================================================
# LEER COORDENADAS.TXT
# ============================================================
print(f"\n[INFO] Leyendo: {ARCHIVO_COORDENADAS}")

with open(ARCHIVO_COORDENADAS, "r", encoding="utf-8") as f:
    lineas = f.readlines()

# Buscar la primera línea válida
zonas = []
for linea in lineas:
    linea = linea.strip()
    if not linea or linea.startswith("#"):
        continue
    
    partes = [p.strip() for p in linea.split(",")]
    if len(partes) == 6:
        N, W, S, E, nombre, carpeta = partes
        try:
            N, W, S, E = float(N), float(W), float(S), float(E)
            if N < S: N, S = S, N
            if E < W: W, E = E, W
            zonas.append({"N": N, "S": S, "W": W, "E": E, "nombre": nombre})
        except ValueError:
            continue

if not zonas:
    print("[ERROR] No hay zonas válidas en coordenadas.txt")
    sys.exit(1)

print(f"[INFO] Zonas a procesar: {len(zonas)}")

# Crear carpeta de salida con fecha
fecha = datetime.now().strftime("%Y%m%d")
carpeta_salida = f"salida_{fecha}"
if not os.path.exists(carpeta_salida):
    os.makedirs(carpeta_salida)

# ============================================================
# PROCESAR CADA ZONA
# ============================================================
for zona in zonas:
    print(f"\n{'='*60}")
    print(f"Procesando zona: {zona['nombre']}")
    print(f"{'='*60}")
    
    # Construir ruta del archivo .nc (copiado por paso1)
    #archivo_nc = os.path.join(carpeta_salida, f"{zona['nombre']}.nc")
    archivo_nc = os.path.join(carpeta_salida, f"{zona['nombre']}.nc")

    
    if not os.path.exists(archivo_nc):
        print(f"[ERROR] No se encontró: {archivo_nc}")
        print("        Ejecuta primero paso1.py para copiar el archivo .nc")
        continue
    
    # Leer GEBCO
    print(f"\n[INFO] Leyendo: {archivo_nc}")
    ds = xr.open_dataset(archivo_nc)

    var_elev = 'elevation' if 'elevation' in ds.data_vars else 'Band1'
    lat = ds.latitude.values if 'latitude' in ds.coords else ds.lat.values
    lon = ds.longitude.values if 'longitude' in ds.coords else ds.lon.values
    elevacion = ds[var_elev].values

    print(f"[INFO] Rango elevación: {elevacion.min():.2f} a {elevacion.max():.2f} m")

    # ============================================================
    # CALCULAR MALLA
    # ============================================================
    lat_media = (lat.min() + lat.max()) / 2.0
    m_por_grado_lat = 111320.0
    m_por_grado_lon = 111320.0 * np.cos(np.radians(lat_media))

    ancho_m = (lon.max() - lon.min()) * m_por_grado_lon
    alto_m = (lat.max() - lat.min()) * m_por_grado_lat

    x_rows = max(1, int(np.ceil(alto_m / DX_DEFAULT)))
    y_columns = max(1, int(np.ceil(ancho_m / DY_DEFAULT)))

    print(f"[INFO] Malla: {x_rows} filas × {y_columns} columnas ({DX_DEFAULT}m)")

    # ============================================================
    # INTERPOLAR
    # ============================================================
    lat_salida = np.linspace(lat.max(), lat.min(), x_rows)
    lon_salida = np.linspace(lon.min(), lon.max(), y_columns)

    interp_func = interpolate.RegularGridInterpolator(
        (lat, lon), elevacion,
        method='linear', bounds_error=False, fill_value=np.nan
    )

    lon_out, lat_out = np.meshgrid(lon_salida, lat_salida)
    puntos = np.column_stack([lat_out.ravel(), lon_out.ravel()])
    elevacion_interp = interp_func(puntos).reshape(x_rows, y_columns)

    # ============================================================
    # CLASIFICACIÓN EN CRUDO: solo tierra (999) o agua (profundidad)
    # ============================================================
    batimetria = np.copy(elevacion_interp)

    # Tierra: elevación >= 0 → 999.00
    mask_tierra = elevacion_interp >= 0
    batimetria[mask_tierra] = LAND_VALUE

    # NaN → tierra también
    mask_nan = np.isnan(elevacion_interp)
    batimetria[mask_nan] = LAND_VALUE

    n_tierra = np.sum(batimetria == LAND_VALUE)
    n_agua = np.sum(batimetria != LAND_VALUE)
    print(f"\n[INFO] Celdas tierra (999): {n_tierra}")
    print(f"[INFO] Celdas agua (profundidad real): {n_agua}")

    if n_agua > 0:
        celdas_agua = batimetria[batimetria != LAND_VALUE]
        prof_max = abs(celdas_agua.min())
        prof_modelo = Z_LAYERS * DZ_DEFAULT
        print(f"\n[INFO] Profundidad máxima en batimetría: {prof_max:.2f} m")
        print(f"[INFO] Capacidad del modelo (Z_LAYERS × DZ): {prof_modelo:.2f} m")
        if prof_max > prof_modelo:
            print(f"[ADVERTENCIA] La batimetría tiene {prof_max:.2f} m pero el modelo solo soporta {prof_modelo:.2f} m")
            print(f"[ADVERTENCIA] Aumenta Z_LAYERS o DZ en config.txt para cubrir toda la profundidad")
        else:
            print(f"[OK] El modelo cubre toda la profundidad del dominio")

    # ============================================================
    # ESCRITURA DEL ARCHIVO AEM3D
    # ============================================================
    archivo_salida = os.path.join(carpeta_salida, f"batimetria_{zona['nombre']}.dat")
    print(f"\n[INFO] Escribiendo: {archivo_salida}")

    with open(archivo_salida, 'w') as f:
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("!                                                                   !\n")
        f.write(f" FILE           batimetria_{zona['nombre']}.dat\n")
        f.write("!                                                                   !\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("!                                                                   !\n")
        f.write("! N.B. all lines must have at least two items                       !\n")
        f.write("!                                                                   !\n")
        f.write(f" '{TITLE}'                TITLE\n")
        f.write(f" '{ANALYST}'                   ANALYST\n")
        f.write(f" '{ORGANIZATION}'                           ORGANIZATION\n")
        f.write(f" '{COMMENT}'   COMMENT\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("!                                                                   !\n")
        f.write(" yes      overwrite files\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("!                                                                   !\n")
        f.write(f"{x_rows}              x_rows\n")
        f.write(f"{y_columns}              y_columns\n")
        f.write(f"{Z_LAYERS}               z_layers\n")
        f.write("0               n_max\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("! - value used to represent land and open boundaries                !\n")
        f.write("!                                                                   !\n")
        f.write(f"{LAND_VALUE:.2f}          land_value\n")
        f.write("888.00          open_value\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("! - vector pointing north                                           !\n")
        f.write("!                                                                   !\n")
        f.write("0.0            north_x\n")
        f.write("1.0            north_y\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("! - geographic position (latitude and altitude)                     !\n")
        f.write("!                                                                   !\n")
        f.write(f"{lat_media:.6f}              latitude (degrees +north -south)\n")
        f.write(f"{(lon.min()+lon.max())/2:.6f}              longitude (degrees +east -west)\n")
        f.write("0               altitude (m above sea level)\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("! - grid spacing                                                    !\n")
        f.write("!                                                                   !\n")
        f.write(f"{DX_DEFAULT:.1f}           x_grid_size\n")
        f.write(f"{DY_DEFAULT:.1f}           y_grid_size\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("! - dx vector starting from top going down                          !\n")
        f.write("!                                                                   !\n")
        for i in range(x_rows):
            f.write(f"{DX_DEFAULT:.1f}             dx\n")
        f.write("!\n")
        f.write("!------------------------------------------------------------------ !\n")
        f.write("! - dy vector starting from left going right                        !\n")
        f.write("!                                                                   !\n")
        for j in range(y_columns):
            f.write(f"{DY_DEFAULT:.1f}             dy\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("! - dz vector starting from top going down                          !\n")
        f.write("!                                                                   !\n")
        for k in range(Z_LAYERS):
            f.write(f"{DZ_DEFAULT:.2f}            dz\n")
        f.write("!\n")
        f.write("! ----------------------------------------------------------------- !\n")
        f.write("! - x increases with rows, y increases with columns                 !\n")
        f.write("BATHYMETRY DATA\n")

        for i in range(x_rows):
            linea = "       "
            for j in range(y_columns):
                val = batimetria[i, j]
                if val == LAND_VALUE:
                    linea += f"{LAND_VALUE:.2f}  "
                else:
                    linea += f"{val:.2f}  "
            f.write(linea + "\n")

    print(f"[OK] Archivo creado: {archivo_salida}")

# ============================================================
# RESUMEN FINAL
# ============================================================
print("\n" + "=" * 60)
print("PASO 3 FINALIZADO - Batimetría en crudo lista")
print("=" * 60)
print(f"\nArchivos generados en: {os.path.abspath(carpeta_salida)}")
for zona in zonas:
    print(f"  - batimetria_{zona['nombre']}.dat")
print(f"\nSiguiente paso:")
print(f"  python paso4_fronteras.py")
print("=" * 60)