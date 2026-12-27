import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from calcular_acceso import METROS, distancias, resumen  # noqa: E402


def servicio(x, y):
    return gpd.GeoDataFrame({"nombre": ["A"]}, geometry=[Point(x, y)], crs=METROS)


def test_rodea_las_manzanas():
    # Un muro de 400 m separa el origen del servicio: hay que rodearlo.
    m = gpd.GeoDataFrame(geometry=[box(0, 190, 20, 210), box(50, 0, 70, 400)], crs=METROS)
    d = distancias(m, servicio(110, 200))
    assert d["metros"][0] > 350
    assert not d["sin_ruta"][0]


def test_camino_directo():
    m = gpd.GeoDataFrame(geometry=[box(0, 0, 20, 20), box(150, 0, 170, 20)], crs=METROS)
    # Según a qué lado de la manzana quede la calle más próxima, son 80 o cerca de 120 m.
    assert 75 < distancias(m, servicio(100, 10))["metros"][0] < 125


def test_resumen_pondera_por_personas():
    d = pd.DataFrame({"personas": [30, 10], "metros": [1500, 1501]})
    assert resumen(d) == {"personas": 40, "lejos": 10, "pct": 25.0}


def test_sin_ruta_usa_linea_recta_aumentada():
    # A más de 120 m de toda manzana no se camina: los dos lados quedan separados.
    m = gpd.GeoDataFrame(geometry=[box(0, 0, 20, 20), box(600, 0, 620, 20)], crs=METROS)
    d = distancias(m, servicio(590, 10))
    assert d["sin_ruta"][0] and abs(d["metros"][0] - 580 * 1.26) < 2
