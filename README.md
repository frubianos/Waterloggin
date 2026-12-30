# Waterlogging H3 — versión V9 modular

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

## Productos

En `OUTPUT_DIR` se crean (versión `V9_MODULAR`, para no sobreescribir V9):

- `hexagonos_priorizacion_V9_MODULAR.gpkg`: cuatro resoluciones totales y cuatro trimestres.
- `hexagonos_importancia_vial_media_V9_MODULAR.gpkg`: cuatro resoluciones con IIVM.
- `mapa_priorizacion_vial_Seasonal_V9_MODULAR.html`.
- `visor_importancia_vial_media_V9_MODULAR.html`.
- `dashboard_priorizacion_V9_MODULAR.html`.

## Metodología 

El índice de prioridad se calcula como suma de eventos por peso vial.
El IIVM es `PRIORIDAD / TOTAL_EVENTOS`, de 1 a 10 con los pesos de la configuración.
`PRIORIDAD_NORM` utiliza `100 * log1p(PRIORIDAD) / max(log1p(PRIORIDAD))`
para cada capa. El desplegable del visor filtra la visualización de celdas
con pocos eventos; no cambia los índices ni el GPKG.



## Consulta

https://frubianos.github.io/Waterloggin/3.%20Mapa_importanciaVial.html

https://frubianos.github.io/Waterloggin/1.%20DashBoard_.html


## Visualización del Índice de Importancia Vial Media (IIVM) y filtro de eventos

El visor interactivo permite analizar la distribución espacial del **Índice de Importancia Vial Media (IIVM)** mediante hexágonos H3 en cuatro resoluciones espaciales: 7, 8, 9 y 10.

### 1. Índice de Importancia Vial Media (IIVM)

El IIVM representa la importancia vial promedio de los eventos de encharcamiento registrados en cada hexágono, considerando las ponderaciones asignadas a las diferentes categorías viales.

Su cálculo se expresa mediante:

$$
IIVM_h = \frac{\sum_{c=1}^{8} N_{h,c} \cdot W_c}{N_h}
$$

Donde:

- **N(h,c):** número de eventos asociados a la categoría vial `c` dentro del hexágono `h`.
- **W(c):** ponderación asignada a cada categoría vial.
- **N(h):** número total de eventos registrados en el hexágono.

El índice toma valores entre **1 y 10**, donde los valores más elevados indican una mayor participación de eventos sobre vías de mayor importancia según la clasificación adoptada.

Es importante señalar que un valor elevado del IIVM no implica necesariamente una mayor frecuencia de encharcamientos.

### 2. Filtro por número mínimo de eventos

Para complementar la interpretación del IIVM, el visor incorpora un filtro que permite seleccionar el número mínimo de eventos registrados por hexágono.

Esta funcionalidad responde a una característica matemática del índice: al representar un promedio ponderado, puede alcanzar valores elevados incluso cuando existe un número reducido de registros.

Por ejemplo:

- Un hexágono con **1 evento en una vía principal** presenta un IIVM de 10.
- Un hexágono con **100 eventos exclusivamente en vías principales** también presenta un IIVM de 10.

Aunque ambos hexágonos tienen el mismo valor de importancia vial media, sus frecuencias de eventos son considerablemente diferentes.

Al seleccionar un umbral mínimo de **10 eventos**, el visor oculta los hexágonos con menos de 10 registros y mantiene visibles aquellos que cumplen o superan dicho valor.

**El filtro actúa únicamente sobre la visualización cartográfica.** No modifica los valores de PRIORIDAD ni del IIVM, no elimina registros y no altera los archivos GeoPackage generados.

### 3. Interpretación metodológica

El filtro permite explorar la distribución espacial del IIVM bajo diferentes umbrales de frecuencia, distinguiendo entre:

- Hexágonos con alta importancia vial media, pero pocos eventos registrados.
- Hexágonos con alta importancia vial media y una mayor acumulación de eventos.
- Hexágonos con menor importancia vial media, pero una frecuencia elevada de encharcamientos.

Los umbrales constituyen criterios de exploración espacial y no representan pruebas estadísticas de confiabilidad.

Adicionalmente, deben interpretarse considerando la resolución H3 seleccionada, dado que las dimensiones de las celdas influyen en el número de eventos agregados.

### 4. Interpretación conjunta de los indicadores

Para una adecuada interpretación de los resultados se recomienda analizar conjuntamente las siguientes variables:

| Indicador | Interpretación |
|-----------|----------------|
| `TOTAL_EVENTOS` | Número de eventos registrados en cada hexágono. |
| `PRIORIDAD` | Acumulación de eventos ponderados según la importancia vial. |
| `IIVM` | Importancia vial promedio de los eventos registrados. |
| `PRIORIDAD_NORM` | Transformación logarítmica y normalización relativa de PRIORIDAD en una escala de 0 a 100. |

La relación entre los indicadores principales es:

$$
PRIORIDAD_h = TOTAL\_EVENTOS_h \times IIVM_h
$$

Esta relación permite comprender que la prioridad combina dos componentes: la frecuencia de los eventos y la importancia vial promedio.

Por lo tanto, el IIVM constituye una herramienta complementaria para interpretar la distribución espacial de los encharcamientos, sin reemplazar el índice de prioridad previamente calculado.

### 5. Consideraciones para el análisis espacial

Los resultados deben interpretarse teniendo en cuenta que:

1. Las ponderaciones viales representan criterios de importancia relativa definidos para el análisis de movilidad.
2. El IIVM no representa directamente la probabilidad de ocurrencia de encharcamientos ni cuantifica las interrupciones del tránsito.
3. Un número reducido de eventos puede producir valores elevados del IIVM.
4. El filtro de frecuencia permite explorar los resultados, pero no constituye una validación estadística.
5. Las comparaciones entre resoluciones H3 requieren considerar las diferencias de superficie y agregación espacial.
6. La priorización identifica concentraciones de eventos relevantes según la jerarquía vial, pero requiere información complementaria para evaluar la afectación real sobre la movilidad.

En conjunto, estas herramientas permiten realizar un análisis espacial más detallado de los eventos de encharcamiento y su potencial incidencia sobre la infraestructura vial.



