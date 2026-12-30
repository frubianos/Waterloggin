# Waterlogging H3 — versión V9 modular

## ¿Qué cambia?

Esta carpeta es una **refactorización estructural** de `F.Waterlogging20261222_V9.py`.
Conserva las funciones, comentarios internos, ocho ponderaciones de `FCLAS2`,
los índices, las resoluciones H3 y los productos cartográficos; separa
las responsabilidades en archivos más fáciles de revisar.

## Archivos

| Archivo | Responsabilidad |
|---|---|
| `main.py` | Coordina la ejecución completa. |
| `configuracion.py` | Rutas, campos, pesos, resoluciones y versión. |
| `procesamiento.py` | Lee y depura los puntos originales. |
| `indices_h3.py` | Agrega por hexágono y calcula PRIORIDAD, PRIORIDAD_LOG, PRIORIDAD_NORM e IIVM. |
| `mapa_prioridad.py` | Exporta ambos GeoPackage y dibuja mapas totales/trimestrales. |
| `estaciones.py` | Lee anomalías de precipitación desde CSV. |
| `dashboard.py` | Gráficos Plotly y dashboard HTML. |
| `visor_iivm.py` | Valida cuatro capas IIVM y crea visor HTML. |
| `plantillas/visor_iivm.html` | Plantilla HTML/CSS/JS del visor IIVM. |
| `pruebas/test_indices.py` | Comprobaciones reproducibles de índices y filtros por trimestre. |

## Cómo ejecutar en Windows / VS Code

1. Descomprime el ZIP manteniendo las subcarpetas.
2. Abre **la carpeta completa** en VS Code, no un archivo aislado.
3. En la terminal, sitúate en el directorio que contiene `main.py`.
4. Crea un entorno virtual (opcional, recomendado):

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

5. Edita **solo** `configuracion.py` para indicar la GDB, capa,
   carpeta de salida, CSV de estaciones y columnas.
6. Ejecuta: `python main.py`.
7. Para comprobar índices en datos sintéticos: `python -m unittest discover -s pruebas -v`.

> Mantén `plantillas/visor_iivm.html` junto al proyecto. El visor final generado
> sí contiene embebidos los polígonos y datos H3, pero carga Leaflet/teselas por Internet.

## Productos generados

En `OUTPUT_DIR` se crean (versión `V9_MODULAR`, para no sobreescribir V9):

- `hexagonos_priorizacion_V9_MODULAR.gpkg`: cuatro resoluciones totales y cuatro trimestres.
- `hexagonos_importancia_vial_media_V9_MODULAR.gpkg`: cuatro resoluciones con IIVM.
- `mapa_priorizacion_vial_Seasonal_V9_MODULAR.html`.
- `visor_importancia_vial_media_V9_MODULAR.html`.
- `dashboard_priorizacion_V9_MODULAR.html`.

## Metodología intacta

El índice de prioridad se calcula como suma de eventos por peso vial.
El IIVM es `PRIORIDAD / TOTAL_EVENTOS`, de 1 a 10 con los pesos de la configuración.
`PRIORIDAD_NORM` utiliza `100 * log1p(PRIORIDAD) / max(log1p(PRIORIDAD))`
para cada capa. El desplegable del visor filtra la visualización de celdas
con pocos eventos; no cambia los índices ni el GPKG.

## Verificaciones y límites

- Las funciones de cálculo y exportación fueron trasladadas desde V9 conservando su lógica.
- La separación del HTML no implica un rediseño del visor ni una corrección adicional de bugs visuales.
- Las ponderaciones son un criterio técnico de relevancia vial, no una validación de daño o amenaza física.
- Validar los productos con tu GDB real, especialmente conteos, índices y simbología.
- El código sigue dejando juntos el mapa y las exportaciones dentro de `mapa_prioridad.py`:
  esa separación sería una siguiente refactorización, después de comparar los resultados V9/V9_MODULAR.
