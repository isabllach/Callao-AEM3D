#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paso5_visualizacion.py
Genera mapas georreferenciados PNG de la batimetría con fronteras abiertas.
Lee coordenadas.txt para procesar múltiples zonas.
Lee los archivos batimetria_{nombre}_con_fronteras_abiertas_cerradas.dat generados por paso4.
"""

import os
import sys
import numpy as np
from datetime import datetime

# ============================================================
# CONFIGURACIÓN
# ============================================================
ARCHIVO_COORDENADAS = "coordenadas.txt"

LAND_VALUE = 999.00
OPEN_VALUE = 888.00

# ============================================================
# VERIFICACIONES
# ============================================================
if not os.path.exists(ARCHIVO_COORDENADAS):
    print(f"[ERROR] No se encontró: {ARCHIVO_COORDENADAS}")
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
print("PASO 5: VISUALIZACIÓN GEORREFERENCIADA DE BATIMETRÍA")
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
# FUNCIÓN PARA LEER EL ENCABEZADO DEL ARCHIVO AEM3D
# ============================================================
def leer_parametros_aem3d(lineas, inicio_datos):
    """Lee los parámetros del encabezado ignorando comentarios"""
    parametros = {}
    for linea in lineas[:inicio_datos]:
        linea_limpia = linea.strip()
        # Ignorar líneas vacías, comentarios o que empiezan con comillas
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
    archivo_png = os.path.join(carpeta_salida, f"mapa_{nombre}.png")
    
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
    
    # Encontrar BATHYMETRY DATA
    inicio_datos = None
    for i, linea in enumerate(lineas):
        if "BATHYMETRY DATA" in linea:
            inicio_datos = i + 1
            break
    
    if inicio_datos is None:
        print("[ERROR] No se encontró 'BATHYMETRY DATA'")
        continue
    
    # Leer parámetros del encabezado
    parametros = leer_parametros_aem3d(lineas, inicio_datos)
    
    # Verificar parámetros esenciales
    esenciales = ['x_rows', 'y_columns', 'x_grid_size', 'y_grid_size', 
                  'latitude', 'longitude']
    falta = [p for p in esenciales if p not in parametros]
    if falta:
        print(f"[ERROR] Faltan parámetros en el encabezado: {falta}")
        continue
    
    x_rows = parametros['x_rows']
    y_columns = parametros['y_columns']
    dx = parametros['x_grid_size']
    dy = parametros['y_grid_size']
    lat_centro = parametros['latitude']
    lon_centro = parametros['longitude']
    
    print(f"[INFO] Dimensiones: {x_rows} filas × {y_columns} columnas")
    print(f"[INFO] Resolución: {dx}m × {dy}m")
    print(f"[INFO] Centro geográfico: ({lat_centro:.6f}, {lon_centro:.6f})")
    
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
    
    print(f"[INFO] Extensión geográfica:")
    print(f"       Norte: {lat_norte:.6f}°")
    print(f"       Sur:   {lat_sur:.6f}°")
    print(f"       Oeste: {lon_oeste:.6f}°")
    print(f"       Este:  {lon_este:.6f}°")
    
    # Ejes de coordenadas
    lon_edges = np.linspace(lon_oeste, lon_este, y_columns + 1)
    lat_edges = np.linspace(lat_norte, lat_sur, x_rows + 1)
    
    # ============================================================
    # PREPARACIÓN DE DATOS
    # ============================================================
    batimetria_plot = np.copy(batimetria)
    batimetria_plot[batimetria == LAND_VALUE] = np.nan
    batimetria_plot[batimetria == OPEN_VALUE] = np.nan
    
    n_tierra = np.sum(batimetria == LAND_VALUE)
    n_abierto = np.sum(batimetria == OPEN_VALUE)
    n_agua = np.sum((batimetria != LAND_VALUE) & (batimetria != OPEN_VALUE))
    
    print(f"[INFO] Celdas tierra (999):   {n_tierra}")
    print(f"[INFO] Celdas abierta (888):  {n_abierto}")
    print(f"[INFO] Celdas agua (prof):    {n_agua}")
    
    # ============================================================
    # VISUALIZACIÓN
    # ============================================================
    print(f"[INFO] Generando mapa...")
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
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
    
    # 4. Configuración de ejes
    ax.set_xlabel('Longitud (°)', fontsize=12, fontweight='bold')
    ax.set_ylabel('Latitud (°)', fontsize=12, fontweight='bold')
    ax.set_title(f'Batimetría Georreferenciada - Zona {nombre}\n' +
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
        Patch(facecolor=cmap_bati(0.8), edgecolor='black', label='Agua somera')
    ]
    ax.legend(handles=legend_elements, loc='lower left', fontsize=10,
             framealpha=0.9, edgecolor='black')
    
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
    plt.savefig(archivo_png, dpi=300, bbox_inches='tight')
    plt.close(fig)
    print(f"[OK] Imagen guardada")

# ============================================================
# RESUMEN FINAL
# ============================================================
print("\n" + "=" * 60)
print("PASO 5 FINALIZADO")
print("=" * 60)
print(f"\nArchivos generados en: {os.path.abspath(carpeta_salida)}")
for zona in zonas:
    nombre = zona['nombre']
    print(f"  - mapa_{nombre}.png")
print(f"\nCada mapa muestra:")
print(f"  - Batimetría en escala de colores (azul=profundo)")
print(f"  - Tierra en color beige")
print(f"  - Fronteras abiertas en rojo")
print(f"  - Coordenadas geográficas reales (lat/lon)")
print(f"  - Escala de 1 km y indicador de Norte")
print("=" * 60)