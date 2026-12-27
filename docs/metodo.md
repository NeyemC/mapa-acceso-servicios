# Método

## Desde dónde se mide

Desde el **centroide** de cada manzana, llevado a la calle más próxima. El indicador oficial del SIEDU también parte del centro geométrico de la manzana. El tramo entre el centroide y la calle no se suma: en la mitad de las manzanas pobladas mide 22 m o menos. En nueve manzanas de una caleta, con 942 personas, la calle descargada más próxima está a más de 250 m; quedan lejos de todos modos.

El punto de partida importa. En una prueba previa, que caminaba por los espacios entre manzanas, el porcentaje a más de 1.500 m de un consultorio iba de 17 % con el punto más cercano del contorno a 30 % con el más lejano. Con el centroide era 26 %.

## Por dónde se camina

Por las calles, pasajes, senderos y escaleras de OpenStreetMap:

- Se excluyen autopistas, ciclovías, calles en construcción y las que prohíben el paso a pie. Es un criterio parecido al de la red peatonal de OSMnx.
- Las calles privadas se incluyen, porque quienes viven en un condominio salen por ellas.
- Se usa la parte conectada más grande de la red. Se descarta el 2,3 % de los kilómetros.

El resultado de consultorios cambia poco con otros supuestos:

| Supuesto | A más de 1.500 m |
|---|---:|
| **El que se usa** | **24,5 %** |
| Sin calles privadas | 23,4 % |
| Sin carreteras principales (`trunk`) | 24,6 % |
| Caminando por los espacios entre manzanas | 26,4 % |

También depende del corte: con 1.450 m sería 26,2 % y con 1.550 m, 22,6 %.

## Servicios

- **Consultorios:** CESFAM y CECOSF vigentes, según el directorio del Minsal. La distancia llega hasta la calle frente al punto del directorio.
- **Plazas:** áreas `park` y `playground` de OpenStreetMap, de 450 m² o más (el mínimo que usa el INE para una plaza) y sin acceso privado. Incluye parques grandes. La distancia llega al punto más próximo del contorno que tenga una calle a 30 m o menos. Son 98.

El INE tiene un catastro de áreas verdes de 2024. Todavía no se ha comparado con estas plazas.

## Revisión de calles faltantes

`scripts/revisar_calles.py` compara la ruta por OpenStreetMap con otra que camina por los espacios entre manzanas. Hay 29 manzanas, con 8.226 personas, donde difieren en más de 500 m. Casi siempre es más corta la de OpenStreetMap, así que no hay señales de que falten muchas calles.

## Estándares de referencia

| Servicio | Distancia máxima |
|---|---:|
| Plaza pública | 400 m |
| Educación inicial | 400 m |
| Educación básica | 1.000 m |
| Salud primaria | 1.500 m |

Propuestos por el CNDU. Hoy se usan los de salud primaria y plazas.

## Actualizar OpenStreetMap

El extracto está guardado en `datos/osm/` porque OpenStreetMap cambia todos los días y así el resultado se puede repetir. Para bajar uno nuevo:

```bash
curl --fail -A "mapa-acceso-servicios/0.1 (https://github.com/NeyemC)" \
  -o osm.json \
  --data-urlencode 'data=[out:json][timeout:180];(way[highway](-20.36,-70.19,-20.17,-70.04);nwr[leisure~"park|playground|garden"](-20.36,-70.19,-20.17,-70.04););out geom;' \
  https://overpass-api.de/api/interpreter
```

Luego se comprime con `gzip` y se cambia la ruta `OSM` en `scripts/calcular_acceso.py`.
