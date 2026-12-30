"""2. Mapa Folium de prioridad y exportación GPKG (totales y trimestres)."""
import os
import folium
import branca.colormap as cm
from branca.element import Element, Template, MacroElement

from configuracion import OUTPUT_DIR, VERSION_SALIDA, RESOLUCIONES, RES_ESTACIONAL, PESOS_VIAS
from indices_h3 import obtener_h3_priorizado

# 2. Generación mapa maestro
def crear_tooltip_h3(incluir_id=False):
    """Muestra el índice, el total y el desglose de las ocho categorías FCLAS2."""
    campos = ["TOTAL_EVENTOS", "PRIORIDAD", "PRIORIDAD_NORM", "IIVM"] + list(PESOS_VIAS)
    etiquetas = [
        "Eventos totales:",
        "Índice original:",
        "Índice normalizado (0-100):",
        "Importancia vial media (IIVM, 1-10):",
    ] + [f"Eventos en {categoria.lower()} (peso {peso}):" for categoria, peso in PESOS_VIAS.items()]
    if incluir_id:
        campos.insert(0, "H3_INDEX")
        etiquetas.insert(0, "ID hexágono:")
    return folium.GeoJsonTooltip(fields=campos, aliases=etiquetas, localize=True)

def crear_mapa_maestro(gdf):

    print("\n[2] Generando Mapa Multinivel y Ventanas Estacionales.")

    centro = [4.6097, -74.0817]

    m = folium.Map(location=centro, zoom_start=11, tiles=None)

    # Exportación SIG: todas las resoluciones y trimestres en un único GeoPackage.
    # El archivo de una ejecución anterior se reemplaza para evitar capas obsoletas.
    ruta_gpkg = os.path.join(OUTPUT_DIR, f"hexagonos_priorizacion_{VERSION_SALIDA}.gpkg")
    if os.path.isfile(ruta_gpkg):
        os.remove(ruta_gpkg)

    # Archivo EXTRA del IIVM: solo las cuatro capas totales H3-7, 8, 9 y 10.
    # Cada capa conserva el desglose vial y la prioridad para auditar el índice.
    ruta_gpkg_iivm = os.path.join(
        OUTPUT_DIR, f"hexagonos_importancia_vial_media_{VERSION_SALIDA}.gpkg"
    )
    if os.path.isfile(ruta_gpkg_iivm):
        os.remove(ruta_gpkg_iivm)

    # Se reutiliza H3-10 para el dashboard, sin volver a agrupar los eventos.
    resumen_iivm_h3_10 = None




    # Capas Base

    folium.TileLayer(

    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",

    attr="Tiles © Esri",

    name="Mapa de Calles - Esri",

    overlay=False,

    control=True,

    subdomains="abcd",

    max_zoom=19).add_to(m)





    folium.TileLayer(

    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",

    attr="Tiles © Esri",

    name="Imagen Satelital - Esri",

    overlay=False,

    control=True,

    subdomains="abcd",

    max_zoom=19).add_to(m)



    # A. Capas de priorización para cada resolución H3.
    # Guardar los nombres de los grupos para gestionar el zoom en JavaScript.
    capas_h3 = {}

    for res in RESOLUCIONES:
        gdf_res = obtener_h3_priorizado(gdf, res)
        if gdf_res is None or gdf_res.empty:
            continue

        # Guardar geometrías y atributos en formato GeoPackage (compatible con QGIS).
        # Se exportan el índice original y el normalizado sin alterar sus valores.
        gdf_res["RES_H3"] = res
        gdf_res["VENTANA"] = "TOTAL"
        nombre_capa = f"H3_R{res}_TOTAL"
        gdf_res.to_file(
            ruta_gpkg,
            layer=nombre_capa,
            driver="GPKG",
            index=False,
        )
        print(f"    ✓ Capa exportada: {nombre_capa} ({len(gdf_res)} hexágonos)")

        # GeoPackage independiente de Importancia Vial Media (IIVM).
        # La escala es absoluta 1-10: es comparable entre resoluciones H3.
        # No se aplica logaritmo ni normalización por capa al IIVM.
        campos_iivm = (
            ["H3_INDEX", "TOTAL_EVENTOS", "PRIORIDAD", "IIVM"]
            + list(PESOS_VIAS) + ["RES_H3", "VENTANA", "geometry"]
        )
        nombre_capa_iivm = f"H3_R{res}_IIVM"
        gdf_res[campos_iivm].to_file(
            ruta_gpkg_iivm,
            layer=nombre_capa_iivm,
            driver="GPKG",
            index=False,
        )
        print(f"    ✓ Capa IIVM exportada: {nombre_capa_iivm}")

        if res == 10:
            resumen_iivm_h3_10 = gdf_res[["TOTAL_EVENTOS", "PRIORIDAD", "IIVM"]].copy()

        # La normalización ya tiene un rango definido de 0 a 100.
        colormap = cm.linear.YlOrRd_09.scale(0, 100)
        fg = folium.FeatureGroup(
            name=f"Prioridad normalizada (H3-{res})",
            overlay=True,
            control=True,
        )

        folium.GeoJson(
            gdf_res,
            style_function=lambda feature, escala=colormap: {
                "fillColor": escala(feature["properties"]["PRIORIDAD_NORM"]),
                "color": "black",
                "weight": 0.3,
                "fillOpacity": 0.6,
            },
            tooltip=crear_tooltip_h3(incluir_id=True),
            name=f"AutoZoom_H3_{res}",
        ).add_to(fg)

        fg.add_to(m)
        capas_h3[res] = fg.get_name()



        

    # B. Capas Trimestre 


    print("    → Procesando 4 ventanas trimestrales...")



    # Definición de los cuatro trimestres del año

    TRIMESTRES = {

        "T1 - ENE-FEB-MAR": [1, 2, 3],

        "T2 - ABR-MAY-JUN": [4, 5, 6],

        "T3 - JUL-AGO-SEP": [7, 8, 9],

        "T4 - OCT-NOV-DIC": [10, 11, 12]

    }



    # Procesar cada trimestre de manera independiente

    for nombre_trimestre, meses_ventana in TRIMESTRES.items():



        print(f"       → Procesando {nombre_trimestre}...")



        # Filtrar los eventos correspondientes al trimestre

        # y generar los hexágonos H3

        gdf_est = obtener_h3_priorizado(

            gdf,

            RES_ESTACIONAL,

            meses_filtro=meses_ventana

        )



        # Verificar que existan datos para el trimestre

        if gdf_est is not None and not gdf_est.empty:

            # Exportar las cuatro ventanas trimestrales como capas independientes.
            codigo_trimestre = nombre_trimestre.split(" ", 1)[0]
            gdf_est["RES_H3"] = RES_ESTACIONAL
            gdf_est["VENTANA"] = codigo_trimestre
            nombre_capa = f"H3_R{RES_ESTACIONAL}_{codigo_trimestre}"
            gdf_est.to_file(
                ruta_gpkg,
                layer=nombre_capa,
                driver="GPKG",
                index=False,
            )
            print(f"       ✓ Capa exportada: {nombre_capa}")

            print(

                f"          ✓ {len(gdf_est)} hexágonos generados"

            )



            # Escala visual fija; el índice se normaliza por trimestre.
            color_est = cm.linear.PuRd_09.scale(0, 100)



            # Crear una capa independiente en Folium

            sub_fg = folium.FeatureGroup(

                name=f"📅 {nombre_trimestre}",

                show=False,

                overlay=True,

                control=True

            )



            # Agregar los hexágonos H3

            folium.GeoJson(

                gdf_est,



                style_function=lambda feature, color_est=color_est: {

                    "fillColor": color_est(

                        feature["properties"]["PRIORIDAD_NORM"]

                    ),

                    "color": "white",

                    "weight": 0.5,

                    "fillOpacity": 0.7

                },



                tooltip=crear_tooltip_h3(incluir_id=False)

            ).add_to(sub_fg)



            # IMPORTANTE:

            # Cada FeatureGroup se agrega al mapa

            # dentro del ciclo FOR

            sub_fg.add_to(m)



        else:



            print(

                f"          ⚠ Sin datos para {nombre_trimestre}"

            )       



    # C. Leyenda del índice normalizado para las capas anuales/totales.
    # Las capas trimestrales utilizan otra paleta (PuRd), también de 0 a 100.
    # Construir automáticamente la tabla de pesos para que siga PESOS_VIAS.
    pesos_leyenda_html = "".join(
        f'<span>{categoria.title()}: <b>{peso}</b></span>'
        for categoria, peso in PESOS_VIAS.items()
    )
    legend_html = """
    {% macro html(this, kwargs) %}
    <div style="position:fixed;bottom:40px;right:35px;width:305px;
                background:rgba(255,255,255,0.94);z-index:9999;
                border:1px solid #9ba4ae;border-radius:9px;
                padding:12px;font-size:12px;font-family:'Segoe UI',sans-serif;
                color:#222;box-shadow:0 2px 8px rgba(0,0,0,.15);">
      <b>Prioridad normalizada · H3</b>
      <div style="font-size:10px;margin-top:4px;">Escala relativa 0–100 (capas totales)</div>
      <div style="height:12px;margin:9px 0 4px;
                  background:linear-gradient(to right,#ffffcc,#ffeda0,#fed976,#feb24c,#fd8d3c,#fc4e2a,#e31a1c,#bd0026,#800026);"></div>
      <div style="display:flex;justify-content:space-between;font-size:10px;">
        <span>0</span><span>25</span><span>50</span><span>75</span><span>100</span>
      </div>
      <div style="font-size:10px;margin-top:7px;">
        <b>Pesos por tipo de vía (FCLAS2)</b>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:3px 7px;margin-top:5px;">
          __PESOS_VIAS__
        </div>
        <div style="margin-top:6px;">Índice = suma de (eventos por categoría × peso).</div>
        Transformación logarítmica, normalizada por capa.
      </div>
    </div>
    {% endmacro %}
    """

    legend_html = legend_html.replace("__PESOS_VIAS__", pesos_leyenda_html)
    legend_macro = MacroElement()
    legend_macro._template = Template(legend_html)
    m.get_root().add_child(legend_macro)


    folium.LayerControl(collapsed=True).add_to(m)



    # D. Activar una sola resolución H3 según el nivel de zoom.
    # Usamos las referencias reales a los FeatureGroup de Folium.
    condiciones_zoom = {
        7: "z < 12",
        8: "z >= 12 && z < 15",
        9: "z >= 15 && z < 17",
        10: "z >= 17",
    }

    instrucciones = []
    for res, nombre_js in capas_h3.items():
        condicion = condiciones_zoom.get(res, "false")
        instrucciones.append(
            f"if ({condicion}) {{ mapa.addLayer({nombre_js}); }} "
            f"else {{ mapa.removeLayer({nombre_js}); }}"
        )

    js_zoom = "\n".join(instrucciones)
    js_script = f"""
    // Esperar la carga completa: las variables JS de Folium se crean al final.
    window.addEventListener('load', function() {{
        function actualizarResolucionH3() {{
            var mapa = {m.get_name()};
            var z = mapa.getZoom();
            {js_zoom}
        }}
        {m.get_name()}.on('zoomend', actualizarResolucionH3);
        actualizarResolucionH3();
    }});
    """
    m.get_root().script.add_child(Element(js_script))


    file_path = os.path.join(OUTPUT_DIR, f"mapa_priorizacion_vial_Seasonal_{VERSION_SALIDA}.html")

    m.save(file_path)

    print(f"✓ Mapa guardado en: {file_path}")
    print(f"✓ Capas H3 exportadas en GeoPackage: {ruta_gpkg}")
    print(f"✓ GeoPackage adicional del IIVM (H3 7-10): {ruta_gpkg_iivm}")

    return resumen_iivm_h3_10
