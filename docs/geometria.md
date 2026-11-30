# Geometría del dominio y revisión de procedencia

El NetCDF batimétrico original recuperado del proyecto, `gebco_2026_n-11.9_s-12.12_w-77.25_e-77.05.nc`, coincide byte a byte con `Callao.nc` (SHA-256: 08b72d04a895e0c1a4840c01baa1fd0aac35efa7f839722147affce9d4c337ed).

GEBCO 2026 Grid: https://doi.org/10.5285/4f68d5c7-45eb-f999-e063-7086abc036fa

Los centros del modelo están separados por 500 m; el origen registrado en el preprocesador es -11.902083°, -77.247917°, con NORTH_X=-1, NORTH_Y=0. El contraste lineal de GEBCO en 963 centros húmedos proporciona correlación 0.98134, DAM 2.688 m y RDCM 4.417 m. En 14 centros la elevación GEBCO interpolada es no negativa. Es un contraste de geometría, no una validación hidrodinámica. Los binarios y el NetCDF original se conservan en el paquete suplementario de la revisión editorial.
