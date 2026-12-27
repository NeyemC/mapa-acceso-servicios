"""Red caminable de OpenStreetMap y distancias sobre ella."""
import gzip
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from shapely.geometry import LineString, Polygon

METROS = 32719  # UTM 19 sur
# Mismo criterio que la red "walk" de OSMnx: fuera autopistas y lo que no existe o no es calle.
NO_CAMINABLES = {"motorway", "motorway_link", "construction", "proposed", "raceway", "escape", "corridor", "cycleway"}


def leer_osm(ruta: Path) -> list[dict]:
    with gzip.open(ruta, "rt", encoding="utf-8") as f:
        return json.load(f)["elements"]


def tramos(elementos: list[dict]) -> gpd.GeoDataFrame:
    """Un tramo por cada par de nodos seguidos de una calle caminable."""
    filas, lineas = [], []
    for e in elementos:
        t = e.get("tags", {})
        if e["type"] != "way" or "highway" not in t or t["highway"] in NO_CAMINABLES:
            continue
        if t.get("foot") == "no" or (t.get("access") == "no" and t.get("foot") != "yes"):
            continue
        puntos = [(p["lon"], p["lat"]) for p in e["geometry"]]
        for a, b, p, q in zip(e["nodes"], e["nodes"][1:], puntos, puntos[1:]):
            if a != b:
                filas.append((a, b))
                lineas.append(LineString([p, q]))
    g = gpd.GeoDataFrame(filas, columns=["a", "b"], geometry=lineas, crs=4326).to_crs(METROS)
    g["largo"] = g.length
    return g


class Red:
    """Grafo con la parte conectada más grande de la red."""

    def __init__(self, t: gpd.GeoDataFrame):
        codigos, _ = pd.factorize(np.r_[t["a"], t["b"]])
        a, b = np.split(codigos, 2)
        n = codigos.max() + 1
        _, grupo = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (n, n)), directed=False)
        principal = np.bincount(grupo).argmax()
        dentro = grupo[a] == principal
        self.descartado = float(t["largo"][~dentro].sum() / t["largo"].sum())
        self.t = t[dentro].reset_index(drop=True)
        self.a, self.b, self.n = a[dentro], b[dentro], n
        self.largo = self.t["largo"].to_numpy()

    def ubicar(self, puntos: gpd.GeoSeries) -> pd.DataFrame:
        """Tramo más próximo a cada punto, a qué altura cae y a qué distancia está."""
        i, d = self.t.sindex.nearest(puntos, return_all=False, return_distance=True)
        lineas = self.t.geometry.values[i[1]]
        return pd.DataFrame({"tramo": i[1], "avance": shapely.line_locate_point(lineas, puntos.values),
                             "a_la_calle": d})

    def distancias(self, origen: pd.DataFrame, destino: pd.DataFrame) -> np.ndarray:
        """Metros desde cada origen hasta el destino más próximo."""
        # Los destinos se conectan a un nodo ficticio; Dijkstra parte desde ahí.
        ta, av = destino["tramo"].to_numpy(), destino["avance"].to_numpy()
        fin = np.r_[self.a[ta], self.b[ta]]
        costo = np.r_[av, self.largo[ta] - av]
        enlaces = pd.Series(costo).groupby(fin).min()
        f = np.r_[self.a, enlaces.index.to_numpy()]
        c = np.r_[self.b, np.full(len(enlaces), self.n)]
        # scipy suma los pares repetidos: se deja el más corto. Un largo cero no se guarda.
        p = pd.DataFrame({"f": np.minimum(f, c), "c": np.maximum(f, c),
                          "m": np.maximum(np.r_[self.largo, enlaces.to_numpy()], 1e-6)})
        p = p.groupby(["f", "c"], as_index=False)["m"].min()
        g = coo_matrix((p["m"], (p["f"], p["c"])), (self.n + 1, self.n + 1)).tocsr()
        d = dijkstra(g, directed=False, indices=self.n)
        to, ao = origen["tramo"].to_numpy(), origen["avance"].to_numpy()
        r = np.minimum(d[self.a[to]] + ao, d[self.b[to]] + self.largo[to] - ao)
        # Origen y destino en el mismo tramo: se camina directo entre ambos.
        for tramo, avances in destino.groupby("tramo")["avance"]:
            mismos = to == tramo
            if mismos.any():
                r[mismos] = np.minimum(r[mismos], np.abs(ao[mismos, None] - avances.to_numpy()).min(1))
        return r


def areas_verdes(elementos: list[dict], minimo: float = 450) -> gpd.GeoDataFrame:
    """Plazas, parques y juegos infantiles de uso público con la superficie mínima del INE."""
    filas = []
    for e in elementos:
        t = e.get("tags", {})
        if t.get("leisure") not in ("park", "playground") or t.get("access") in ("private", "customers", "no"):
            continue
        if e["type"] == "way":
            contornos = [e["geometry"]]
        else:
            contornos = [m["geometry"] for m in e.get("members", []) if m.get("role") == "outer" and "geometry" in m]
        for c in contornos:
            if len(c) >= 4:
                filas.append({"nombre": t.get("name"), "tipo": t["leisure"],
                              "geometry": Polygon([(p["lon"], p["lat"]) for p in c]).buffer(0)})
    g = gpd.GeoDataFrame(filas, crs=4326).to_crs(METROS)
    g["m2"] = g.area.round()
    return g[g["m2"] >= minimo].reset_index(drop=True)


def accesos(verdes: gpd.GeoDataFrame, red: Red, paso: float = 15, alcance: float = 30) -> pd.DataFrame:
    """Puntos del contorno, cada 15 m, que tienen una calle a 30 m o menos."""
    borde = shapely.segmentize(verdes.boundary.values, paso)
    puntos, area = shapely.get_coordinates(borde), np.repeat(np.arange(len(verdes)), shapely.get_num_coordinates(borde))
    u = red.ubicar(gpd.GeoSeries(gpd.points_from_xy(puntos[:, 0], puntos[:, 1]), crs=METROS))
    return u.assign(area=area)[u["a_la_calle"] <= alcance].reset_index(drop=True)
