"""3. Dashboard estadístico de eventos y anomalías por estación."""
import os
import numpy as np
import pandas as pd
import plotly.express as px

from configuracion import (OUTPUT_DIR, VERSION_SALIDA, MESES_NOMBRES,
                           COL_LOCALIDAD, COL_VIA, PESOS_VIAS, RUTA_CSV_ESTACIONES)
from estaciones import preparar_anomalias_estaciones

def generar_dashboard(gdf, resumen_iivm_h3_10=None):
    print("\n[3] Generando Dashboard complementario.")

    # Eventos mensuales
    df_mes = (
        gdf.groupby("MES").size()
        .reindex(range(1, 13), fill_value=0)
        .reset_index(name="CONTEO")
    )
    df_mes["MES_TXT"] = df_mes["MES"].map(MESES_NOMBRES)

    fig_mes = px.bar(
        df_mes, x="MES_TXT", y="CONTEO",
        title="Eventos por mes (total histórico)",
        color="CONTEO", color_continuous_scale="Reds",
        template="plotly_dark"
    )
    fig_mes.update_layout(
        xaxis_title="Mes", yaxis_title="Número de eventos",
        coloraxis_showscale=False
    )

    # Conteo territorial: total por localidad y desglose trimestral
    # Se contabilizan los eventos de todos los años cargados, sin duplicarlos.
    # Los nombres vacíos se agrupan para no perder eventos del total.
    df_loc = gdf[[COL_LOCALIDAD, "MES"]].copy()
    df_loc["LOCALIDAD"] = (
        df_loc[COL_LOCALIDAD].astype("string").str.strip().str.upper()
        .replace({"": pd.NA, "NAN": pd.NA, "NONE": pd.NA, "NULL": pd.NA})
        .fillna("SIN LOCALIDAD")
    )
    df_loc["TRIMESTRE"] = "T" + (((df_loc["MES"] - 1) // 3) + 1).astype(int).astype(str)
    orden_trimestres = ["T1", "T2", "T3", "T4"]

    tabla_localidades = (
        pd.crosstab(df_loc["LOCALIDAD"], df_loc["TRIMESTRE"])
        .reindex(columns=orden_trimestres, fill_value=0)
    )
    tabla_localidades["TOTAL"] = tabla_localidades[orden_trimestres].sum(axis=1)
    tabla_localidades = tabla_localidades.sort_values("TOTAL", ascending=False)
    orden_localidades = tabla_localidades.index.tolist()

    df_localidades_total = tabla_localidades.reset_index()[["LOCALIDAD", "TOTAL"]]
    fig_localidad = px.bar(
        df_localidades_total.iloc[::-1], x="TOTAL", y="LOCALIDAD",
        orientation="h", text="TOTAL", template="plotly_dark",
        title="Eventos por localidad (todos los años)",
        labels={"LOCALIDAD": "Localidad", "TOTAL": "Número de eventos"}
    )
    fig_localidad.update_traces(marker_color="#EF8354", textposition="outside", cliponaxis=False)
    fig_localidad.update_layout(
        height=max(470, len(orden_localidades) * 31 + 140),
        margin=dict(l=145, r=85, t=65, b=55)
    )

    df_localidades_trimestre = tabla_localidades[orden_trimestres].reset_index().melt(
        id_vars="LOCALIDAD", var_name="TRIMESTRE", value_name="EVENTOS"
    )
    fig_localidad_trimestre = px.bar(
        df_localidades_trimestre, x="LOCALIDAD", y="EVENTOS",
        color="TRIMESTRE", barmode="stack", template="plotly_dark",
        category_orders={"LOCALIDAD": orden_localidades, "TRIMESTRE": orden_trimestres},
        title="Eventos trimestrales por localidad (todos los años)",
        labels={"LOCALIDAD": "Localidad", "EVENTOS": "Número de eventos"},
        color_discrete_map={
            "T1": "#56B4E9", "T2": "#E69F00", "T3": "#009E73", "T4": "#CC79A7"
        }
    )
    fig_localidad_trimestre.update_layout(
        height=550, xaxis_tickangle=-45,
        legend_title_text="Trimestre", margin=dict(b=120, t=65)
    )
    tabla_html_localidades = tabla_localidades.reset_index().to_html(
        index=False, classes="tabla-localidades", border=0, escape=True
    )
    total_eventos_localidad = int(tabla_localidades["TOTAL"].sum())
    print(f"    → {len(orden_localidades)} categorías de localidad; "
          f"{total_eventos_localidad} eventos contabilizados.")

    # Jerarquía vial
    df_vias = (
        gdf.groupby(COL_VIA, dropna=False).size()
        .reset_index(name="CONTEO")
    )
    df_vias[COL_VIA] = df_vias[COL_VIA].fillna("DESCONOCIDO")
    df_vias["PESO"] = df_vias[COL_VIA].map(PESOS_VIAS)

    # Tabla de pesos trazable en el dashboard, tomada del mismo diccionario.
    tabla_pesos_html = pd.DataFrame(
        [(categoria, peso) for categoria, peso in PESOS_VIAS.items()],
        columns=["CLASIFICACIÓN FCLAS2", "PESO"]
    ).to_html(index=False, classes="tabla-localidades", border=0, escape=True)

    fig_vias = px.pie(
        df_vias, names=COL_VIA, values="CONTEO",
        title="Distribución por tipo de vía",
        hole=0.4, template="plotly_dark"
    )

    # IIVM en el dashboard: distribución de pesos medios en hexágonos H3-10.
    # Este indicador es distinto de PRIORIDAD y no se combina con ella.
    if resumen_iivm_h3_10 is not None and not resumen_iivm_h3_10.empty:
        fig_iivm = px.histogram(
            resumen_iivm_h3_10, x="IIVM", nbins=45,
            title="Distribución del Índice de Importancia Vial Media (H3-10)",
            template="plotly_dark", labels={"IIVM": "Importancia vial media (1-10)"}
        )
        fig_iivm.update_layout(
            xaxis=dict(range=[1, 10], title="IIVM (peso medio por evento)"),
            yaxis_title="Número de hexágonos", showlegend=False,
        )
        html_iivm = (
            '<div class="card card-grande">'
            + fig_iivm.to_html(full_html=False, include_plotlyjs=False)
            + '</div>'
        )
    else:
        html_iivm = '<p class="descripcion">No hay hexágonos H3-10 para resumir el IIVM.</p>'

    try:
        df_anom = preparar_anomalias_estaciones(RUTA_CSV_ESTACIONES)

        fecha_actual = df_anom["FECHA"].max()
        periodo_actual = fecha_actual.strftime("%Y-%m")
        df_actual = (
            df_anom[df_anom["FECHA"] == fecha_actual]
            .sort_values("VALOR").copy()
        )

        total = df_actual["CODIGO"].nunique()
        pos = int((df_actual["VALOR"] > 0).sum())
        neg = int((df_actual["VALOR"] < 0).sum())
        cero = int((df_actual["VALOR"] == 0).sum())
        promedio = df_actual["VALOR"].mean()

        fig_est = px.bar(
            df_actual, x="ESTACION", y="VALOR",
            color="CATEGORIA",
            title=f"Anomalía de precipitación por estación<br><sup>{periodo_actual}</sup>",
            hover_data={"CODIGO": True, "VALOR": ":.2f"},
            template="plotly_dark"
        )
        fig_est.add_hline(y=0, line_width=1)
        fig_est.update_layout(
            xaxis_title="Estación",
            yaxis_title="Anomalía de precipitación",
            xaxis_tickangle=-45
        )

        orden = (
            df_anom[["PERIODO", "FECHA"]].drop_duplicates()
            .sort_values("FECHA")["PERIODO"].tolist()
        )
        matriz = df_anom.pivot_table(
            index="ESTACION", columns="PERIODO",
            values="VALOR", aggfunc="mean"
        ).reindex(columns=orden)

        fig_heat = px.imshow(
            matriz, aspect="auto",
            title="Anomalía de precipitación: Estación X Mes. INformación extraida Predicción Climática IDEAM",
            labels={"x": "Periodo", "y": "Estación", "color": "Anomalía"},
            color_continuous_scale="RdBu",
            color_continuous_midpoint=0
        )
        fig_heat.update_layout(template="plotly_dark")

        df_prom = (
            df_anom.groupby(["FECHA", "PERIODO"], as_index=False)["VALOR"]
            .mean().sort_values("FECHA")
        )
        fig_prom = px.line(
            df_prom, x="PERIODO", y="VALOR", markers=True,
            title="Anomalía media de precipitación en las estaciones",
            template="plotly_dark"
        )
        fig_prom.add_hline(y=0, line_width=1)

        html_estaciones = f"""
        <h2> Monitoreo de anomalías de precipitación</h2>
        <p class="descripcion">
            Se utilizan exclusivamente las columnas mensuales
            <b>Anom_PrecYYMM</b>. Último periodo: <b>{periodo_actual}</b>.
        </p>

        <div class="indicadores">
          <div class="kpi"><div class="kpi-numero">{total}</div><div class="kpi-texto">Estaciones</div></div>
          <div class="kpi"><div class="kpi-numero">{pos}</div><div class="kpi-texto">Anomalía positiva</div></div>
          <div class="kpi"><div class="kpi-numero">{neg}</div><div class="kpi-texto">Anomalía negativa</div></div>
          <div class="kpi"><div class="kpi-numero">{cero}</div><div class="kpi-texto">Anomalía igual a cero</div></div>
          <div class="kpi"><div class="kpi-numero">{promedio:.1f}</div><div class="kpi-texto">Anomalía media</div></div>
        </div>

        <div class="card card-grande">{fig_est.to_html(full_html=False, include_plotlyjs=False)}</div>
        <div class="card card-grande">{fig_heat.to_html(full_html=False, include_plotlyjs=False)}</div>
        <div class="card card-grande">{fig_prom.to_html(full_html=False, include_plotlyjs=False)}</div>
        """

    except Exception as e:
        print(f"⚠ No fue posible cargar estaciones: {e}")
        html_estaciones = f"""
        <h2>🌧 Monitoreo de anomalías de precipitación</h2>
        <div class="card">
          <b>No fue posible cargar las estaciones.</b>
          <p>{e}</p>
          <code>{RUTA_CSV_ESTACIONES}</code>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dashboard Encharcamientos</title>
<script src="https://cdn.plot.ly/plotly-3.1.0.min.js"></script>
<style>
*{{box-sizing:border-box}}
body{{background:#0B1622;color:white;font-family:"Segoe UI",Arial,sans-serif;padding:25px;margin:0}}
h2{{margin-top:40px}}
.descripcion{{color:#BFC9D4;line-height:1.5}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:20px}}
.card{{background:#111D2B;padding:18px;border-radius:12px;overflow-x:auto}}
.card-grande{{margin-top:20px;width:100%}}
.indicadores{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:15px;margin-bottom:25px}}
.kpi{{background:#111D2B;border-radius:12px;padding:20px;text-align:center}}
.kpi-numero{{font-size:32px;font-weight:700}}
.kpi-texto{{font-size:13px;color:#BFC9D4}}
code{{word-break:break-all}}
.tabla-localidades{{border-collapse:collapse;width:100%;font-size:14px}}
.tabla-localidades th,.tabla-localidades td{{padding:10px 14px;border-bottom:1px solid #324252;text-align:right}}
.tabla-localidades th:first-child,.tabla-localidades td:first-child{{text-align:left}}
.tabla-localidades thead{{background:#203246;position:sticky;top:0}}
.tabla-localidades tbody tr:hover{{background:#1D3449}}
</style>
</head>
<body>
<h1> Encharcamientos - Bogotá </h1>

<h2>Encharcamientos</h2>
<div class="grid">
  <div class="card">{fig_mes.to_html(full_html=False, include_plotlyjs=False)}</div>
  <div class="card">{fig_vias.to_html(full_html=False, include_plotlyjs=False)}</div>
</div>
<h2>Ponderación vial aplicada (FCLAS2)</h2>
<p class="descripcion">La prioridad H3 se calcula multiplicando el número de eventos
por el peso de cada categoría y sumando esos aportes. Este índice mide
priorización de la movilidad expuesta; no representa por sí solo la probabilidad
física de encharcamiento. La escala normalizada se calcula por separado para cada capa.</p>
<div class="card">{tabla_pesos_html}</div>

<h2>Importancia Vial Media (IIVM)</h2>
<p class="descripcion">IIVM = PRIORIDAD / TOTAL_EVENTOS. Es el peso vial medio
por evento en cada hexágono (escala de 1 a 10). No sustituye al índice de
priorización: permite diferenciar la cantidad de eventos de la importancia
vial relativa de los lugares donde ocurren. Se exporta un GeoPackage adicional
con las resoluciones H3-7, H3-8, H3-9 y H3-10.</p>
{html_iivm}

<h2> Distribución de eventos por localidad</h2>
<p class="descripcion">Conteo de registros por localidad a partir de la capa de entrada.
Los trimestres son T1 (enero–marzo), T2 (abril–junio), T3 (julio–septiembre)
y T4 (octubre–diciembre). Se agrupan todos los años disponibles y los registros
sin localidad identificada se muestran como «SIN LOCALIDAD».</p>
<div class="indicadores">
  <div class="kpi"><div class="kpi-numero">{total_eventos_localidad:,}</div><div class="kpi-texto">Eventos con fecha y geometría válidas</div></div>
  <div class="kpi"><div class="kpi-numero">{len(orden_localidades)}</div><div class="kpi-texto">Categorías territoriales, incluida «SIN LOCALIDAD» si aplica</div></div>
</div>
<div class="card card-grande">{fig_localidad.to_html(full_html=False, include_plotlyjs=False)}</div>
<div class="card card-grande">{fig_localidad_trimestre.to_html(full_html=False, include_plotlyjs=False)}</div>
<h2>Conteos por localidad y trimestre</h2>
<div class="card card-grande">{tabla_html_localidades}</div>

{html_estaciones}
</body>
</html>"""

    ruta = os.path.join(OUTPUT_DIR, f"dashboard_priorizacion_{VERSION_SALIDA}.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✓ Dashboard guardado en: {ruta}")
