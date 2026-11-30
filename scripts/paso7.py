#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paso7_mapa_estaciones.py
Genera mapa georreferenciado de la batimetría con las estaciones
del archivo estaciones.txt marcadas con una "X" (aspa).

Archivos de entrada:
  - coordenadas.txt : lista de zonas
  - estaciones.txt  : estaciones de validación (nombre, lon, lat)
  - batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat : batimetría AEM3D

Salida:
  - mapa_{nombre}_con_estaciones.png : mapa PNG con estaciones marcadas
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
    sys.exit(1)

try:
    import matplotlib.pyplot as plt
    import matplotlib.colors as colors
    from mpl_toolkits.axes_grid1 import make_axes_locatable
    from matplotlib.patches import Patch
except ImportError:
    print("[ERROR] Falta matplotlib. Instálalo con: pip install matplotlib")
    sys.exit(1)

print("=" * 60)
print("PASO 7: MAPA GEORREFERENCIADO CON ESTACIONES MARCADAS")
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
print(f"[INFO] Leyendo estaciones desde: {ARCHIVO_ESTACIONES}")

estaciones = []
with open(ARCHIVO_ESTACIONES, 'r', encoding='utf-8') as f:
    for num_linea, linea in enumerate(f, start=1):
        linea = linea.strip()
        if not linea or linea.startswith('#'):
            continue
        
        partes = [p.strip() for p in linea.split(",")]
        if len(partes) != 3:
            continue
        
        nombre_est, lon_str, lat_str = partes
        try:
            lon = float(lon_str)
            lat = float(lat_str)
            estaciones.append({"nombre": nombre_est, "lat": lat, "lon": lon})
        except ValueError:
            continue

print(f"[INFO] Estaciones cargadas: {len(estaciones)}")

# ============================================================
# FUNCIÓN PARA LEER PARÁMETROS AEM3D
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
    
    # Rutas de archivos
    archivo_bati = os.path.join(carpeta_salida,
                                f"batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat")
    archivo_png = os.path.join(carpeta_salida, f"mapa_{nombre}_con_estaciones.png")
    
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
    
    # Leer matriz
    batimetria = np.zeros((x_rows, y_columns))
    for i in range(x_rows):
        valores = lineas[inicio_datos + i].split()
        for j in range(y_columns):
            batimetria[i, j] = float(valores[j])
    
    # ============================================================
    # CÁLCULO DE COORDENADAS GEOGRÁFICAS
    # ============================================================
    m_por_grado_lat = 111320.0
    m_por_grado_lon = 111320.0 * np.cos(np.radians(lat_centro))
    
    ancho_grados = (y_columns * dy) / m_por_grado_lon
    alto_grados = (x_rows * dx) / m_por_grado_lat
    
    lat_norte = lat_centro + alto_grados / 2.0
    lat_sur = lat_centro - alto_grados / 2.0
    lon_oeste = lon_centro - ancho_grados / 2.0
    lon_este = lon_centro + ancho_grados / 2.0
    
    lon_edges = np.linspace(lon_oeste, lon_este, y_columns + 1)
    lat_edges = np.linspace(lat_norte, lat_sur, x_rows + 1)
    
    delta_lat = alto_grados / x_rows
    delta_lon = ancho_grados / y_columns
    
    # ============================================================
    # PREPARACIÓN DE DATOS
    # ============================================================
    batimetria_plot = np.copy(batimetria)
    batimetria_plot[batimetria == LAND_VALUE] = np.nan
    batimetria_plot[batimetria == OPEN_VALUE] = np.nan
    
    # ============================================================
    # CLASIFICAR ESTACIONES POR TIPO (para colorear las X)
    # ============================================================
    est_agua = []
    est_tierra = []
    est_frontera = []
    est_fuera = []
    
    for est in estaciones:
        lat_est = est['lat']
        lon_est = est['lon']
        
        # Verificar si está dentro del dominio
        if lat_est < lat_sur or lat_est > lat_norte:
            est_fuera.append(est)
            continue
        if lon_est < lon_oeste or lon_est > lon_este:
            est_fuera.append(est)
            continue
        
        # Calcular fila y columna
        fila_idx = int((lat_norte - lat_est) / delta_lat)
        columna_idx = int((lon_est - lon_oeste) / delta_lon)
        fila_idx = max(0, min(x_rows - 1, fila_idx))
        columna_idx = max(0, min(y_columns - 1, columna_idx))
        
        valor_celda = batimetria[fila_idx, columna_idx]
        
        if valor_celda == LAND_VALUE:
            est_tierra.append(est)
        elif valor_celda == OPEN_VALUE:
            est_frontera.append(est)
        else:
            est_agua.append(est)
    
    print(f"[INFO] Estaciones clasificadas:")
    print(f"       En agua:             {len(est_agua)}")
    print(f"       En tierra:           {len(est_tierra)}")
    print(f"       En frontera abierta: {len(est_frontera)}")
    print(f"       Fuera del dominio:   {len(est_fuera)}")
    
    # ============================================================
    # VISUALIZACIÓN
    # ============================================================
    print(f"[INFO] Generando mapa...")
    
    fig, ax = plt.subplots(figsize=(14, 11))
    
    # 1. Batimetría (agua)
    cmap_bati = plt.cm.viridis_r
    vmin = np.nanmin(batimetria_plot)
    vmax = 0
    
    im = ax.pcolormesh(lon_edges, lat_edges, batimetria_plot,
                       cmap=cmap_bati, vmin=vmin, vmax=vmax,
                       shading='flat')
    
    # 2. Tierra (999) en beige
    tierra_plot = np.ones_like(batimetria)
    tierra_plot = np.ma.masked_where(batimetria != LAND_VALUE, tierra_plot)
    ax.pcolormesh(lon_edges, lat_edges, tierra_plot,
                  cmap=colors.ListedColormap(['#D2B48C']),
                  vmin=0, vmax=1, shading='flat')
    
    # 3. Fronteras abiertas (888) en rojo
    abierto_plot = np.ones_like(batimetria)
    abierto_plot = np.ma.masked_where(batimetria != OPEN_VALUE, abierto_plot)
    ax.pcolormesh(lon_edges, lat_edges, abierto_plot,
                  cmap=colors.ListedColormap(['#FF0000']),
                  vmin=0, vmax=1, shading='flat', alpha=0.7)
    
    # ============================================================
    # MARCAR ESTACIONES CON "X" (ASPA)
    # ============================================================
    # Estaciones en AGUA: X azul grande
    for est in est_agua:
        ax.plot(est['lon'], est['lat'], marker='x', color='#0000FF',
               markersize=14, markeredgewidth=3, zorder=10)
        ax.annotate(est['nombre'],
                   xy=(est['lon'], est['lat']),
                   xytext=(8, 8), textcoords='offset points',
                   fontsize=9, fontweight='bold', color='#000080',
                   bbox=dict(boxstyle='round,pad=0.3',
                            facecolor='white', edgecolor='#0000FF',
                            alpha=0.85),
                   zorder=11)
    
    # Estaciones en TIERRA: X naranja (alerta)
    for est in est_tierra:
        ax.plot(est['lon'], est['lat'], marker='x', color='#FF8C00',
               markersize=14, markeredgewidth=3, zorder=10)
        ax.annotate(f"{est['nombre']} [TIERRA]",
                   xy=(est['lon'], est['lat']),
                   xytext=(8, 8), textcoords='offset points',
                   fontsize=9, fontweight='bold', color='#8B4500',
                   bbox=dict(boxstyle='round,pad=0.3',
                            facecolor='white', edgecolor='#FF8C00',
                            alpha=0.85),
                   zorder=11)
    
    # Estaciones en FRONTERA ABIERTA: X verde
    for est in est_frontera:
        ax.plot(est['lon'], est['lat'], marker='x', color='#00AA00',
               markersize=14, markeredgewidth=3, zorder=10)
        ax.annotate(f"{est['nombre']} [FRONTERA]",
                   xy=(est['lon'], est['lat']),
                   xytext=(8, 8), textcoords='offset points',
                   fontsize=9, fontweight='bold', color='#006400',
                   bbox=dict(boxstyle='round,pad=0.3',
                            facecolor='white', edgecolor='#00AA00',
                            alpha=0.85),
                   zorder=11)
    
    # Estaciones FUERA DEL DOMINIO: X gris con borde punteado
    for est in est_fuera:
        ax.plot(est['lon'], est['lat'], marker='x', color='#808080',
               markersize=12, markeredgewidth=2, zorder=10)
        ax.annotate(f"{est['nombre']} [FUERA]",
                   xy=(est['lon'], est['lat']),
                   xytext=(8, 8), textcoords='offset points',
                   fontsize=9, fontweight='bold', color='#505050',
                   bbox=dict(boxstyle='round,pad=0.3',
                            facecolor='white', edgecolor='#808080',
                            alpha=0.85, linestyle='dashed'),
                   zorder=11)
    
    # 4. Configuración de ejes
    ax.set_xlabel('Longitud (°)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Latitud (°)', fontsize=12, fontweight='bold')
    ax.set_title(f'Batimetría y Estaciones de Validación - Zona {nombre}\n' +
                 f'Centro: ({lat_centro:.4f}°, {lon_centro:.4f}°) | ' +
                 f'Resolución: {dx}m × {dy}m | ' +
                 f'Malla: {x_rows}×{y_columns}',
                 fontsize=14, fontweight='bold', pad=20)
    
    ax.grid(True, linestyle='--', alpha=0.3, color='gray')
    
    # 5. Barra de colores
    divider = make_axes_locatable(ax)
    cax = divider.append_axes("right", size="3%", pad=0.1)
    cbar = plt.colorbar(im, cax=cax, orientation='vertical')
    cbar.set_label('Profundidad (m)', fontsize=11, fontweight='bold')
    cbar.ax.tick_params(labelsize=10)
    
    # 6. Leyenda
    legend_elements = [
        Patch(facecolor='#D2B48C', edgecolor='black', label='Tierra (999)'),
        Patch(facecolor='#FF0000', edgecolor='black', alpha=0.7, label='Frontera Abierta (888)'),
        Patch(facecolor=cmap_bati(0.2), edgecolor='black', label='Agua profunda'),
        Patch(facecolor=cmap_bati(0.8), edgecolor='black', label='Agua somera'),
        plt.Line2D([0], [0], marker='x', color='#0000FF', linestyle='None',
                  markersize=10, markeredgewidth=3, label='Estación en AGUA'),
        plt.Line2D([0], [0], marker='x', color='#FF8C00', linestyle='None',
                  markersize=10, markeredgewidth=3, label='Estación en TIERRA'),
        plt.Line2D([0], [0], marker='x', color='#00AA00', linestyle='None',
                  markersize=10, markeredgewidth=3, label='Estación en FRONTERA'),
        plt.Line2D([0], [0], marker='x', color='#808080', linestyle='None',
                  markersize=10, markeredgewidth=2, label='Estación FUERA del dominio')
    ]
    ax.legend(handles=legend_elements, loc='lower left', fontsize=9,
             framealpha=0.95, edgecolor='black', ncol=2)
    
    # 7. Indicador de Norte
    ax.annotate('N', xy=(0.02, 0.98), xycoords='axes fraction',
               fontsize=16, fontweight='bold', ha='center', va='top',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white',
                        edgecolor='black', linewidth=1.5))
    ax.annotate('', xy=(0.02, 0.92), xytext=(0.02, 0.85),
               xycoords='axes fraction',
               arrowprops=dict(arrowstyle='->', lw=2, color='black'))
    
    # 8. Escala gráfica (1 km)
    escala_km = 1.0
    escala_grados = escala_km / (111.32 * np.cos(np.radians(lat_centro)))
    ax.plot([lon_oeste + 0.005, lon_oeste + 0.005 + escala_grados],
           [lat_sur + 0.003, lat_sur + 0.003],
           'k-', linewidth=3)
    ax.text(lon_oeste + 0.005 + escala_grados/2, lat_sur + 0.005,
           f'{escala_km} km', ha='center', va='bottom',
           fontsize=10, fontweight='bold')
    
    plt.tight_layout()
    
    # ============================================================
    # GUARDAR IMAGEN
    # ============================================================
    print(f"[INFO] Guardando imagen: {archivo_png}")
    plt.savefig(archivo_png, dpi=600, bbox_inches='tight')
    plt.close(fig)
    print(f"[OK] Imagen guardada")

# ============================================================
# RESUMEN FINAL
# ============================================================
print("\n" + "=" * 60)
print("PASO 7 FINALIZADO")
print("=" * 60)
print(f"\nArchivos generados en: {os.path.abspath(carpeta_salida)}")
for zona in zonas:
    nombre = zona['nombre']
    print(f"  - mapa_{nombre}_con_estaciones.png")
print(f"\nEl mapa muestra:")
print(f"  - Batimetría en escala de colores")
print(f"  - Tierra en beige, fronteras abiertas en rojo")
print(f"  - Estaciones marcadas con X (aspa):")
print(f"      • Azul   = estación en AGUA")
print(f"      • Naranja = estación en TIERRA (alerta)")
print(f"      • Verde  = estación en FRONTERA ABIERTA")
print(f"      • Gris   = estación FUERA del dominio")
print(f"  - Cada estación etiquetada con su nombre")
print("=" * 60)