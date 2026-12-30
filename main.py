"""Punto de entrada del proyecto Waterlogging.

Ejecución desde esta carpeta:  python main.py
Las funciones conservan los cálculos y comentarios esenciales de la versión V9.
"""
import os
import traceback

from configuracion import OUTPUT_DIR, VERSION_SALIDA
from procesamiento import cargar_datos
from mapa_prioridad import crear_mapa_maestro
from visor_iivm import generar_visor_iivm
from dashboard import generar_dashboard


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    eventos = cargar_datos()
    resumen_iivm_h3_10 = crear_mapa_maestro(eventos)

    # Visor independiente generado desde el GeoPackage IIVM multirresolución.
    generar_visor_iivm(
        os.path.join(OUTPUT_DIR, f"hexagonos_importancia_vial_media_{VERSION_SALIDA}.gpkg"),
        os.path.join(OUTPUT_DIR, f"visor_importancia_vial_media_{VERSION_SALIDA}.html"),
    )
    generar_dashboard(eventos, resumen_iivm_h3_10)
    print("\n✓ PROCESO COMPLETADO EXITOSAMENTE.")
    if hasattr(os, "startfile"):
        os.startfile(OUTPUT_DIR)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ ERROR CRÍTICO: {e}")
        traceback.print_exc()
        raise SystemExit(1) from e
