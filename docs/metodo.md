# Método

## Desde dónde se mide

Desde el **centroide** de cada manzana, llevado a la calle más próxima, igual que el indicador oficial del SIEDU parte del centro geométrico de la manzana. El tramo entre el centroide y la calle no se suma.

El punto de partida importa. Con las mismas rutas, estas son las personas a más de 1.500 m:

| Punto de partida | Porcentaje |
|---|---:|
| Punto más cercano del contorno | 17 % |
| Mediana del contorno | 25 % |
| **Centroide llevado a la calle (el que se usa)** | **26 %** |
| Centroide, sumando el tramo hasta la calle | 28 % |
| Punto más lejano del contorno | 30 % |

## Por dónde se camina

Por ahora, por los espacios entre manzanas:

1. Se dibujan las manzanas en una cuadrícula de 4 m. Todo lo que no es manzana se considera calle, siempre que esté a 120 m o menos de alguna.
2. Se calcula el camino más corto por esa cuadrícula hasta cada consultorio.
3. Cada manzana se queda con el más cercano, aunque esté en la otra comuna.

En 23 manzanas no hay camino posible y se usa la línea recta aumentada en 26 %, que es el desvío típico del resto.

Es una aproximación con sesgos en ambos sentidos: trata como caminables autopistas y sitios eriazos, pero no ve los pasajes que cruzan una manzana, y la cuadrícula alarga un poco las diagonales. Se reemplazará por la red de OpenStreetMap.

Al medir desde la mediana del contorno, usar celdas de 3 m o cambiar los 120 m por 60 o 250 dejó el total entre 24 % y 25 %.

## Estándares de referencia

| Servicio | Distancia máxima |
|---|---:|
| Plaza pública | 400 m |
| Educación inicial | 400 m |
| Educación básica | 1.000 m |
| Salud primaria | 1.500 m |

Propuestos por el CNDU. Este mapa usa hoy solo el de salud primaria.
