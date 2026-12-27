"""Paso 2. Distancia caminando desde cada manzana al consultorio y a la plaza más cercanos.

El método está en docs/metodo.md.
"""
import gzip
import math
from pathlib import Path

import geopandas as gpd
import mapbox_vector_tile
import numpy as np
import pandas as pd
import shapely
from pmtiles.reader import MmapSource, Reader
from shapely.geometry import shape

from red import METROS, Red, accesos, areas_verdes, leer_osm, tramos

RAIZ = Path(__file__).resolve().parents[1]
OSM = RAIZ / "datos" / "osm" / "iquique_alto_hospicio_2026-12-27.json.gz"
COMUNAS = {1101: "Iquique", 1107: "Alto Hospicio"}
CAJA = (-70.20, -20.40, -70.03, -20.15)
ESTANDAR_SALUD = 1500     # metros, propuestas del CNDU
ESTANDAR_PLAZA = 400
SEMILADO = 20037508.342789244


def leer_manzanas(ruta: Path) -> gpd.GeoDataFrame:
    with open(ruta, "rb") as f:
        lector = Reader(MmapSource(f))
        z = lector.header()["max_zoom"]
        n, lado = 2**z, 2 * SEMILADO / 2**z

        def tesela(lon, lat):
            y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2
            return int((lon + 180) / 360 * n), int(y * n)

        (x0, y0), (x1, y1) = tesela(CAJA[0], CAJA[3]), tesela(CAJA[2], CAJA[1])
        partes, datos = {}, {}
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                crudo = lector.get(z, x, y)
                if not crudo:
                    continue
                if crudo[:2] == b"\x1f\x8b":
                    crudo = gzip.decompress(crudo)
                for capa in mapbox_vector_tile.decode(crudo).values():
                    e = capa["extent"]
                    for rasgo in capa["features"]:
                        p = rasgo["properties"]
                        if p["cut"] not in COMUNAS or p["t"] != "manzana":
                            continue
                        g = shapely.transform(shape(rasgo["geometry"]), lambda c: np.c_[
                            c[:, 0] / e * lado + x * lado - SEMILADO,
                            SEMILADO - (y + 1) * lado + c[:, 1] / e * lado])
                        partes.setdefault(p["id"], []).append(g.buffer(0))
                        datos[p["id"]] = (p["cut"], p.get("per"))
    return gpd.GeoDataFrame(
        {"id": list(partes), "cut": [datos[i][0] for i in partes],
         "personas": [datos[i][1] or 0 for i in partes]},
        geometry=[shapely.union_all(v) for v in partes.values()], crs=3857).to_crs(METROS)


def leer_consultorios(ruta: Path) -> gpd.GeoDataFrame:
    """CESFAM y CECOSF vigentes. No incluye hospitales, urgencias ni postas rurales."""
    d = pd.read_parquet(ruta)
    d = d[d["codigo_comuna"].isin([f"{c:05d}" for c in COMUNAS])
          & d["tipo_establecimiento"].str.contains("CESFAM|CECOSF")
          & d["estado_funcionamiento"].str.startswith("Vigente")
          & d["latitud"].notna()]
    nombre = (d["nombre_establecimiento"]
              .str.replace("Centro Comunitario de Salud Familiar", "CECOSF")
              .str.replace("Centro de Salud Familiar", "CESFAM"))
    return gpd.GeoDataFrame(
        {"nombre": nombre.values}, geometry=gpd.points_from_xy(d["longitud"], d["latitud"]),
        crs=4326).to_crs(METROS)


def resumen(d: pd.DataFrame, columna: str, estandar: int) -> dict:
    lejos = d.loc[d[columna] > estandar, "personas"].sum()
    return {"personas": int(d["personas"].sum()), "lejos": int(lejos),
            "pct": round(float(100 * lejos / d["personas"].sum()), 1)}


def main() -> None:
    m = leer_manzanas(RAIZ / "fuentes" / "manzanas_r01.pmtiles")
    s = leer_consultorios(RAIZ / "fuentes" / "salud.parquet")
    osm = leer_osm(OSM)
    red = Red(tramos(osm))
    verdes = areas_verdes(osm)

    origen = red.ubicar(m.centroid)
    destino = red.ubicar(s.geometry)
    a_cada_uno = np.array([red.distancias(origen, destino.iloc[[i]]) for i in range(len(s))])
    m["comuna"] = m["cut"].map(COMUNAS)
    m["salud_m"] = a_cada_uno.min(0).round(1)
    m["consultorio"] = s["nombre"].values[a_cada_uno.argmin(0)]
    m["plaza_m"] = red.distancias(origen, accesos(verdes, red)).round(1)
    m["a_la_calle_m"] = origen["a_la_calle"].round().values

    m[["id", "comuna", "personas", "salud_m", "consultorio", "plaza_m", "a_la_calle_m"]].sort_values("id").to_csv(
        RAIZ / "datos" / "acceso.csv", index=False)
    m.to_parquet(RAIZ / "fuentes" / "acceso.parquet")
    s.to_parquet(RAIZ / "fuentes" / "consultorios.parquet")
    verdes.to_parquet(RAIZ / "fuentes" / "verdes.parquet")

    print(f"Red: {red.largo.sum() / 1000:.0f} km, {100 * red.descartado:.1f} % descartado por no estar conectado")
    print(f"{len(s)} consultorios, {len(verdes)} plazas y parques")
    for servicio, columna, estandar in (("Consultorio", "salud_m", ESTANDAR_SALUD), ("Plaza", "plaza_m", ESTANDAR_PLAZA)):
        for nombre, g in [("Total", m), *m.groupby("comuna")]:
            print(servicio, nombre, resumen(g, columna, estandar))


if __name__ == "__main__":
    main()
