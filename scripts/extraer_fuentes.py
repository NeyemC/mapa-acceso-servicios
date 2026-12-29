"""Opcional. Rehace datos/entrada/ desde los archivos oficiales, que se bajan a mano (ver docs/metodo.md).

Uso: python3 scripts/extraer_fuentes.py CARPETA
CARPETA contiene, ya descomprimidos, el .gdb del INE, los dos .csv del Mineduc y los .shp de Junji y de educación parvularia.
"""
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

from calcular_acceso import COMUNAS, ENTRADA

# Atienden solo a quienes están dentro de un recinto: la cárcel de mujeres y el hospital.
SIN_ACCESO_PUBLICO = {10512, 20484}  # Sonrisas de Bebé (Integra) y Aula Hospitalaria San Sebastián
# No figura con matrícula en 2025, pero sí en los datos de Integra de diciembre de 2026.
SIN_MATRICULA_2025 = [{"codigo": 10523, "nombre": "ALTOS DE PLAYA BLANCA", "red": "Integra", "comuna": "Iquique", "matricula": None}]
# La capa de 2021 lo pone en el centro de Iquique. Se usa el punto de la escuela de la misma caleta.
UBICACION_CORREGIDA = {10521: (-21.11352, -70.119911, "Escuela Caleta San Marcos, Mineduc 2026")}


def plazas(ruta: Path) -> gpd.GeoDataFrame:
    g = gpd.read_file(ruta, where=f"CUT IN {tuple(COMUNAS)}").to_crs(4326)
    g["geometry"] = g.geometry.force_2d().make_valid().set_precision(1e-6)
    return gpd.GeoDataFrame({"nombre": g["NOMBRE_EP"].fillna("").str.strip(), "tipo": g["TIPO_EP"], "uso": g["USO"],
                             "comuna": g["CUT"].map(COMUNAS), "m2": g["SUP_TOTAL_M2"].round()}, geometry=g.geometry)


def colegios(ruta: Path) -> pd.DataFrame:
    """Establecimientos que funcionan y tienen matrícula, con sus alumnos de parvularia y de básica regular."""
    d = pd.read_csv(ruta, sep=";", encoding="utf-8-sig", decimal=",", low_memory=False)
    d = d[d["COD_COM_RBD"].isin(COMUNAS) & (d["ESTADO_ESTAB"] == 1) & (d["MATRICULA"] == 1)
          & ~d["RBD"].isin(SIN_ACCESO_PUBLICO)]
    numero = d[["LATITUD", "LONGITUD"]].apply(lambda c: pd.to_numeric(c.astype(str).str.strip().str.replace(",", ".")))
    return pd.DataFrame({"rbd": d["RBD"], "nombre": d["NOM_RBD"].str.strip(), "comuna": d["COD_COM_RBD"].map(COMUNAS),
                         "parvularia": d["MAT_ENS_1"], "basica": d["MAT_ENS_2"],
                         "lat": numero["LATITUD"], "lon": numero["LONGITUD"]})


def jardines(matricula: Path, junji: Path, capa_2021: Path) -> pd.DataFrame:
    """Jardines de Junji e Integra que funcionan. Los colegios con parvularia salen del directorio, que es más nuevo.

    La lista con matrícula de 2025 dice cuáles funcionan, pero no trae coordenadas. Se toman, por código, de la
    capa de Junji de 2024 y, para Integra, de la capa de 2021. Las excepciones están explicadas en docs/metodo.md.
    """
    d = pd.read_csv(matricula, encoding="utf-8-sig", low_memory=False)
    d = d[d["COD_COM_ESTAB"].isin(COMUNAS) & d["ORIGEN"].isin([2, 3])]
    lista = pd.DataFrame({"codigo": d["ID_ESTAB"], "nombre": d["NOM_ESTAB"].str.strip(), "red": d["ORIGEN"].map({2: "Junji", 3: "Integra"}),
                          "comuna": d["COD_COM_ESTAB"].map(COMUNAS), "matricula": d["N_TOTAL"].astype("Int64")})
    lista = lista[~lista["codigo"].isin(SIN_ACCESO_PUBLICO)]

    j, v = gpd.read_file(junji), gpd.read_file(capa_2021)
    j, v = j[j["COD_COMUN"].isin(COMUNAS)], v[v["COD_COM_ES"].isin(COMUNAS) & (v["ORIGEN"] == 3)]
    puntos = pd.concat([pd.DataFrame({"codigo": g[c].astype(int), "lat": g.geometry.y.round(6), "lon": g.geometry.x.round(6), "ubicacion": f})
                        for g, c, f in ((j, "COD_JUNJI", "Junji 2024"), (v, "ID_ESTAB", "Mineduc 2021"))])
    lista = pd.concat([lista, pd.DataFrame(SIN_MATRICULA_2025).astype({"matricula": "Int64"})])
    t = lista.merge(puntos, on="codigo", how="left", validate="1:1")
    for codigo, (lat, lon, fuente) in UBICACION_CORREGIDA.items():
        t.loc[t["codigo"] == codigo, ["lat", "lon", "ubicacion"]] = [lat, lon, fuente]
    assert t["lat"].notna().all(), "Hay jardines sin ubicación"
    return t.sort_values("codigo")


if __name__ == "__main__":
    carpeta = Path(sys.argv[1])
    uno = lambda patron: next(carpeta.rglob(patron))  # noqa: E731
    ENTRADA.mkdir(parents=True, exist_ok=True)
    p, c = plazas(uno("*.gdb")), colegios(uno("*Directorio_Oficial_EE*.csv"))
    j = jardines(uno("*Resumen_Educacion_Parvularia*.csv"), uno("*junji*.shp"), uno("*establecimientos*parvularia*.shp"))
    p.to_file(ENTRADA / "plazas_ine_2024.geojson", driver="GeoJSON")
    c.sort_values("rbd").to_csv(ENTRADA / "colegios_2026.csv", index=False)
    j.to_csv(ENTRADA / "jardines_2025.csv", index=False)
    print(len(p), "plazas y parques,", len(c), "colegios,", len(j), "jardines")
