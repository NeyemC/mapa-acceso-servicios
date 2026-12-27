"""Paso 1. Baja las fuentes a fuentes/, en versiones fijas para que el resultado se pueda repetir."""
from pathlib import Path
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parents[1]
GITHUB = "https://raw.githubusercontent.com"
FUENTES = {
    # Manzanas y población del Censo 2024 (INE), ya ordenadas en el mapa socioeconómico abierto.
    "manzanas_r01.pmtiles": f"{GITHUB}/NeyemC/mapa-socioeconomico-abierto/33543c6545d2443d50ae04b8f3ef0bccf3f3e91b/sitio/datos/r01/manzanas.pmtiles",
    # Directorio de establecimientos de salud (Minsal, DEIS), publicado por chile-hub.
    "salud.parquet": f"{GITHUB}/cortega26/chile-hub/96e3cacf939a46d1574a1bc01f63495a978d6822/data/normalized/establecimientos_salud.parquet",
}

if __name__ == "__main__":
    (RAIZ / "fuentes").mkdir(exist_ok=True)
    for nombre, url in FUENTES.items():
        with urlopen(url, timeout=120) as r:
            contenido = r.read()
        (RAIZ / "fuentes" / nombre).write_bytes(contenido)
        print(f"{nombre:24} {len(contenido) / 1e6:5.2f} MB")
