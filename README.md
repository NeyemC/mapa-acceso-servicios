# Mapa de acceso a servicios básicos

Cuánto hay que caminar desde cada manzana hasta los servicios básicos, y a cuántas personas les quedan lejos. Mide consultorios, plazas, colegios y jardines en Iquique y Alto Hospicio, con datos públicos y código abierto.

Desarrollado por Neyem Cares ([NeyemC](https://github.com/NeyemC)), con apoyo de inteligencia artificial (Claude) para programar y documentar.

**[Ver el mapa](https://neyemc.github.io/mapa-acceso-servicios/)**

![Cuántos de cuatro estándares de cercanía cumple cada manzana de Iquique y Alto Hospicio](docs/mapa.png)

## Primeros resultados

Personas que viven **más lejos** que el estándar, caminando por las calles:

| Servicio | Estándar | Alto Hospicio | Iquique | Ambas |
|---|---:|---:|---:|---:|
| Consultorio | 1.500 m | 30 % | 20 % | 24 % |
| Plaza o parque | 400 m | 38 % | 14 % | 24 % |
| Colegio con básica | 1.000 m | 22 % | 5 % | 12 % |
| Jardín o parvularia | 400 m | 61 % | 34 % | 45 % |

El **51 %** de las personas en Iquique y el **34 %** en Alto Hospicio vive cerca de los cuatro. En Alto Hospicio, un 16 % (22.360 personas) no tiene ninguno a la distancia recomendada; en Iquique, un 1 %.

Los estándares los propuso el Consejo Nacional de Desarrollo Urbano (CNDU) y los usa el sistema oficial de indicadores urbanos del INE. Son una recomendación, no una ley ([de dónde salen](docs/metodo.md#por-qué-estos-estándares)). Las cifras son de las dos ciudades y cubren a 326.596 personas, cerca del 96 % de ambas comunas. El mapa muestra aparte tres localidades costeras, con 2.035 personas: Altos de Playa Blanca, Alto Los Verdes y Chanavayita.

## Usarlo

El mapa está en [neyemc.github.io/mapa-acceso-servicios](https://neyemc.github.io/mapa-acceso-servicios/). Se puede ver como informe o a pantalla completa; este enlace la abre directo: [vista completa](https://neyemc.github.io/mapa-acceso-servicios/?vista=completa).

Para verlo en tu computador, corre `python3 -m http.server --directory sitio` y abre `http://localhost:8000`. Los datos por manzana están en [`datos/acceso.csv`](datos/acceso.csv).

Para repetir todo desde las fuentes, con Python 3.11 o superior:

```bash
python3 -m venv .venv
source .venv/bin/activate      # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

python3 scripts/descargar_datos.py    # 1. baja las fuentes
python3 scripts/calcular_acceso.py    # 2. calcula las distancias
python3 scripts/generar_mapa.py       # 3. escribe los datos de la página
python3 scripts/revisar_calles.py     #    opcional: busca manzanas donde a OSM le podrían faltar calles
```

Pruebas: `pip install pytest` y luego `pytest`.

## Límites principales

- **No considera** pendientes, rejas, cruces peligrosos ni estado de las veredas.
- **Cerca no significa disponible.** No mide horas, capacidad ni dónde está inscrita cada persona.
- **Los jardines de Junji e Integra son los que tenían matrícula en 2025,** más uno que Integra informa en 2026. No existe una capa reciente con la ubicación de todos: la de Junji es de 2024 y la de Integra, de 2021. El detalle está en [el método](docs/metodo.md#jardines-de-junji-e-integra).
- **Los porcentajes son sobre toda la población,** no solo niños o personas mayores.
- **Incluye colegios y jardines particulares,** que no están al alcance de todos.
- **Una plaza cuenta aunque esté en mal estado** o no tenga vegetación.
- **Solo CESFAM, CECOSF y postas rurales.** No incluye hospitales, SAPU, SAR, salud mental ni centros privados. El detalle está en [el método](docs/metodo.md#consultorios).
- **Faltan** las localidades que el Censo no divide en manzanas, como San Marcos o Caramucho ([por qué](docs/metodo.md#qué-lugares-se-incluyen)), y las manzanas cuya población no aparece en los datos.
- **No hay dato de plazas** en las localidades costeras.
- **Depende del directorio del Minsal.** Si una coordenada está mal, el resultado de su entorno también.

El método y sus alternativas están en [`docs/metodo.md`](docs/metodo.md).

## Lo que viene

- [x] Rutas por las calles de OpenStreetMap
- [x] Plazas del catastro del INE
- [x] Colegios con básica y jardines
- [x] Resumen por manzana: cuántos estándares cumple
- [ ] Población por edad: niños para jardines y colegios, personas mayores para salud
- [x] Actualizar los jardines de Junji e Integra
- [ ] Más comunas y regiones

## Fuentes y licencias

- **Manzanas y población:** INE, Censo de Población y Vivienda 2024, tomadas del [mapa socioeconómico abierto](https://github.com/NeyemC/mapa-socioeconomico-abierto) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es)).
- **Nombres de colegios y jardines:** vienen del Mineduc en mayúsculas y sin tildes. `scripts/nombres.py` los deja legibles; no cambia los datos de entrada.
- **Interfaz:** la misma del mapa socioeconómico abierto, con [MapLibre](https://maplibre.org) (BSD-3-Clause) y la letra Libre Franklin (OFL 1.1). Los nombres de calles vienen de [OpenFreeMap](https://openfreemap.org).
- **Consultorios:** Minsal (DEIS), directorio de establecimientos de salud (CC0), en la versión del 31 de octubre de 2026 de [chile-hub](https://github.com/cortega26/chile-hub).
- **Plazas y parques:** INE, Catastro de Áreas Verdes 2024 (CC BY-SA 4.0).
- **Colegios y jardines:** Mineduc, [directorio de establecimientos 2026](https://datosabiertos.mineduc.cl/directorio-de-establecimientos-educacionales/), [matrícula de parvularia 2025](https://datosabiertos.mineduc.cl/resumen-de-matricula-en-educacion-parvularia-por-establecimiento/) y [educación parvularia 2021](https://geoportal.cl/geoportal/catalog/35553/Establecimientos%20Educaci%C3%B3n%20Parvularia). Junji, [jardines infantiles 2024](https://geoportal.cl/geoportal/catalog/34965/Jardines%20Infantiles%20JUNJI).
- **Calles:** © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), 28 de diciembre de 2026 ([ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)).
- **Estándares:** CNDU, [informe completo](https://cndt.cl/wp-content/uploads/2024/03/1.-PROPUESTA-SISTEMA-DE-INDICADORES-Y-ESTANDARES-DE-DESARROLLO-URBANO-1_compressed.pdf) y [resumen](https://cndt.cl/wp-content/uploads/2024/03/Sistema-de-Indicadores-y-Estandares-de-Calidad-de-Vida-Urbana-1.pdf). Promedios oficiales: [SIEDU](https://www.ine.gob.cl/herramientas/portal-de-mapas/siedu), INE.

Código con licencia [MIT](LICENSE). El extracto de `datos/osm/` conserva la licencia ODbL y los de `datos/entrada/`, la de su fuente. Los resultados de `datos/acceso.csv` y `sitio/` se comparten con CC BY-SA 4.0. Ninguna de estas instituciones respalda el proyecto.
