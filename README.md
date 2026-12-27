# Mapa de acceso a servicios básicos

Cuánto hay que caminar desde cada manzana hasta los servicios básicos, y a cuántas personas les quedan lejos. Parte por los consultorios de Iquique y Alto Hospicio, con datos públicos y código abierto.

Desarrollado por Neyem Cares ([NeyemC](https://github.com/NeyemC)), con apoyo de inteligencia artificial (Claude) para programar y documentar.

![Distancia al consultorio más cercano por manzana en Iquique y Alto Hospicio](docs/mapa.png)

> **Versión preliminar.** Las rutas son aproximadas: todavía no usan las calles de OpenStreetMap.

## Primer resultado

| | Personas a más de 1.500 m de un consultorio | Porcentaje |
|---|---:|---:|
| Alto Hospicio | 45.248 | 33 % |
| Iquique | 41.242 | 22 % |
| **Ambas** | **86.490** | **26 %** |

El estándar de 1.500 m es el que propuso el Consejo Nacional de Desarrollo Urbano (CNDU). El cálculo cubre a 327.311 personas, cerca del 96 % de ambas comunas.

## Usarlo

Para ver el mapa, abre `sitio/index.html` en el navegador. Los datos por manzana están en [`datos/acceso_salud.csv`](datos/acceso_salud.csv).

Para repetir todo desde las fuentes, con Python 3.11 o superior:

```bash
python3 -m venv .venv
source .venv/bin/activate      # en Windows: .venv\Scripts\activate
pip install -r requirements.txt

python3 scripts/descargar_datos.py    # 1. baja las fuentes
python3 scripts/calcular_acceso.py    # 2. calcula las distancias
python3 scripts/generar_mapa.py       # 3. genera la página
```

Pruebas: `pip install pytest` y luego `pytest`.

## Límites principales

- **No considera** pendientes, rejas, cruces peligrosos ni estado de las veredas.
- **Cerca no significa disponible.** No mide horas, capacidad ni dónde está inscrita cada persona.
- **Solo CESFAM y CECOSF.** No incluye hospitales, SAPU, SAR ni postas rurales.
- **Faltan** las localidades rurales y las manzanas cuya población no aparece en los datos.
- **Depende del directorio del Minsal.** Si una coordenada está mal, el resultado de su entorno también.

El método y sus alternativas están en [`docs/metodo.md`](docs/metodo.md).

## Lo que viene

- [ ] Recalcular con las calles de OpenStreetMap
- [ ] Plazas
- [ ] Jardines infantiles y colegios con básica
- [ ] Resumen por manzana: cuántos estándares cumple
- [ ] Más comunas y regiones

## Fuentes y licencias

- **Manzanas y población:** INE, Censo de Población y Vivienda 2024, tomadas del [mapa socioeconómico abierto](https://github.com/NeyemC/mapa-socioeconomico-abierto) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es)).
- **Consultorios:** Minsal (DEIS), directorio de establecimientos de salud (CC0), publicado por [chile-hub](https://github.com/cortega26/chile-hub).
- **Estándares:** [CNDU](https://cndt.cl/wp-content/uploads/2024/03/Sistema-de-Indicadores-y-Estandares-de-Calidad-de-Vida-Urbana-1.pdf).

Código con licencia [MIT](LICENSE). Los datos de `datos/` y `sitio/` se comparten con CC BY-SA 4.0. Ninguna de estas instituciones respalda el proyecto.
