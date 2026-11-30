#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paso6_estaciones.py
Dadas coordenadas geográficas (lon, lat) de estaciones de validación,
calcula la FILA y COLUMNA correspondiente en la malla AEM3D.

Archivos de entrada:
  - estaciones.txt : formato: nombre, longitud, latitud
  - batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat : batimetría AEM3D

Salida:
  - Muestra en pantalla: FILA, COLUMNA (notación AEM3D, desde 1)
  - Tipo de celda: AGUA, TIERRA, FRONTERA_ABIERTA, FUERA_DEL_DOMINIO
  - Profundidad (si está en agua)
  - Coordenadas reales del centro de la celda
  - Distancia entre estación real y centro de celda (error de ubicación)
  - Guarda resultados en estaciones_malla_{nombre}.txt
"""

import os
import sys
import numpy as np
from datetime import datetime

# ============================================================
# CONFIGURACIÓN
# ============================================================
ARCHIVO_COORDENADAS = "coordenadas.txt"
ARCHIVO_ESTACIONES = "estaciones.txt"

LAND_VALUE = 999.00
OPEN_VALUE = 888.00

# ============================================================
# VERIFICACIONES
# ============================================================
if not os.path.exists(ARCHIVO_COORDENADAS):
    print(f"[ERROR] No se encontró: {ARCHIVO_COORDENADAS}")
    sys.exit(1)

if not os.path.exists(ARCHIVO_ESTACIONES):
    print(f"[ERROR] No se encontró: {ARCHIVO_ESTACIONES}")
    print("Crea el archivo con las estaciones de validación.")
    print("Formato: nombre, longitud, latitud")
    sys.exit(1)

print("=" * 60)
print("PASO 6: UBICACIÓN DE ESTACIONES EN LA MALLA AEM3D")
print("=" * 60)

# ============================================================
# LEER COORDENADAS.TXT (lista de zonas)
# ============================================================
print(f"\n[INFO] Leyendo: {ARCHIVO_COORDENADAS}")

fecha = datetime.now().strftime("%Y%m%d")
carpeta_salida = f"salida_{fecha}"

zonas = []
with open(ARCHIVO_COORDENADAS, "r", encoding="utf-8") as f:
    for linea in f:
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

# ============================================================
# LEER ESTACIONES.TXT
# ============================================================
print(f"\n[INFO] Leyendo estaciones desde: {ARCHIVO_ESTACIONES}")

estaciones = []
with open(ARCHIVO_ESTACIONES, 'r', encoding='utf-8') as f:
    for num_linea, linea in enumerate(f, start=1):
        linea = linea.strip()
        if not linea or linea.startswith('#'):
            continue
        
        partes = [p.strip() for p in linea.split(",")]
        if len(partes) != 3:
            print(f"[ADVERTENCIA] Línea {num_linea}: formato incorrecto. Se esperaban 3 campos.")
            continue
        
        nombre_est, lon_str, lat_str = partes  # ORDEN: nombre, longitud, latitud
        try:
            lon = float(lon_str)
            lat = float(lat_str)
            estaciones.append({"nombre": nombre_est, "lat": lat, "lon": lon, "linea": num_linea})
        except ValueError:
            print(f"[ERROR] Línea {num_linea}: coordenadas no válidas: '{lon_str}', '{lat_str}'")

if not estaciones:
    print("[ERROR] No hay estaciones válidas en el archivo.")
    sys.exit(1)

print(f"[INFO] Estaciones a procesar: {len(estaciones)}")
for est in estaciones:
    print(f"       - {est['nombre']}: lon={est['lon']:.6f}, lat={est['lat']:.6f}")

# ============================================================
# FUNCIÓN PARA LEER EL ENCABEZADO DEL ARCHIVO AEM3D
# ============================================================
def leer_parametros_aem3d(lineas, inicio_datos):
    """Lee los parámetros del encabezado ignorando comentarios"""
    parametros = {}
    for linea in lineas[:inicio_datos]:
        linea_limpia = linea.strip()
        if not linea_limpia or linea_limpia.startswith('!') or linea_limpia.startswith("'"):
            continue
        if linea_limpia.startswith('yes'):
            continue
        
        partes = linea_limpia.split()
        if len(partes) >= 2:
            try:
                valor = float(partes[0])
                clave = partes[1]
                
                if clave == 'x_rows':
                    parametros['x_rows'] = int(valor)
                elif clave == 'y_columns':
                    parametros['y_columns'] = int(valor)
                elif clave == 'x_grid_size':
                    parametros['x_grid_size'] = valor
                elif clave == 'y_grid_size':
                    parametros['y_grid_size'] = valor
                elif clave == 'latitude':
                    parametros['latitude'] = valor
                elif clave == 'longitude':
                    parametros['longitude'] = valor
            except ValueError:
                continue
    return parametros

# ============================================================
# PROCESAR CADA ZONA
# ============================================================
for zona in zonas:
    nombre = zona['nombre']
    print(f"\n{'='*60}")
    print(f"Procesando zona: {nombre}")
    print(f"{'='*60}")
    
    # Ruta del archivo de batimetría con fronteras
    archivo_bati = os.path.join(carpeta_salida,
                                f"batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat")
    archivo_resultados = os.path.join(carpeta_salida, f"estaciones_malla_{nombre}.txt")
    
    if not os.path.exists(archivo_bati):
        print(f"[ERROR] No se encontró: {archivo_bati}")
        print("        Ejecuta primero paso4_fronteras.py")
        continue
    
    # ============================================================
    # LECTURA DEL ARCHIVO DE BATIMETRÍA
    # ============================================================
    print(f"[INFO] Leyendo: {archivo_bati}")
    
    with open(archivo_bati, 'r') as f:
        lineas = f.readlines()
    
    inicio_datos = None
    for i, linea in enumerate(lineas):
        if "BATHYMETRY DATA" in linea:
            inicio_datos = i + 1
            break
    
    if inicio_datos is None:
        print("[ERROR] No se encontró 'BATHYMETRY DATA'")
        continue
    
    # Leer parámetros
    parametros = leer_parametros_aem3d(lineas, inicio_datos)
    
    esenciales = ['x_rows', 'y_columns', 'x_grid_size', 'y_grid_size',
                  'latitude', 'longitude']
    falta = [p for p in esenciales if p not in parametros]
    if falta:
        print(f"[ERROR] Faltan parámetros: {falta}")
        continue
    
    x_rows = parametros['x_rows']
    y_columns = parametros['y_columns']
    dx = parametros['x_grid_size']
    dy = parametros['y_grid_size']
    lat_centro = parametros['latitude']
    lon_centro = parametros['longitude']
    
    print(f"[INFO] Malla: {x_rows} filas × {y_columns} columnas")
    print(f"[INFO] Resolución: {dx}m × {dy}m")
    print(f"[INFO] Centro: lat={lat_centro:.6f}, lon={lon_centro:.6f}")
    
    # Leer matriz
    batimetria = np.zeros((x_rows, y_columns))
    for i in range(x_rows):
        valores = lineas[inicio_datos + i].split()
        for j in range(y_columns):
            batimetria[i, j] = float(valores[j])
    
    # ============================================================
    # CÁLCULO DE COORDENADAS GEOGRÁFICAS DE LA MALLA
    # ============================================================
    m_por_grado_lat = 111320.0
    m_por_grado_lon = 111320.0 * np.cos(np.radians(lat_centro))
    
    ancho_grados = (y_columns * dy) / m_por_grado_lon
    alto_grados = (x_rows * dx) / m_por_grado_lat
    
    lat_norte = lat_centro + alto_grados / 2.0
    lat_sur = lat_centro - alto_grados / 2.0
    lon_oeste = lon_centro - ancho_grados / 2.0
    lon_este = lon_centro + ancho_grados / 2.0
    
    print(f"[INFO] Extensión geográfica:")
    print(f"       Norte: {lat_norte:.6f}°")
    print(f"       Sur:   {lat_sur:.6f}°")
    print(f"       Oeste: {lon_oeste:.6f}°")
    print(f"       Este:  {lon_este:.6f}°")
    
    # Delta por celda (en grados)
    delta_lat = alto_grados / x_rows   # grados por fila
    delta_lon = ancho_grados / y_columns  # grados por columna
    
    # ============================================================
    # CALCULAR FILA Y COLUMNA PARA CADA ESTACIÓN
    # ============================================================
    print(f"\n[INFO] Calculando posición de estaciones en la malla...")
    print(f"       (FILA 1 = Norte, COLUMNA 1 = Oeste, notación AEM3D)")
    print()
    
    resultados = []
    
    for est in estaciones:
        lat_est = est['lat']
        lon_est = est['lon']
        
        # Verificar si está dentro del dominio
        fuera_dominio = False
        if lat_est < lat_sur or lat_est > lat_norte:
            fuera_dominio = True
            print(f"[FUERA] {est['nombre']}: latitud {lat_est:.6f} fuera del dominio "
                  f"[{lat_sur:.6f}, {lat_norte:.6f}]")
        if lon_est < lon_oeste or lon_est > lon_este:
            fuera_dominio = True
            print(f"[FUERA] {est['nombre']}: longitud {lon_est:.6f} fuera del dominio "
                  f"[{lon_oeste:.6f}, {lon_este:.6f}]")
        
        if fuera_dominio:
            resultados.append({
                "nombre": est['nombre'],
                "lat": lat_est,
                "lon": lon_est,
                "fila": None,
                "columna": None,
                "tipo": "FUERA_DEL_DOMINIO",
                "profundidad": None,
                "lat_celda": None,
                "lon_celda": None,
                "distancia_error": None
            })
            continue
        
        # Calcular fila y columna (índice desde 0)
        # Fila 0 = Norte, aumenta hacia el Sur
        fila_idx = int((lat_norte - lat_est) / delta_lat)
        # Columna 0 = Oeste, aumenta hacia el Este
        columna_idx = int((lon_est - lon_oeste) / delta_lon)
        
        # Asegurar que esté dentro de los límites
        fila_idx = max(0, min(x_rows - 1, fila_idx))
        columna_idx = max(0, min(y_columns - 1, columna_idx))
        
        # Convertir a notación AEM3D (desde 1)
        fila_aem3d = fila_idx + 1
        columna_aem3d = columna_idx + 1
        
        # Verificar tipo de celda
        valor_celda = batimetria[fila_idx, columna_idx]
        
        if valor_celda == LAND_VALUE:
            tipo_celda = "TIERRA"
            prof = None
        elif valor_celda == OPEN_VALUE:
            tipo_celda = "FRONTERA_ABIERTA"
            prof = None
        else:
            tipo_celda = "AGUA"
            prof = valor_celda
        
        # Coordenadas reales del centro de la celda
        lat_celda = lat_norte - (fila_idx + 0.5) * delta_lat
        lon_celda = lon_oeste + (columna_idx + 0.5) * delta_lon
        
        # Calcular distancia entre estación real y centro de celda (en metros)
        dist_lat_m = abs(lat_est - lat_celda) * m_por_grado_lat
        dist_lon_m = abs(lon_est - lon_celda) * m_por_grado_lon
        distancia_error = np.sqrt(dist_lat_m**2 + dist_lon_m**2)
        
        resultados.append({
            "nombre": est['nombre'],
            "lat": lat_est,
            "lon": lon_est,
            "fila": fila_aem3d,
            "columna": columna_aem3d,
            "tipo": tipo_celda,
            "profundidad": prof,
            "lat_celda": lat_celda,
            "lon_celda": lon_celda,
            "distancia_error": distancia_error
        })
        
        # Mostrar resultado
        print(f"[OK]    {est['nombre']}")
        print(f"        Coordenadas entrada: lon={lon_est:.6f}, lat={lat_est:.6f}")
        print(f"        FILA: {fila_aem3d}, COLUMNA: {columna_aem3d}  (notación AEM3D)")
        print(f"        Tipo: {tipo_celda}", end="")
        if tipo_celda == "AGUA":
            print(f" | Profundidad: {abs(prof):.2f} m")
        elif tipo_celda == "TIERRA":
            print(f" (999) - La estación está sobre tierra [ALERTA]")
        elif tipo_celda == "FRONTERA_ABIERTA":
            print(f" (888) - La estación está en frontera abierta")
        print(f"        Centro celda: lat={lat_celda:.6f}, lon={lon_celda:.6f}")
        print(f"        Error de ubicación: {distancia_error:.1f} m")
        print()
    
    # ============================================================
    # GUARDAR RESULTADOS EN ARCHIVO
    # ============================================================
    print(f"[INFO] Guardando resultados en: {archivo_resultados}")
    
    with open(archivo_resultados, 'w', encoding='utf-8') as f:
        f.write("# ============================================================\n")
        f.write("# ESTACIONES DE VALIDACIÓN - UBICACIÓN EN MALLA AEM3D\n")
        f.write(f"# Zona: {nombre}\n")
        f.write(f"# Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("# ============================================================\n")
        f.write(f"# Malla: {x_rows} filas × {y_columns} columnas\n")
        f.write(f"# Resolución: {dx}m × {dy}m\n")
        f.write(f"# Centro: lat={lat_centro:.6f}, lon={lon_centro:.6f}\n")
        f.write(f"# Extensión: N={lat_norte:.6f}, S={lat_sur:.6f}, "
                f"O={lon_oeste:.6f}, E={lon_este:.6f}\n")
        f.write("# ============================================================\n")
        f.write("#\n")
        f.write("# FORMATO DE SALIDA (notación AEM3D):\n")
        f.write("#   FILA: empieza desde 1 en el NORTE, aumenta hacia el SUR\n")
        f.write("#   COLUMNA: empieza desde 1 en el OESTE, aumenta hacia el ESTE\n")
        f.write("#\n")
        f.write("# Columnas del archivo:\n")
        f.write("# nombre_estacion  lon_original  lat_original  "
                "FILA_AEM3D  COLUMNA_AEM3D  tipo_celda  profundidad(m)  "
                "lat_celda  lon_celda  error_ubicacion(m)\n")
        f.write("#\n")
        f.write("# tipos: AGUA, TIERRA, FRONTERA_ABIERTA, FUERA_DEL_DOMINIO\n")
        f.write("# ============================================================\n")
        
        for r in resultados:
            if r['fila'] is None:
                f.write(f"{r['nombre']:<20} {r['lon']:>11.6f} {r['lat']:>10.6f} "
                        f"{'---':>5} {'---':>7}  {r['tipo']:<20} {'---':>10} "
                        f"{'---':>10} {'---':>11} {'---':>10}\n")
            else:
                prof_str = f"{abs(r['profundidad']):.2f}" if r['profundidad'] is not None else "---"
                f.write(f"{r['nombre']:<20} {r['lon']:>11.6f} {r['lat']:>10.6f} "
                        f"{r['fila']:>5} {r['columna']:>7}  {r['tipo']:<20} {prof_str:>10} "
                        f"{r['lat_celda']:>10.6f} {r['lon_celda']:>11.6f} {r['distancia_error']:>10.1f}\n")
    
    print(f"[OK] Archivo creado: {archivo_resultados}")
    
    # Resumen
    n_agua = sum(1 for r in resultados if r['tipo'] == 'AGUA')
    n_tierra = sum(1 for r in resultados if r['tipo'] == 'TIERRA')
    n_frontera = sum(1 for r in resultados if r['tipo'] == 'FRONTERA_ABIERTA')
    n_fuera = sum(1 for r in resultados if r['tipo'] == 'FUERA_DEL_DOMINIO')
    
    print(f"\n[RESUMEN] Estaciones en zona '{nombre}':")
    print(f"          En agua:              {n_agua}")
    print(f"          En tierra:            {n_tierra} (requieren corrección)")
    print(f"          En frontera abierta:  {n_frontera}")
    print(f"          Fuera del dominio:    {n_fuera}")

# ============================================================
# RESUMEN FINAL
# ============================================================
print("\n" + "=" * 60)
print("PASO 6 FINALIZADO")
print("=" * 60)
print(f"\nArchivos generados en: {os.path.abspath(carpeta_salida)}")
for zona in zonas:
    print(f"  - estaciones_malla_{zona['nombre']}.txt")
print("\n" + "=" * 60)