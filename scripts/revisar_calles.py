"""Revisión opcional: busca manzanas donde a OpenStreetMap podrían faltarle calles.

Compara la distancia por la red con otra que camina por los espacios entre manzanas.
Las diferencias grandes no prueban un error: indican dónde conviene mirar el mapa.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt
from shapely.geometry import box
from skimage.graph import MCP_Geometric

from calcular_acceso import RAIZ

CELDA = 4                 # metros por lado
MAX_A_MANZANA = 120       # más lejos de una manzana se asume que no se camina
DESVIO = 1.26             # ruta típica / línea recta; solo para manzanas sin ruta
DIFERENCIA = 500          # metros


def entre_manzanas(manzanas: gpd.GeoDataFrame, servicios: gpd.GeoDataFrame) -> pd.DataFrame:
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


def main() -> None:
    m = gpd.read_parquet(RAIZ / "fuentes" / "acceso.parquet")
    m = m[m["localidad"] == ""].reset_index(drop=True)
    s = gpd.read_parquet(RAIZ / "fuentes" / "salud.puntos.parquet")
    s = s[s.within(box(*m.total_bounds))].reset_index(drop=True)  # sin las postas de las caletas
    m["entre_manzanas"] = entre_manzanas(m, s)["metros"]
    m["diferencia"] = m["salud_m"] - m["entre_manzanas"]
    raras = m[(m["personas"] > 0) & (m["diferencia"].abs() > DIFERENCIA)]
    print(f"{len(raras)} manzanas y {raras['personas'].sum()} personas con más de {DIFERENCIA} m de diferencia")
    print(raras.sort_values("personas", ascending=False)[
        ["id", "comuna", "personas", "salud_m", "entre_manzanas", "a_la_calle_m"]].to_string(index=False))


if __name__ == "__main__":
    main()
