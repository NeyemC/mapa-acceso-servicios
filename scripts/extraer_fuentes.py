"""Opcional. Rehace datos/entrada/ desde los archivos oficiales, que se bajan a mano (ver docs/metodo.md).

Uso: python3 scripts/extraer_fuentes.py CARPETA
CARPETA contiene, ya descomprimidos, el .gdb del INE, el .csv del Mineduc y el .shp de educación parvularia.
"""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

from calcular_acceso import COMUNAS, ENTRADA


def plazas(ruta: Path) -> gpd.GeoDataFrame:
    g = gpd.read_file(ruta, where=f"CUT IN {tuple(COMUNAS)}").to_crs(4326)
    g["geometry"] = g.geometry.force_2d().make_valid().set_precision(1e-6)
    return gpd.GeoDataFrame({"nombre": g["NOMBRE_EP"].fillna("").str.strip(), "tipo": g["TIPO_EP"], "uso": g["USO"],
                             "comuna": g["CUT"].map(COMUNAS), "m2": g["SUP_TOTAL_M2"].round()}, geometry=g.geometry)


def colegios(ruta: Path) -> pd.DataFrame:
    """Establecimientos que funcionan y tienen matrícula, con sus alumnos de parvularia y de básica regular."""
    d = pd.read_csv(ruta, sep=";", encoding="utf-8-sig", decimal=",", low_memory=False)
    d = d[d["COD_COM_RBD"].isin(COMUNAS) & (d["ESTADO_ESTAB"] == 1) & (d["MATRICULA"] == 1)]
    numero = d[["LATITUD", "LONGITUD"]].apply(lambda c: pd.to_numeric(c.astype(str).str.strip().str.replace(",", ".")))
    return pd.DataFrame({"rbd": d["RBD"], "nombre": d["NOM_RBD"].str.strip(), "comuna": d["COD_COM_RBD"].map(COMUNAS),
                         "parvularia": d["MAT_ENS_1"], "basica": d["MAT_ENS_2"],
                         "lat": numero["LATITUD"], "lon": numero["LONGITUD"]})


def jardines(ruta: Path) -> pd.DataFrame:
    """Jardines de Junji e Integra. Los colegios con parvularia salen del directorio, que es más nuevo."""
    d = gpd.read_file(ruta)
    d = d[d["COD_COM_ES"].isin(COMUNAS) & d["ORIGEN"].isin([2, 3])]
    return pd.DataFrame({"nombre": d["NOM_ESTAB"].str.strip(), "red": d["ORIGEN"].map({2: "Junji", 3: "Integra"}),
                         "comuna": d["COD_COM_ES"].map(COMUNAS), "matricula": d["N_TOTAL"].astype(int),
                         "lat": d.geometry.y.round(6), "lon": d.geometry.x.round(6)})


if __name__ == "__main__":
    carpeta = Path(sys.argv[1])
    uno = lambda patron: next(carpeta.rglob(patron))  # noqa: E731
    ENTRADA.mkdir(parents=True, exist_ok=True)
    p, c, j = plazas(uno("*.gdb")), colegios(uno("*Directorio_Oficial_EE*.csv")), jardines(uno("*parvularia*.shp"))
    p.to_file(ENTRADA / "plazas_ine_2024.geojson", driver="GeoJSON")
    c.sort_values("rbd").to_csv(ENTRADA / "colegios_2026.csv", index=False)
    j.to_csv(ENTRADA / "jardines_2021.csv", index=False)
    print(len(p), "plazas y parques,", len(c), "colegios,", len(j), "jardines")
