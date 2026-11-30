#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paso4_fronteras.py
Lee coordenadas.txt (para procesar múltiples zonas)
Lee abiertos.txt (para saber qué bordes son frontera abierta)
Genera DOS archivos por cada zona:
  1. batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat  (batimetría con 888.00)
  2. bc_{nombre}.dat  (definición de fronteras abiertas para AEM3D)
NO modifica el archivo batimetria_{nombre}.dat original (se conserva en crudo).
"""

import os
import sys
import numpy as np
from datetime import datetime

# ============================================================
# CONFIGURACIÓN
# ============================================================
ARCHIVO_COORDENADAS = "coordenadas.txt"
ARCHIVO_ABIERTOS = "abiertos.txt"

LAND_VALUE = 999.00
OPEN_VALUE = 888.00
NOMBRE_FRONTERA = "Marea"

# ============================================================
# VERIFICACIONES
# ============================================================
if not os.path.exists(ARCHIVO_COORDENADAS):
    print(f"[ERROR] No se encontró: {ARCHIVO_COORDENADAS}")
    sys.exit(1)

if not os.path.exists(ARCHIVO_ABIERTOS):
    print(f"[ERROR] No se encontró: {ARCHIVO_ABIERTOS}")
    print("Crea el archivo 'abiertos.txt' con los bordes abiertos (uno por línea)")
    sys.exit(1)

print("=" * 60)
print("PASO 4: MARCAR FRONTERAS ABIERTAS + bc.dat")
print("=" * 60)

# ============================================================
# LEER CONFIGURACIÓN DE FRONTERAS ABIERTAS (abiertos.txt)
# ============================================================
print(f"\n[INFO] Leyendo configuración desde: {ARCHIVO_ABIERTOS}")

borde_oeste_abierto = False
borde_norte_abierto = False
borde_sur_abierto = False
borde_este_abierto = False

with open(ARCHIVO_ABIERTOS, 'r', encoding='utf-8') as f:
    for linea in f:
        linea = linea.strip().lower()
        if not linea or linea.startswith('#'):
            continue
        
        if 'oeste' in linea or 'west' in linea:
            borde_oeste_abierto = True
        elif 'este' in linea or 'east' in linea:
            borde_este_abierto = True
        elif 'norte' in linea or 'north' in linea:
            borde_norte_abierto = True
        elif 'sur' in linea or 'south' in linea:
            borde_sur_abierto = True
        else:
            print(f"       [ADVERTENCIA] Línea no reconocida: '{linea}'")

print("\n[ESTADO DE LOS BORDES SEGÚN 'abiertos.txt']:")
print(f"  [+] OESTE : {'ABIERTO (Mar)' if borde_oeste_abierto else 'CERRADO (Tierra)'}")
print(f"  [+] NORTE : {'ABIERTO (Mar)' if borde_norte_abierto else 'CERRADO (Tierra)'}")
print(f"  [+] SUR   : {'ABIERTO (Mar)' if borde_sur_abierto else 'CERRADO (Tierra)'}")
print(f"  [+] ESTE  : {'ABIERTO (Mar)' if borde_este_abierto else 'CERRADO (Tierra)'}")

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
# FUNCIONES AUXILIARES
# ============================================================
def marcar_borde(batimetria, x_rows, y_columns, borde, abierto):
    """Marca un borde con OPEN_VALUE solo donde hay agua (< 0)"""
    if not abierto:
        return 0
    count = 0
    if borde == 'oeste':
        for i in range(x_rows):
            if batimetria[i, 0] < 0:
                batimetria[i, 0] = OPEN_VALUE
                count += 1
    elif borde == 'este':
        for i in range(x_rows):
            if batimetria[i, y_columns-1] < 0:
                batimetria[i, y_columns-1] = OPEN_VALUE
                count += 1
    elif borde == 'norte':
        for j in range(y_columns):
            if batimetria[0, j] < 0:
                batimetria[0, j] = OPEN_VALUE
                count += 1
    elif borde == 'sur':
        for j in range(y_columns):
            if batimetria[x_rows-1, j] < 0:
                batimetria[x_rows-1, j] = OPEN_VALUE
                count += 1
    return count

def agrupar(lista):
    """Agrupa índices contiguos en rangos: [1,2,3,5,6] → [(1,3),(5,6)]"""
    if not lista:
        return []
    rangos = []
    ini = lista[0]
    prev = lista[0]
    for v in lista[1:]:
        if v == prev + 1:
            prev = v
        else:
            rangos.append((ini, prev))
            ini = v
            prev = v
    rangos.append((ini, prev))
    return rangos

def fmt(ini, fin):
    """Formato de rango: '5' si ini==fin, '1:10' si diferentes"""
    return f"{ini}" if ini == fin else f"{ini}:{fin}"

# ============================================================
# PROCESAR CADA ZONA
# ============================================================
for zona in zonas:
    nombre = zona['nombre']
    print(f"\n{'='*60}")
    print(f"Procesando zona: {nombre}")
    print(f"{'='*60}")
    
    # Rutas de archivos
    archivo_crudo = os.path.join(carpeta_salida, f"batimetria_{nombre}.dat")
    archivo_final = os.path.join(carpeta_salida, f"batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat")
    archivo_bc = os.path.join(carpeta_salida, f"bc_{nombre}.dat")
    
    if not os.path.exists(archivo_crudo):
        print(f"[ERROR] No se encontró: {archivo_crudo}")
        print("        Ejecuta primero paso3.py")
        continue
    
    # Leer batimetría en crudo
    print(f"[INFO] Leyendo batimetría en crudo: {archivo_crudo}")
    
    with open(archivo_crudo, 'r') as f:
        lineas = f.readlines()
    
    inicio_datos = None
    for i, linea in enumerate(lineas):
        if "BATHYMETRY DATA" in linea:
            inicio_datos = i + 1
            break
    
    x_rows = y_columns = None
    for linea in lineas[:inicio_datos]:
        linea_limpia = linea.strip()
        if not linea_limpia or linea_limpia.startswith('!'):
            continue
        partes = linea_limpia.split()
        if len(partes) >= 2:
            if partes[1] == 'x_rows':
                x_rows = int(partes[0])
            elif partes[1] == 'y_columns':
                y_columns = int(partes[0])
    
    print(f"[INFO] Dimensiones: {x_rows} filas × {y_columns} columnas")
    
    batimetria = np.zeros((x_rows, y_columns))
    for i in range(x_rows):
        valores = lineas[inicio_datos + i].split()
        for j in range(y_columns):
            batimetria[i, j] = float(valores[j])
    
    # Marcar bordes abiertos
    print(f"[INFO] Marcando fronteras abiertas con {OPEN_VALUE}...")
    
    n_o = marcar_borde(batimetria, x_rows, y_columns, 'oeste', borde_oeste_abierto)
    n_n = marcar_borde(batimetria, x_rows, y_columns, 'norte', borde_norte_abierto)
    n_s = marcar_borde(batimetria, x_rows, y_columns, 'sur', borde_sur_abierto)
    n_e = marcar_borde(batimetria, x_rows, y_columns, 'este', borde_este_abierto)
    
    print(f"[RESUMEN DE MARCADO]")
    print(f"       Oeste: {n_o} celdas → 888.00")
    print(f"       Norte: {n_n} celdas → 888.00")
    print(f"       Sur:   {n_s} celdas → 888.00")
    print(f"       Este:  {n_e} celdas → 888.00")
    
    # Escribir batimetría con fronteras marcadas
    print(f"[INFO] Escribiendo: {archivo_final}")
    
    with open(archivo_final, 'w') as f:
        for i, linea in enumerate(lineas):
            if i < inicio_datos:
                f.write(linea)
            else:
                fila = i - inicio_datos
                if fila < x_rows:
                    out = "       "
                    for j in range(y_columns):
                        val = batimetria[fila, j]
                        if val == LAND_VALUE:
                            out += f"{LAND_VALUE:.2f}  "
                        elif val == OPEN_VALUE:
                            out += f"{OPEN_VALUE:.2f}  "
                        else:
                            out += f"{val:.2f}  "
                    f.write(out + "\n")
    
    print(f"[OK] Batimetría con fronteras creada")
    
    # Generar bc.dat
    borde_oeste = [i for i in range(x_rows) if batimetria[i, 0] == OPEN_VALUE]
    borde_norte = [j for j in range(y_columns) if batimetria[0, j] == OPEN_VALUE]
    borde_sur = [j for j in range(y_columns) if batimetria[x_rows-1, j] == OPEN_VALUE]
    borde_este = [i for i in range(x_rows) if batimetria[i, y_columns-1] == OPEN_VALUE]
    
    segmentos = []
    for (f1, f2) in agrupar(borde_oeste):
        segmentos.append((fmt(f1+1, f2+1), "1"))
    for (c1, c2) in agrupar(borde_norte):
        segmentos.append(("1", fmt(c1+1, c2+1)))
    for (c1, c2) in agrupar(borde_sur):
        segmentos.append((f"{x_rows}", fmt(c1+1, c2+1)))
    for (f1, f2) in agrupar(borde_este):
        segmentos.append((fmt(f1+1, f2+1), f"{y_columns}"))
    
    print(f"[INFO] Escribiendo: {archivo_bc}")
    with open(archivo_bc, 'w') as f:
        f.write("! - -\n")
        f.write(f"! - Condiciones de frontera para zona {nombre}\n")
        f.write(f"! - Contiene {len(segmentos)} segmentos de frontera abierta\n")
        f.write("! - -\n")
        f.write(f"1  open_cell   {NOMBRE_FRONTERA}\n")
        for i, (fil, col) in enumerate(segmentos):
            if i < len(segmentos) - 1:
                f.write(f"   {fil:<10} {col:<10} :\n")
            else:
                f.write(f"   {fil:<10} {col:<10}\n")
    
    print(f"[OK] Archivo bc.dat creado")

# ============================================================
# RESUMEN FINAL
# ============================================================
print("\n" + "=" * 60)
print("PASO 4 FINALIZADO CORRECTAMENTE")
print("=" * 60)
print(f"\nArchivos generados en: {os.path.abspath(carpeta_salida)}")
for zona in zonas:
    nombre = zona['nombre']
    print(f"\n  Zona '{nombre}':")
    print(f"    - batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat")
    print(f"    - bc_{nombre}.dat")

print(f"\nArchivos originales conservados (sin modificaciones):")
for zona in zonas:
    print(f"  - batimetria_{zona['nombre']}.dat")

print("\n" + "=" * 60)