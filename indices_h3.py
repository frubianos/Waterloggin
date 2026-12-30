"""1.1. Índices H3: PRIORIDAD, PRIORIDAD_LOG, PRIORIDAD_NORM e IIVM."""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from shapely.geometry import Polygon

from configuracion import COL_VIA, PESOS_VIAS

def obtener_h3_priorizado(gdf, res, meses_filtro=None):

    df_temp = gdf if meses_filtro is None else gdf[gdf['MES'].isin(meses_filtro)]

    if df_temp.empty:
        return None

    # Copiar solo los datos que se modifican para evitar alterar el GeoDataFrame original.
    df_temp = df_temp[[COL_VIA, "geometry"]].copy()

    # Generar Índice H3
    # La comprensión de listas evita apply(axis=1), más costoso para muchos puntos.
    df_temp['H3_INDEX'] = [
        h3.latlng_to_cell(lat, lon, res)
        for lat, lon in zip(df_temp.geometry.y, df_temp.geometry.x)
    ]

    # Conteo por hexágono y categoría vial. Los registros sin categoría
    # se conservan en el total y aportan con peso 1 bajo DESCONOCIDO.
    df_temp[COL_VIA] = df_temp[COL_VIA].fillna("DESCONOCIDO")
    resumen = df_temp.groupby(["H3_INDEX", COL_VIA]).size().unstack(fill_value=0)

    # Mantener disponibles las ocho categorías aun cuando no haya registros.
    resumen = resumen.reindex(columns=list(PESOS_VIAS), fill_value=0)

    # Conteo real de TODOS los eventos por hexágono, sin sumar índices.
    resumen["TOTAL_EVENTOS"] = df_temp.groupby("H3_INDEX").size()

    # Índice original: prioridad por frecuencia y jerarquía vial.
    # Se calcula de forma vectorizada para las ocho categorías definidas en PESOS_VIAS.
    resumen["PRIORIDAD"] = (
        resumen[list(PESOS_VIAS)]
        .mul(pd.Series(PESOS_VIAS), axis="columns")
        .sum(axis=1)
        .astype("int64")
    )

    # Índice de Importancia Vial Media (IIVM): peso promedio de los eventos.
    # IIVM = PRIORIDAD / TOTAL_EVENTOS; rango 1-10 con los pesos actuales.
    # A diferencia de PRIORIDAD, no crece simplemente por acumular más eventos.
    # No se suma otra vez a PRIORIDAD para evitar duplicar la ponderación vial.
    resumen["IIVM"] = (
        resumen["PRIORIDAD"] / resumen["TOTAL_EVENTOS"]
    ).astype("float64")

    # Verificación de integridad: todas las celdas tienen eventos, y el valor
    # de IIVM debe quedar entre el peso mínimo y máximo del catálogo.
    assert resumen["TOTAL_EVENTOS"].gt(0).all(), "Se encontraron celdas sin eventos."
    assert resumen["IIVM"].between(min(PESOS_VIAS.values()), max(PESOS_VIAS.values())).all(), (
        "El IIVM está fuera del rango de ponderación vial."
    )

    # Crear esta variable ANTES de normalizar (faltaba en la versión V2).
    # log1p comprime extremos sin cambiar el orden de los hexágonos.
    resumen["PRIORIDAD_LOG"] = np.log1p(resumen["PRIORIDAD"])

    # Normalización relativa 0-100, con cero anclado en cero:
    # 100 * log(1 + prioridad) / log(1 + máxima prioridad observada).
    max_log = resumen["PRIORIDAD_LOG"].max()
    if max_log > 0:
        resumen["PRIORIDAD_NORM"] = (
            100.0 * resumen["PRIORIDAD_LOG"] / max_log
        )
    else:
        resumen["PRIORIDAD_NORM"] = 0.0

    ventana = "total" if meses_filtro is None else f"meses {meses_filtro}"
    print(f"\nDistribución PRIORIDAD | H3-{res}, {ventana}:")
    print(
        resumen["PRIORIDAD"].describe(
            percentiles=[0.50, 0.75, 0.90, 0.95, 0.99]
        )
    )
    print(f"    → IIVM | H3-{res}: mínimo={resumen['IIVM'].min():.2f}, "
          f"media={resumen['IIVM'].mean():.2f}, máximo={resumen['IIVM'].max():.2f}")

    resumen = resumen.reset_index()


    

    # Convertir H3 a Geometría

    def h3_to_poly(h3_id):

        boundary = h3.cell_to_boundary(h3_id)

        return Polygon([(lng, lat) for lat, lng in boundary])



    resumen['geometry'] = resumen['H3_INDEX'].apply(h3_to_poly)

    return gpd.GeoDataFrame(resumen, crs="EPSG:4326")
