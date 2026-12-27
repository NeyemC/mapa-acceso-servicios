# Mapa de acceso a servicios básicos

Cuánto hay que caminar desde cada manzana hasta los servicios básicos, y a cuántas personas les quedan lejos. Parte por los consultorios y las plazas de Iquique y Alto Hospicio, con datos públicos y código abierto.

Desarrollado por Neyem Cares ([NeyemC](https://github.com/NeyemC)), con apoyo de inteligencia artificial (Claude) para programar y documentar.

![Distancia al consultorio más cercano por manzana en Iquique y Alto Hospicio](docs/mapa.png)

## Primeros resultados

Personas que viven más lejos que el estándar, caminando por las calles:

| | Consultorio (1.500 m) | Plaza o parque (400 m), provisorio |
|---|---:|---:|
| Alto Hospicio | 40.542 (30 %) | 75.418 (55 %) |
| Iquique | 39.593 (21 %) | 86.579 (45 %) |
| **Ambas** | **80.135 (24 %)** | **161.997 (49 %)** |

> **El dato de plazas es provisorio.** Usa las que figuran en OpenStreetMap: si una plaza no está dibujada, aquí falta. Falta contrastarlo con el catastro del INE.

Los estándares son los que propuso el Consejo Nacional de Desarrollo Urbano (CNDU). El cálculo cubre a 327.311 personas, cerca del 96 % de ambas comunas.

## Usarlo

Para ver el mapa, abre `sitio/index.html` en el navegador. Los datos por manzana están en [`datos/acceso.csv`](datos/acceso.csv).

Para repetir todo desde las fuentes, con Python 3.11 o superior:

```bash
python3 -m venv .venv
source .venv/bin/activate      # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

python3 scripts/descargar_datos.py    # 1. baja las fuentes
python3 scripts/calcular_acceso.py    # 2. calcula las distancias
python3 scripts/generar_mapa.py       # 3. genera la página
python3 scripts/revisar_calles.py     #    opcional: busca manzanas donde a OSM le podrían faltar calles
```

Pruebas: `pip install pytest` y luego `pytest`.

## Límites principales

- **No considera** pendientes, rejas, cruces peligrosos ni estado de las veredas.
- **Cerca no significa disponible.** No mide horas, capacidad ni dónde está inscrita cada persona.
- **Una plaza cuenta aunque esté en mal estado** o no tenga vegetación.
- **Solo CESFAM y CECOSF.** No incluye hospitales, SAPU, SAR ni postas rurales.
- **Faltan** las localidades rurales y las manzanas cuya población no aparece en los datos.
- **Depende del directorio del Minsal.** Si una coordenada está mal, el resultado de su entorno también.

El método y sus alternativas están en [`docs/metodo.md`](docs/metodo.md).

## Lo que viene

- [x] Rutas por las calles de OpenStreetMap
- [ ] Contrastar las plazas con el catastro del INE
- [ ] Jardines infantiles y colegios con básica
- [ ] Resumen por manzana: cuántos estándares cumple
- [ ] Más comunas y regiones

## Fuentes y licencias

- **Manzanas y población:** INE, Censo de Población y Vivienda 2024, tomadas del [mapa socioeconómico abierto](https://github.com/NeyemC/mapa-socioeconomico-abierto) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es)).
- **Consultorios:** Minsal (DEIS), directorio de establecimientos de salud (CC0), publicado por [chile-hub](https://github.com/cortega26/chile-hub).
- **Calles y plazas:** © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), 27 de diciembre de 2026 ([ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)).
- **Estándares:** [CNDU](https://cndt.cl/wp-content/uploads/2024/03/Sistema-de-Indicadores-y-Estandares-de-Calidad-de-Vida-Urbana-1.pdf).

Código con licencia [MIT](LICENSE). El extracto de `datos/osm/` conserva la licencia ODbL. Los resultados de `datos/acceso.csv` y `sitio/` se comparten con CC BY-SA 4.0. Ninguna de estas instituciones respalda el proyecto.
