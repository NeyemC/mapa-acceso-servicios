"""Paso 2. Distancia caminando desde cada manzana a los cuatro servicios básicos.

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

from red import METROS, Red, accesos, leer_osm, tramos

RAIZ = Path(__file__).resolve().parents[1]
OSM = RAIZ / "datos" / "osm" / "iquique_alto_hospicio_2026-12-28.json.gz"
COMUNAS = {1101: "Iquique", 1107: "Alto Hospicio"}
CAJA = (-70.25, -21.25, -70.03, -20.15)  # toda la costa de Iquique y Alto Hospicio
ENTRADA = RAIZ / "datos" / "entrada"
LEJOS_DE_LA_RED = 250     # metros; más allá, el punto no se lleva a la calle más próxima
DESVIO = 1.26             # ruta típica / línea recta
# Distancia máxima en metros propuesta por el CNDU.
ESTANDARES = {"salud": 1500, "plaza": 400, "basica": 1000, "inicial": 400}
SEMILADO = 20037508.342789244


def leer_manzanas(ruta: Path) -> gpd.GeoDataFrame:
    """Todas las manzanas del Censo en las dos comunas. Las entidades rurales no entran: su centro puede caer en el desierto.

    El INE pone nombre a las manzanas de localidades separadas de la ciudad, y ese nombre las distingue aquí.
    """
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
                        datos[p["id"]] = (p["cut"], p.get("per"), p.get("nom"))
    return gpd.GeoDataFrame(
        {"id": list(partes), "cut": [datos[i][0] for i in partes],
         "personas": [datos[i][1] or 0 for i in partes],
         "localidad": [(datos[i][2] or "").replace("los Verdes", "Los Verdes") for i in partes]},
        geometry=[shapely.union_all(v) for v in partes.values()], crs=3857).to_crs(METROS)


def leer_consultorios(ruta: Path) -> gpd.GeoDataFrame:
    """CESFAM, CECOSF y postas rurales vigentes. No incluye hospitales ni urgencias."""
    d = pd.read_parquet(ruta)
    d = d[d["codigo_comuna"].isin([f"{c:05d}" for c in COMUNAS])
          & d["tipo_establecimiento"].str.contains("CESFAM|CECOSF|PSR")
          & d["estado_funcionamiento"].str.startswith("Vigente")
          & d["latitud"].notna()]
    nombre = (d["nombre_establecimiento"]
              .str.replace("Centro Comunitario de Salud Familiar", "CECOSF")
              .str.replace("Centro de Salud Familiar", "CESFAM"))
    return gpd.GeoDataFrame(
        {"nombre": nombre.values}, geometry=gpd.points_from_xy(d["longitud"], d["latitud"]),
        crs=4326).to_crs(METROS)


def puntos(d: pd.DataFrame) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(d[["nombre"]].reset_index(drop=True),
                            geometry=gpd.points_from_xy(d["lon"], d["lat"]), crs=4326).to_crs(METROS)


def leer_plazas() -> gpd.GeoDataFrame:
    """Plazas y parques de uso público del catastro del INE."""
    g = gpd.read_file(ENTRADA / "plazas_ine_2024.geojson").to_crs(METROS)
    return g[g["uso"] == "PÚBLICO"].reset_index(drop=True)


def leer_educacion() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    """Colegios con básica regular, y todo lo que imparte educación inicial (jardines y colegios)."""
    colegios = pd.read_csv(ENTRADA / "colegios_2026.csv")
    jardines = pd.read_csv(ENTRADA / "jardines_2025.csv")
    inicial = pd.concat([colegios[colegios["parvularia"] > 0], jardines])
    return puntos(colegios[colegios["basica"] > 0]), puntos(inicial)


def a_cada_servicio(m: gpd.GeoDataFrame, s: gpd.GeoDataFrame, red: Red) -> np.ndarray:
    """Metros desde cada manzana (columnas) hasta cada servicio (filas); infinito si no se puede medir.

    Un servicio lejos de la red (una caleta fuera del área descargada) no se lleva a la calle más
    próxima, porque aparecería en la ciudad. Donde la manzana está lejos de la red, se usa la línea recta.
    """
    centro = m.centroid
    origen, destino = red.ubicar(centro), red.ubicar(s.geometry)
    recta = np.array([centro.distance(p) for p in s.geometry]) * DESVIO
    d = np.array([red.distancias(origen, destino.iloc[[i]]) if destino["a_la_calle"].iloc[i] <= LEJOS_DE_LA_RED
                  else np.full(len(m), np.inf) for i in range(len(s))])
    return np.where(origen["a_la_calle"].to_numpy() > LEJOS_DE_LA_RED, recta, d)


def resumen(d: pd.DataFrame, columna: str, estandar: int) -> dict:
    lejos = d.loc[d[columna] > estandar, "personas"].sum()
    return {"personas": int(d["personas"].sum()), "lejos": int(lejos),
            "pct": round(float(100 * lejos / d["personas"].sum()), 2)}


def main() -> None:
    m = leer_manzanas(RAIZ / "fuentes" / "manzanas_r01.pmtiles")
    red = Red(tramos(leer_osm(OSM)))
    origen = red.ubicar(m.centroid)
    m["comuna"] = m["cut"].map(COMUNAS)

    consultorios, plazas = leer_consultorios(RAIZ / "fuentes" / "salud.parquet"), leer_plazas()
    basica, inicial = leer_educacion()
    for clave, s in (("salud", consultorios), ("basica", basica), ("inicial", inicial)):
        d = a_cada_servicio(m, s, red)
        m[f"{clave}_m"], m[clave] = d.min(0).round(1), s["nombre"].values[d.argmin(0)]
        s.to_parquet(RAIZ / "fuentes" / f"{clave}.puntos.parquet")
    recta = m.centroid.distance(plazas.union_all()) * DESVIO
    m["plaza_m"] = np.where(origen["a_la_calle"] > LEJOS_DE_LA_RED, recta,
                            red.distancias(origen, accesos(plazas, red))).round(1)
    # El catastro de plazas no llega a las localidades de la costa: ahí no hay dato y se cuentan tres servicios.
    m.loc[m["localidad"] != "", "plaza_m"] = np.nan
    m["cumple"] = sum((m[f"{k}_m"] <= e).astype(int) for k, e in ESTANDARES.items())
    m["a_la_calle_m"] = origen["a_la_calle"].round().values

    columnas = ["id", "comuna", "localidad", "personas", "cumple", "salud_m", "salud", "plaza_m", "basica_m", "basica",
                "inicial_m", "inicial", "a_la_calle_m"]
    m[columnas].sort_values("id").to_csv(RAIZ / "datos" / "acceso.csv", index=False)
    m.to_parquet(RAIZ / "fuentes" / "acceso.parquet")
    plazas.to_parquet(RAIZ / "fuentes" / "plazas.parquet")

    print(f"Red: {red.largo.sum() / 1000:.0f} km, {100 * red.descartado:.1f} % descartado por no estar conectado")
    print(f"{len(consultorios)} consultorios, {len(plazas)} plazas, {len(basica)} con básica, {len(inicial)} con inicial")
    ciudad = m[m["localidad"] == ""]
    grupos = [("Ciudades", ciudad), *ciudad.groupby("comuna"), *m[m["localidad"] != ""].groupby("localidad")]
    for clave, estandar in ESTANDARES.items():
        for nombre, g in grupos:
            if g[f"{clave}_m"].isna().any():
                continue
            print(clave, nombre, resumen(g, f"{clave}_m", estandar))
    for nombre, g in grupos:
        por = g.groupby("cumple")["personas"].sum()
        print("Estándares que cumple,", nombre, (100 * por / por.sum()).round(1).to_dict(), por.to_dict())


if __name__ == "__main__":
    main()
