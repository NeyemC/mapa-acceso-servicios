import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from pyproj import Transformer
from shapely.geometry import Point, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from calcular_acceso import ENTRADA, a_cada_servicio, resumen  # noqa: E402
from nombres import legible  # noqa: E402
from red import METROS, Red, accesos, areas_verdes, tramos  # noqa: E402
from revisar_calles import entre_manzanas  # noqa: E402

A_GRADOS = Transformer.from_crs(METROS, 4326, always_xy=True)
X, Y = 381000, 7760000


def via(nodos, tipo="residential", **otras):
    """Calle inventada: {número de nodo: (x, y) en metros}."""
    puntos = [A_GRADOS.transform(X + x, Y + y) for x, y in nodos.values()]
    return {"type": "way", "nodes": list(nodos), "tags": {"highway": tipo, **otras},
            "geometry": [{"lon": a, "lat": b} for a, b in puntos]}


def puntos(*xy):
    return gpd.GeoSeries([Point(X + x, Y + y) for x, y in xy], crs=METROS)


# Una U: de (0, 0) a (100, 0) hay que subir 200 m, cruzar 100 y bajar 200.
U = [via({1: (0, 0), 2: (0, 200), 3: (100, 200), 4: (100, 0)})]


def metros(vias, origen, destino):
    r = Red(tramos(vias))
    return r.distancias(r.ubicar(puntos(origen)), r.ubicar(puntos(*destino)))[0]


def test_sigue_las_calles():
    assert metros(U, (0, 0), [(100, 0)]) == pytest.approx(500, abs=1)


def test_no_usa_autopistas():
    atajo = via({1: (0, 0), 4: (100, 0)}, "motorway")
    assert metros(U + [atajo], (0, 0), [(100, 0)]) == pytest.approx(500, abs=1)


def test_mismo_tramo_y_el_mas_cercano():
    assert metros(U, (0, 50), [(0, 90)]) == pytest.approx(40, abs=1)
    assert metros(U, (0, 50), [(100, 0), (0, 150)]) == pytest.approx(100, abs=1)


def test_plaza_minima_y_privada():
    def plaza(lado, **otras):
        e = via({1: (0, 0), 2: (lado, 0), 3: (lado, lado), 4: (0, lado), 1.5: (0, 0)})
        return {**e, "tags": {"leisure": "park", **otras}}
    v = areas_verdes([plaza(30), plaza(20), plaza(40, access="private")])
    assert v["m2"].tolist() == [pytest.approx(900, abs=5)]
    assert len(accesos(v, Red(tramos(U)))) > 0


def test_resumen_pondera_por_personas():
    d = pd.DataFrame({"personas": [30, 10], "m": [1500, 1500.4]})
    assert resumen(d, "m", 1500) == {"personas": 40, "lejos": 10, "pct": 25.0}


def test_entre_manzanas_rodea_un_muro():
    m = gpd.GeoDataFrame(geometry=[box(0, 190, 20, 210), box(50, 0, 70, 400)], crs=METROS)
    s = gpd.GeoDataFrame({"nombre": ["A"]}, geometry=[Point(110, 200)], crs=METROS)
    assert entre_manzanas(m, s)["metros"][0] > 350


def test_servicio_fuera_de_la_red_no_aparece_en_la_ciudad():
    casa = gpd.GeoDataFrame(geometry=[box(X - 5, Y - 5, X + 5, Y + 5)], crs=METROS)
    s = gpd.GeoDataFrame(geometry=puntos((0, 100), (0, -5000)))
    d = a_cada_servicio(casa, s, Red(tramos(U)))
    assert d[0, 0] == pytest.approx(100, abs=1)
    assert d[1, 0] == float("inf")


def test_nombres_legibles():
    assert legible("COLEGIO ESPANA") == "Colegio España"
    assert legible("COLEGIO SAGRADO CORAZON DE JESUS") == "Colegio Sagrado Corazón de Jesús"
    assert legible("LICEO LOS CONDORES") == "Liceo Los Cóndores"
    assert legible("CESFAM Dr. Yandry Añazco Montero") == "CESFAM Dr. Yandry Añazco Montero"


def test_jardines_sin_recintos_cerrados_ni_caletas_en_la_ciudad():
    j = pd.read_csv(ENTRADA / "jardines_2025.csv").set_index("codigo")
    assert len(j) == 52 and j[["lat", "lon"]].notna().all().all()
    assert 10512 not in j.index  # sala cuna de la cárcel
    assert j.loc[10521, "lat"] < -21  # Caleta San Marcos, lejos de Iquique


def test_localidades_de_la_costa_van_aparte():
    m = pd.read_csv(ENTRADA.parent / "acceso.csv")
    costa = m[m["localidad"].notna()]
    assert set(costa["localidad"]) == {"Alto Los Verdes", "Altos de Playa Blanca", "Chanavayita"}
    assert costa["plaza_m"].isna().all() and costa["cumple"].max() <= 3
    assert m.loc[m["localidad"].isna(), "plaza_m"].notna().all()
