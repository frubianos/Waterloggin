"""Pruebas pequeñas con datos inventados; NO necesitan acceder a la GDB real.

Ejecutar desde la raíz del proyecto:
    python -m unittest discover -s pruebas -v
"""
import unittest
import geopandas as gpd
from shapely.geometry import Point

from configuracion import COL_VIA
from indices_h3 import obtener_h3_priorizado


class PruebasIndices(unittest.TestCase):
    def test_prioridad_iivm_y_normalizacion(self):
        # Dos eventos principales (10 cada uno) y uno local (2) en la misma celda.
        eventos = gpd.GeoDataFrame({
            COL_VIA: ["PRINCIPAL", "PRINCIPAL", "LOCAL"],
            "MES": [1, 1, 1],
            "geometry": [Point(-74.10, 4.60)] * 3,
        }, geometry="geometry", crs="EPSG:4326")
        out = obtener_h3_priorizado(eventos, 9)
        self.assertEqual(len(out), 1)
        fila = out.iloc[0]
        self.assertEqual(int(fila["TOTAL_EVENTOS"]), 3)
        self.assertEqual(int(fila["PRIORIDAD"]), 22)
        self.assertAlmostEqual(float(fila["IIVM"]), 22/3)
        self.assertAlmostEqual(float(fila["PRIORIDAD_NORM"]), 100.0)

    def test_filtro_trimestral_no_modifica_indice(self):
        eventos = gpd.GeoDataFrame({
            COL_VIA: ["PRINCIPAL", "LOCAL"],
            "MES": [1, 6],
            "geometry": [Point(-74.10, 4.60)] * 2,
        }, geometry="geometry", crs="EPSG:4326")
        t1 = obtener_h3_priorizado(eventos, 9, meses_filtro=[1, 2, 3])
        self.assertEqual(int(t1.iloc[0]["TOTAL_EVENTOS"]), 1)
        self.assertAlmostEqual(float(t1.iloc[0]["IIVM"]), 10.0)
        self.assertEqual(int(t1.iloc[0]["PRIORIDAD"]), 10)


if __name__ == "__main__":
    unittest.main()
