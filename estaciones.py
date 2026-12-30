"""3.1. Lectura y preparación de anomalías de precipitación en estaciones."""
import os
import re
import numpy as np
import pandas as pd

from configuracion import CAMPO_ESTACION, CAMPO_NOMBRE_ESTACION

def preparar_anomalias_estaciones(ruta_csv):
    """Prepara únicamente las anomalías mensuales Anom_PrecYYMM."""
    print("    → Cargando estaciones y anomalías de precipitación...")

    if not os.path.exists(ruta_csv):
        raise FileNotFoundError(f"No se encontró el CSV:\n{ruta_csv}")

    df_est = pd.read_csv(ruta_csv, sep=";", encoding="utf-8-sig")
    df_est.columns = df_est.columns.astype(str).str.strip()

    for campo in [CAMPO_ESTACION, CAMPO_NOMBRE_ESTACION]:
        if campo not in df_est.columns:
            raise ValueError(
                f"No se encontró '{campo}'. Campos: {list(df_est.columns)}"
            )

    patron = re.compile(r"^Anom_Prec(\d{4})$", re.IGNORECASE)
    periodos = {}

    for col in df_est.columns:
        m = patron.match(col)
        if m:
            yymm = m.group(1)
            yy, mm = int(yymm[:2]), int(yymm[2:])
            if 1 <= mm <= 12:
                periodos[col] = pd.Timestamp(2000 + yy, mm, 1)

    columnas = sorted(periodos, key=periodos.get)

    if not columnas:
        raise ValueError("No se encontraron columnas Anom_PrecYYMM.")

    print(f"       ✓ {len(df_est)} estaciones")
    print("       ✓ " + ", ".join(periodos[c].strftime("%Y-%m") for c in columnas))
    """
    df = df_est.melt(
        id_vars=[CAMPO_ESTACION, CAMPO_NOMBRE_ESTACION],
        value_vars=columnas,
        var_name="RASTER",
        value_name="VALOR"
    ).rename(columns={
        CAMPO_ESTACION: "CODIGO",
        CAMPO_NOMBRE_ESTACION: "ESTACION"
    })
    """
    df = df_est.melt(
        id_vars=[CAMPO_ESTACION, CAMPO_NOMBRE_ESTACION],
        value_vars=columnas,
        var_name="RASTER",
        value_name="VALOR"
    ).rename(columns={
        CAMPO_ESTACION: "CODIGO",
        CAMPO_NOMBRE_ESTACION: "ESTACION"
    })




    df["VALOR"] = pd.to_numeric(df["VALOR"], errors="coerce")
    df["FECHA"] = df["RASTER"].map(periodos)
    df["PERIODO"] = df["FECHA"].dt.strftime("%Y-%m")
    df = df.dropna(subset=["VALOR", "FECHA"]).copy()

    df["CATEGORIA"] = np.select(
        [df["VALOR"] > 0, df["VALOR"] < 0],
        ["Por encima de lo normal", "Por debajo de lo normal"],
        default="Normal"
    )

    return df
