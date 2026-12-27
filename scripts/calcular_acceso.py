"""Paso 2. Distancia caminando desde el centroide de cada manzana al consultorio más cercano.

Se camina por los espacios entre manzanas (ver docs/metodo.md).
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
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt
from shapely.geometry import shape
from skimage.graph import MCP_Geometric

RAIZ = Path(__file__).resolve().parents[1]
METROS = 32719            # UTM 19 sur
COMUNAS = {1101: "Iquique", 1107: "Alto Hospicio"}
CAJA = (-70.20, -20.40, -70.03, -20.15)
ESTANDAR_SALUD = 1500     # metros, propuesta del CNDU
CELDA = 4                 # metros por lado
MAX_A_MANZANA = 120       # más lejos de una manzana se asume que no se camina
DESVIO = 1.26             # ruta típica / línea recta; solo para manzanas sin ruta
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


def distancias(manzanas: gpd.GeoDataFrame, servicios: gpd.GeoDataFrame) -> pd.DataFrame:
    """Metros caminando desde el centroide (llevado a la calle más próxima) al servicio más cercano."""
    x0, y0, x1, y1 = manzanas.total_bounds + np.array([-200, -200, 200, 200])
    nx, ny = int((x1 - x0) / CELDA), int((y1 - y0) / CELDA)
    # Se encoge 1 m cada manzana para no cerrar los pasajes angostos.
    ocupado = rasterize(((g, 1) for g in manzanas.buffer(-1) if not g.is_empty), (ny, nx),
                        transform=from_origin(x0, y1, CELDA, CELDA), dtype="uint8")
    calle = (ocupado == 0) & (distance_transform_edt(ocupado == 0) * CELDA <= MAX_A_MANZANA)
    costo = np.where(calle, 1.0, -1.0)
    cercana = distance_transform_edt(~calle, return_distances=False, return_indices=True)

    def celdas(puntos):
        f = np.clip(((y1 - puntos.y) / CELDA).astype(int), 0, ny - 1)
        c = np.clip(((puntos.x - x0) / CELDA).astype(int), 0, nx - 1)
        return cercana[0][f, c], cercana[1][f, c]

    centro = manzanas.centroid
    origen, destino = celdas(centro), celdas(servicios.geometry)
    ruta = np.array([MCP_Geometric(costo).find_costs([(f, c)])[0][origen] * CELDA
                     for f, c in zip(*destino)])
    recta = np.array([centro.distance(p) for p in servicios.geometry])
    sin_ruta = np.isinf(ruta.min(0))
    final = np.where(sin_ruta, recta * DESVIO, ruta)
    return pd.DataFrame({"metros": final.min(0).round(), "cercano": servicios["nombre"].values[final.argmin(0)],
                         "sin_ruta": sin_ruta}, index=manzanas.index)


def resumen(d: pd.DataFrame, estandar: int = ESTANDAR_SALUD) -> dict:
    lejos = d.loc[d["metros"] > estandar, "personas"].sum()
    return {"personas": int(d["personas"].sum()), "lejos": int(lejos),
            "pct": 100 * lejos / d["personas"].sum()}


def main() -> None:
    m = leer_manzanas(RAIZ / "fuentes" / "manzanas_r01.pmtiles")
    s = leer_consultorios(RAIZ / "fuentes" / "salud.parquet")
    m = m.join(distancias(m, s))
    m["comuna"] = m["cut"].map(COMUNAS)
    (RAIZ / "datos").mkdir(exist_ok=True)
    m[["id", "comuna", "personas", "metros", "cercano", "sin_ruta"]].sort_values("id").to_csv(
        RAIZ / "datos" / "acceso_salud.csv", index=False)
    m.to_parquet(RAIZ / "fuentes" / "acceso_salud.parquet")
    s.to_parquet(RAIZ / "fuentes" / "consultorios.parquet")
    print("Total", resumen(m))
    for comuna, g in m.groupby("comuna"):
        print(comuna, resumen(g))
    print("Consultorios:", len(s), "| manzanas sin ruta:", int(m["sin_ruta"].sum()))


if __name__ == "__main__":
    main()
