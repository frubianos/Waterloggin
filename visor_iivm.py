"""4. Visor IIVM HTML multirresolución con umbral mínimo de eventos."""
from pathlib import Path
import json
import re
import numpy as np
import geopandas as gpd

from configuracion import PESOS_VIAS, RESOLUCIONES

CATEGORIAS_VISOR = [
    "PRINCIPAL", "TRANS PUBLICO", "SECUNDARIA", "LOCAL",
    "CICLORUTA", "PEATONAL", "RURAL", "DESCONOCIDO",
]

# Separación de la plantilla: HTML, CSS y JavaScript no están incrustados en Python.
HTML_PLANTILLA = (Path(__file__).resolve().parent / "plantillas" / "visor_iivm.html").read_text(encoding="utf-8")

def _leer_hexagonos(ruta_gpkg):
    """Prepara datos compactos [id, n, prioridad, IIVM, 8 conteos, vértices]."""
    datos = {}
    resumen = {}
    limites_globales = None

    for res in RESOLUCIONES:
        nombre_capa = f"H3_R{res}_IIVM"
        try:
            gdf = gpd.read_file(ruta_gpkg, layer=nombre_capa)
        except Exception as exc:
            raise ValueError(f"No se pudo leer {nombre_capa}: {exc}") from exc

        campos = ["H3_INDEX", "TOTAL_EVENTOS", "PRIORIDAD", "IIVM", *PESOS_VIAS]
        faltan = [c for c in campos if c not in gdf.columns]
        if faltan:
            raise ValueError(f"{nombre_capa}: faltan campos {faltan}.")
        if gdf.empty or gdf.crs is None:
            raise ValueError(f"{nombre_capa}: capa vacía o sin sistema de referencia.")
        if gdf["H3_INDEX"].duplicated().any():
            raise ValueError(f"{nombre_capa}: hay índices H3 duplicados.")
        if gdf.geometry.isna().any() or gdf.geometry.is_empty.any():
            raise ValueError(f"{nombre_capa}: hay geometrías nulas o vacías.")
        if not gdf.geom_type.eq("Polygon").all():
            raise ValueError(f"{nombre_capa}: se esperan polígonos H3.")
        if gdf.crs.to_epsg() != 4326:
            gdf = gdf.to_crs(epsg=4326)

        # Validaciones de coherencia con el índice de tu proyecto.
        if not np.isfinite(gdf[["TOTAL_EVENTOS", "PRIORIDAD", "IIVM", *PESOS_VIAS]].to_numpy(dtype=float)).all():
            raise ValueError(f"{nombre_capa}: se encontraron números no finitos.")
        if not (gdf["TOTAL_EVENTOS"] > 0).all():
            raise ValueError(f"{nombre_capa}: hay hexágonos sin eventos.")
        suma_categorias = gdf[list(PESOS_VIAS)].sum(axis=1)
        prioridad_esperada = sum(gdf[c] * peso for c, peso in PESOS_VIAS.items())
        if not np.allclose(suma_categorias, gdf["TOTAL_EVENTOS"]):
            raise ValueError(f"{nombre_capa}: suma de categorías distinta del total.")
        if not np.allclose(prioridad_esperada, gdf["PRIORIDAD"]):
            raise ValueError(f"{nombre_capa}: prioridad inconsistente con los pesos.")
        if not np.allclose(gdf["PRIORIDAD"] / gdf["TOTAL_EVENTOS"], gdf["IIVM"]):
            raise ValueError(f"{nombre_capa}: IIVM distinto de PRIORIDAD / TOTAL_EVENTOS.")
        if not gdf["IIVM"].between(1, 10).all():
            raise ValueError(f"{nombre_capa}: IIVM fuera del rango fijo 1 a 10.")

        filas = []
        for row in gdf.itertuples(index=False, name=None):
            fila = dict(zip(gdf.columns, row))
            h3_id = str(fila["H3_INDEX"])
            if not re.fullmatch(r"[a-fA-F0-9]{15,16}", h3_id):
                raise ValueError(f"{nombre_capa}: H3_INDEX inesperado: {h3_id!r}.")
            # Latitud, longitud: el último vértice repetido no es necesario en Leaflet.
            vertices = [[round(lat, 6), round(lon, 6)]
                        for lon, lat in list(fila["geometry"].exterior.coords)[:-1]]
            filas.append([
                h3_id,
                int(fila["TOTAL_EVENTOS"]),
                int(fila["PRIORIDAD"]),
                round(float(fila["IIVM"]), 6),
                *[int(fila[c]) for c in CATEGORIAS_VISOR],
                vertices,
            ])

        datos[str(res)] = filas
        resumen[str(res)] = {
            "hexagonos": len(filas),
            "eventos": int(gdf["TOTAL_EVENTOS"].sum()),
            "iivm_global": round(float(gdf["PRIORIDAD"].sum() / gdf["TOTAL_EVENTOS"].sum()), 4),
            "iivm_min": round(float(gdf["IIVM"].min()), 4),
            "iivm_max": round(float(gdf["IIVM"].max()), 4),
        }
        bounds = gdf.total_bounds
        if limites_globales is None:
            limites_globales = bounds.copy()
        else:
            limites_globales[0:2] = np.minimum(limites_globales[0:2], bounds[0:2])
            limites_globales[2:4] = np.maximum(limites_globales[2:4], bounds[2:4])
        print(f"  ✓ {nombre_capa}: {len(filas):,} hexágonos; IIVM {gdf['IIVM'].min():.2f}–{gdf['IIVM'].max():.2f}")

    # [south,west], [north,east]
    limites = [
        [round(float(limites_globales[1]), 6), round(float(limites_globales[0]), 6)],
        [round(float(limites_globales[3]), 6), round(float(limites_globales[2]), 6)],
    ]
    return datos, resumen, limites

def generar_visor_iivm(ruta_gpkg, ruta_html=None):
    """Crea un HTML autónomo en datos y con mapas base online.

    Se llama después de generar el GeoPackage independiente de IIVM.
    """
    ruta_gpkg = Path(ruta_gpkg)
    if not ruta_gpkg.is_file():
        raise FileNotFoundError(f"No existe el GeoPackage IIVM: {ruta_gpkg}")
    if ruta_html is None:
        ruta_html = ruta_gpkg.with_name("visor_importancia_vial_media_H3.html")
    ruta_html = Path(ruta_html)
    ruta_html.parent.mkdir(parents=True, exist_ok=True)

    print("\n[Visor IIVM] Preparando las cuatro resoluciones H3...")
    datos, resumen, limites = _leer_hexagonos(ruta_gpkg)
    html = (HTML_PLANTILLA
        .replace("__IIVM_DATA__", json.dumps(datos, separators=(",", ":"), ensure_ascii=True))
        .replace("__IIVM_META__", json.dumps(resumen, separators=(",", ":")))
        .replace("__IIVM_BOUNDS__", json.dumps(limites, separators=(",", ":"))))
    ruta_html.write_text(html, encoding="utf-8")
    print(f"✓ Visor HTML del IIVM: {ruta_html} ({ruta_html.stat().st_size/1024**2:.1f} MB)")
    return ruta_html
