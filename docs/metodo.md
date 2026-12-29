# Método

## Qué lugares se incluyen

Todas las manzanas del Censo 2024 en Iquique y Alto Hospicio. Las cifras principales son de las dos ciudades, con 326.596 personas. Aparte van tres **localidades costeras** de la comuna de Iquique, que son las manzanas a las que el INE pone nombre de localidad:

| Localidad | Personas | Consultorio o posta | Colegio con básica | Jardín |
|---|---:|---|---|---|
| Altos de Playa Blanca | 715 | Lejos | Lejos | Lejos |
| Alto Los Verdes | 487 | Lejos | Lejos | Lejos |
| Chanavayita | 833 | Cerca | Cerca | Cerca para el 67 % |

En ellas no se evalúan las plazas, porque el catastro del INE no tiene ninguna al sur de la ciudad y lo más probable es que no las cubra. Por eso se cuentan tres servicios y no cuatro.

**No se incluyen las entidades rurales**, como San Marcos o Caramucho. Son polígonos que pueden ser muy grandes, con las casas concentradas en una parte: su centro puede caer en el desierto y la distancia no diría nada. En las dos comunas son 51, con unas 4.290 personas; 2.317 están en una sola entidad de Alto Hospicio, casi todas en un recinto colectivo.

## Desde dónde se mide

Desde el **centroide** de cada manzana, llevado a la calle más próxima. El indicador oficial del SIEDU también parte del centro geométrico de la manzana. El tramo entre el centroide y la calle no se suma: en la mitad de las manzanas pobladas mide 22 m o menos. Donde la calle conectada más próxima está a más de 250 m, se usa la línea recta aumentada en 26 %, que es el desvío típico del resto. Pasa en Altos de Playa Blanca, en Alto Los Verdes y en tres manzanas de la ciudad con 227 personas. En esas dos localidades, OpenStreetMap clasifica la Ruta 1 como autopista y sus calles quedan sin conexión a pie con el resto.

El punto de partida importa. En una prueba previa, que caminaba por los espacios entre manzanas, el porcentaje a más de 1.500 m de un consultorio iba de 17 % con el punto más cercano del contorno a 30 % con el más lejano. Con el centroide era 26 %.

## Por dónde se camina

Por las calles, pasajes, senderos y escaleras de OpenStreetMap:

- Se excluyen autopistas, ciclovías, calles en construcción y las que prohíben el paso a pie. Es un criterio parecido al de la red peatonal de OSMnx.
- Las calles privadas se incluyen, porque quienes viven en un condominio salen por ellas.
- Se usa la parte conectada más grande de la red. Se descarta el 6,6 % de los kilómetros, casi todo en la costa.

El resultado de consultorios cambia poco con otros supuestos:

| Supuesto | A más de 1.500 m |
|---|---:|
| **El que se usa** | **24,3 %** |
| Sin calles privadas | 23,3 % |
| Sin carreteras principales (`trunk`) | 24,4 % |
| Caminando por los espacios entre manzanas | 26,2 % |

También depende del corte: con 1.450 m sería 26,1 % y con 1.550 m, 22,5 %.

## Servicios

- **Consultorios:** CESFAM, CECOSF y postas rurales vigentes, según el directorio del Minsal. Son 12. La distancia llega hasta la calle frente al punto del directorio.
- **Plazas:** plazas y parques de uso público del Catastro de Áreas Verdes 2024 del INE, desde 450 m². Son 247. La distancia llega al punto más próximo del contorno que tenga una calle a 30 m o menos.
- **Colegios:** establecimientos que funcionan y tienen alumnos en básica regular, según el directorio 2026 del Mineduc. Son 87, incluidos los particulares. No se cuenta el aula del hospital, que atiende a pacientes.
- **Educación inicial:** los 73 colegios del mismo directorio con alumnos de parvularia, más 52 jardines de Junji e Integra.

Un servicio a más de 250 m de la red, como una escuela de caleta, no se lleva a la calle más próxima, porque aparecería en la ciudad.

### Consultorios

El dato es del Ministerio de Salud y llega al mapa por este camino:

1. El Departamento de Estadísticas e Información de Salud (DEIS) del Minsal mantiene el listado de establecimientos.
2. Se publica como dato abierto (CC0) en [datos.gob.cl](https://datos.gob.cl).
3. [chile-hub](https://github.com/cortega26/chile-hub), un proyecto independiente, lo descarga y lo ordena.
4. `scripts/descargar_datos.py` baja una versión fija de chile-hub. El archivo no trae fecha propia; su último cambio en ese repositorio es del 31 de octubre de 2026.

De los 5.837 establecimientos del país se usan los CESFAM, CECOSF y postas rurales vigentes de las dos comunas:

| Comuna | CESFAM | CECOSF | Posta rural |
|---|---|---|---|
| Iquique | Cirujano Aguirre, Cirujano Guzmán, Cirujano Videla, Sur de Iquique | Cerro Esmeralda | Chanavayita, San Marcos |
| Alto Hospicio | Dr. Héctor Reyno Gutiérrez, Dr. Yandry Añazco Montero, Pedro Pulgar Melgarejo | El Boro, La Tortuga | |

Las postas solo influyen en las localidades de la costa: en las ciudades no cambian ninguna distancia. No se cuentan hospitales, urgencias (SAPU, SAR y SUR), centros de salud mental ni centros privados, porque se busca medir la atención primaria habitual.

Límites:

- Un CECOSF o una posta es más chico que un CESFAM y tiene menos prestaciones, pero aquí valen lo mismo.
- El consultorio más cercano puede no ser aquel donde la persona está inscrita.
- Las 12 ubicaciones no se han contrastado con otra fuente. Son iguales en las tres versiones de chile-hub revisadas (junio y octubre de 2026), pero todas vienen del mismo listado.

El Minsal también publica una [capa georreferenciada propia](https://www.minsal.cl/ide-minsal-geoportal-catalogo-de-geodatos/); la más reciente es del 12 de junio de 2026.

### Jardines de Junji e Integra

No hay una capa reciente con todos los jardines georreferenciados, así que se combinan tres fuentes por el código de cada jardín:

- **Cuáles funcionan:** los que tienen matrícula en el resumen de parvularia 2025 del Mineduc.
- **Dónde están los 40 de Junji:** la capa de Junji de abril de 2024. Ninguno cambió de lugar respecto de 2021.
- **Dónde están los de Integra:** la capa del Mineduc de 2021. En diciembre de 2026, 11 de los 12 tenían las mismas coordenadas en [buscatujardin.cl](https://buscatujardin.cl/fuentes/), un directorio independiente que toma los datos del buscador de Integra. El buscador oficial no estaba disponible.

Decisiones caso a caso:

| Jardín | Qué se hizo | Por qué |
|---|---|---|
| Lobito Marino (Junji, Iquique) | Se sacó | No tiene matrícula en 2025 ni está en la capa de Junji de 2024 |
| Los Naranjos (Junji, Alto Hospicio) | Se sacó | Lo mismo |
| Altos de Playa Blanca (Integra) | Se dejó | No tiene matrícula en 2025, pero aparece en los datos de Integra de diciembre de 2026 |
| Sonrisas de Bebé (Integra) | Se sacó | Funciona dentro de la cárcel de mujeres y no recibe público general |
| J.S.R. Caleta San Marcos (Integra) | Se movió | La capa de 2021 lo ubica en el centro de Iquique. Se usa el punto de la escuela de la misma caleta, unos 100 km al sur |

No tener matrícula en 2025 no prueba que un jardín haya cerrado para siempre. Con estos cambios, quienes viven a más de 400 m de un jardín pasaron de 43,4 % a 45,3 %, todavía con Altos de Playa Blanca dentro de Iquique.

### Por qué las plazas del INE y no las de OpenStreetMap

OpenStreetMap tiene 98 áreas comparables y 179 de las 263 del INE no están ahí. Usarlo duplicaba el problema:

| Plazas que se usan | A más de 400 m |
|---|---:|
| OpenStreetMap | 49,4 % |
| **INE, uso público** | **23,9 %** |
| INE, incluidas 16 de uso privado | 21,5 % |
| INE público y OpenStreetMap juntos | 23,0 % |

El INE hizo el catastro con imágenes satelitales, sin verificación sistemática en terreno, y no evalúa la calidad.

## Resumen por manzana

Cuenta cuántos de los cuatro estándares se cumplen, todos con el mismo peso. Es un corte duro: 390 m cumple y 410 m no.

## Revisión de calles faltantes

`scripts/revisar_calles.py` compara la ruta por OpenStreetMap con otra que camina por los espacios entre manzanas. Hay 19 manzanas de las ciudades, con 6.713 personas, donde difieren en más de 500 m. Casi siempre es más corta la de OpenStreetMap, así que no hay señales de que falten muchas calles.

## Estándares de referencia

| Servicio | Distancia máxima |
|---|---:|
| Plaza pública | 400 m |
| Educación inicial | 400 m |
| Educación básica | 1.000 m |
| Salud primaria | 1.500 m |

Propuestos por el CNDU.

## Actualizar OpenStreetMap

El extracto está guardado en `datos/osm/` porque OpenStreetMap cambia todos los días y así el resultado se puede repetir. Para bajar uno nuevo:

```bash
curl --fail -A "mapa-acceso-servicios/0.1 (https://github.com/NeyemC)" \
  -o osm.json \
  --data-urlencode 'data=[out:json][timeout:180];(way[highway](-21.20,-70.25,-20.17,-70.04);nwr[leisure~"park|playground|garden"](-21.20,-70.25,-20.17,-70.04););out geom;' \
  https://overpass-api.de/api/interpreter
```

Luego se comprime con `gzip` y se cambia la ruta `OSM` en `scripts/calcular_acceso.py`.

## Rehacer las otras entradas

`datos/entrada/` guarda solo las filas y columnas que se usan. Para rehacerla, baja y descomprime en una carpeta:

- [Catastro de Áreas Verdes 2024](https://www.ine.gob.cl/herramientas/portal-de-mapas/geodatos-abiertos), del INE: Cartografía > Dinámica territorial > Catastros de áreas verdes
- [Directorio de establecimientos 2026](https://datosabiertos.mineduc.cl/directorio-de-establecimientos-educacionales/), del Mineduc
- [Resumen de matrícula en parvularia 2025](https://datosabiertos.mineduc.cl/resumen-de-matricula-en-educacion-parvularia-por-establecimiento/), del Mineduc
- [Jardines infantiles Junji 2024](https://geoportal.cl/geoportal/catalog/34965/Jardines%20Infantiles%20JUNJI), de Junji
- [Establecimientos de educación parvularia](https://geoportal.cl/geoportal/catalog/35553/Establecimientos%20Educaci%C3%B3n%20Parvularia), del Mineduc

Luego corre `python3 scripts/extraer_fuentes.py CARPETA`.
