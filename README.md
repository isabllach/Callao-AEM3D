# Callao-AEM3D

Simulación hidrodinámica tridimensional de la Bahía del Callao y análisis de sensibilidad al forzamiento mareográfico.

Proyecto de Oceanografía Física, Facultad de Ciencias Físicas, Universidad Nacional Mayor de San Marcos (2026-II). Autora: Isabella Nicole Chancahuana Castillo.

## Objetivo

Comparar dos simulaciones de 24 horas con AEM3D: una marea idealizada y una serie horaria de anomalías de nivel del mar de la estación Callao 93 (UHSLC), del 1 de octubre de 2025. Se mantienen las demás condiciones de configuración para analizar la respuesta de la circulación, temperatura y salinidad.

## Configuración del experimento

- Malla nominal: 49 × 43 celdas de 500 m.
- Paso temporal: 120 s; 720 pasos.
- Aproximación hidrostática, sin término de Coriolis en ambas corridas.
- Batimetría: GEBCO.
- Salidas: NetCDF de superficie, fondo y promedio vertical.

## Resultados principales

Diferencias absolutas medias superficiales entre escenarios: nivel del agua 0.2422 m, rapidez 0.0212 m/s, salinidad 0.0591 y temperatura 0.0115 °C. Son diferencias entre simulaciones, no errores respecto de observaciones independientes.

## Reproducción

Los scripts históricos de preprocesamiento requieren adaptar las rutas locales y disponer de la batimetría original. La configuración histórica de 150 m no equivale a la malla nominal de 500 m de las corridas finales. Para recalcular las estadísticas se requiere Python, NumPy, pandas, xarray y un backend NetCDF (netCDF4 o scipy), además del archivo de salidas Comparacion_Callao.zip.

No se redistribuye el ejecutable propietario de AEM3D. La reconstrucción completa de las corridas requiere insumos adicionales, incluidos los binarios de preprocesamiento y el recorte batimétrico original.

## Fuentes

- GEBCO: https://www.gebco.net/data-products/gridded-bathymetry-data
- UHSLC Fast Delivery: https://uhslc.soest.hawaii.edu/erddap/tabledap/global_hourly_fast.html
- Caldwell et al.: https://doi.org/10.7289/V5V40S7W
- Hodges et al.: https://doi.org/10.4319/lo.2000.45.7.1603

## Citación

Chancahuana Castillo, I. N. (2026). Simulación hidrodinámica tridimensional de la Bahía del Callao mediante AEM3D: análisis espacio-temporal y sensibilidad al forzamiento de marea. Proyecto académico, UNMSM. https://github.com/isabllach/Callao-AEM3D

