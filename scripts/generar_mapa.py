"""Paso 3. Escribe los datos que lee la página: sitio/datos/."""
import json
from pathlib import Path

import geopandas as gpd

from calcular_acceso import ENTRADA, ESTANDARES, LEJOS_DE_LA_RED, resumen
from nombres import legible

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "sitio" / "datos"
LETRA = {"salud": "s", "plaza": "z", "basica": "b", "inicial": "j"}  # nombres cortos: el archivo pesa la mitad
# Cortes de color en metros. El tercero es siempre el estándar: hasta ahí, azul; después, naranjo.
CORTES = {"salud": (500, 1000, 1500, 2000, 3000), "plaza": (150, 300, 400, 600, 1000),
          "basica": (300, 600, 1000, 1500, 2000), "inicial": (150, 300, 400, 600, 1000)}
TITULOS = {
    "salud": "Una de cada cuatro personas vive a más de 1,5 km de un consultorio",
    "plaza": "Una de cada cuatro personas vive a más de 400 m de una plaza",
    "basica": "Una de cada ocho personas vive a más de 1 km de un colegio con básica",
    "inicial": "Más de cuatro de cada diez personas viven a más de 400 m de un jardín",
}


def escribir(nombre: str, contenido) -> None:
    texto = json.dumps(contenido, ensure_ascii=False, separators=(",", ":"))
    (DATOS / nombre).write_text(texto, encoding="utf-8")
    print(f"sitio/datos/{nombre:20} {len(texto.encode()) / 1e6:.2f} MB")


def geojson(g: gpd.GeoDataFrame, metros: float = 0) -> dict:
    if metros:
        g = g.assign(geometry=g.simplify(metros))
    g = g.to_crs(4326)
    g["geometry"] = g.geometry.set_precision(1e-6)
    return json.loads(g[~g.is_empty].to_json(drop_id=True))


def main() -> None:
    fuentes = RAIZ / "fuentes"
    DATOS.mkdir(parents=True, exist_ok=True)
    m = gpd.read_parquet(fuentes / "acceso.parquet")
    m = m[["id", "cut", "personas", "cumple", *(f"{k}_m" for k in LETRA), "salud", "basica", "inicial", "a_la_calle_m",
           "comuna", "localidad", "geometry"]]

    localidades = sorted(set(m["localidad"]) - {""})

    # Los nombres de los servicios se guardan una sola vez y cada manzana apunta a su posición.
    nombres = sorted({*m["salud"], *m["basica"], *m["inicial"]})
    lugar = {n: i for i, n in enumerate(nombres)}
    corto = gpd.GeoDataFrame({
        "id": m["id"], "c": m["cut"], "p": m["personas"].astype(int), "u": m["cumple"],
        "o": m["localidad"].map({"": 0, **{n: i + 1 for i, n in enumerate(localidades)}}),
        # -1 es "sin dato".
        **{letra: m[f"{k}_m"].round(-1).fillna(-1).astype(int) for k, letra in LETRA.items()},
        # El color sale del cálculo exacto y no de la distancia redondeada.
        **{f"{letra}t": sum((m[f"{k}_m"] > c).astype(int) for c in CORTES[k]) for k, letra in LETRA.items()},
        **{f"{LETRA[k]}l": m[k].map(lugar) for k in ("salud", "basica", "inicial")},
        "r": (m["a_la_calle_m"] > LEJOS_DE_LA_RED).astype(int),
    }, geometry=m.geometry, crs=m.crs)
    corto.loc[m["plaza_m"].isna(), "zt"] = -1
    centro = m.geometry.representative_point().to_crs(4326)
    corto["x"], corto["y"] = centro.x.round(5), centro.y.round(5)
    escribir("manzanas.geojson", geojson(corto, 1))
    escribir("plazas.geojson", geojson(gpd.read_parquet(fuentes / "plazas.parquet")[["nombre", "geometry"]], 1))
    puntos = []
    for k in ("salud", "basica", "inicial"):
        s = gpd.read_parquet(fuentes / f"{k}.puntos.parquet").assign(k=LETRA[k])
        s["nombre"] = s["nombre"].map(legible)
        puntos += geojson(s)["features"]
    escribir("servicios.geojson", {"type": "FeatureCollection", "features": puntos})
    escribir("comunas.geojson", json.loads((ENTRADA / "comunas_r01.geojson").read_text(encoding="utf-8")))

    ciudad, costa = m[m["localidad"] == ""], m[m["localidad"] != ""]
    grupos = [(n, ciudad[ciudad["comuna"] == n]) for n in ("Alto Hospicio", "Iquique")] + [("Ambas", ciudad), ("Localidades costeras", costa)]

    def vista(g):
        a, b, c, d = g[g["personas"] > 0].to_crs(4326).total_bounds
        return [[round(a, 4), round(b, 4)], [round(c, 4), round(d, 4)]]

    vistas = {n: vista(g[g["a_la_calle_m"] <= LEJOS_DE_LA_RED]) for n, g in grupos[:2]}
    cumple = [[round(float(100 * g.loc[g["cumple"] == i, "personas"].sum() / g["personas"].sum()), 4) for _, g in grupos]
              for i in range(5)]
    todos = dict(zip([n for n, _ in grupos], cumple[4]))
    escribir("resumen.json", {
        "grupos": [n for n, _ in grupos], "vistas": vistas,
        "localidades": {n: vista(costa[costa["localidad"] == n]) for n in localidades},
        "personas": [int(g["personas"].sum()) for _, g in grupos], "nombres": [legible(n) for n in nombres], "cumple": cumple, "estandares": ESTANDARES, "cortes": CORTES,
        "sin_ninguno": int(ciudad.loc[(ciudad["cumple"] == 0) & (ciudad["comuna"] == "Alto Hospicio"), "personas"].sum()),
        "titulos": {"resumen": f"En Iquique, el {todos['Iquique']:.0f} % vive cerca de los cuatro servicios básicos; "
                               f"en Alto Hospicio, el {todos['Alto Hospicio']:.0f} %", **TITULOS},
        "lejos": {k: {"personas": resumen(ciudad, f"{k}_m", e)["lejos"],
                      "pct": [None if g[f"{k}_m"].isna().any() else resumen(g, f"{k}_m", e)["pct"] for _, g in grupos]} for k, e in ESTANDARES.items()},
    })


if __name__ == "__main__":
    main()
