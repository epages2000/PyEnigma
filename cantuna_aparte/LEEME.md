# Crear tu atrio en Godot

Este paquete usa las piezas de Cantuña ya preparadas en casillas de 32 × 32,
con transparencia real. El ejemplo se inspira en la distribución de tu imagen:
césped alrededor, obra al centro, muros incompletos, escalera, piedras y mesa.
Es un mapa editable; la recogida de piedras durante el juego requiere lógica aparte.

## 1. Colocar cuadritos en la escena que ya tienes

En tu captura está activa la flecha de selección del panel inferior de TileMap.

1. Selecciona el nodo TileMapLayer en el árbol de la izquierda.
2. Abre TileMap abajo y elige la pestaña Tiles.
3. Haz clic en una pieza de la hoja que aparece abajo.
4. Pulsa el lápiz del panel inferior, a la derecha de la flecha azul.
5. Lleva el cursor al mapa grande y haz clic izquierdo: colocas la pieza.
6. Mantén clic izquierdo para pintar varias casillas. Clic derecho borra.

La pieza se escoge abajo y se pinta arriba. La flecha sirve para seleccionar
casillas que ya están puestas. Para copiar una parte del mapa, selecciónala
con la flecha, usa Ctrl+C, luego Ctrl+V y haz clic para colocar la copia.

Si la hoja se ve muy grande, reduce su zoom con el botón menos de ese panel.
Si una pieza no se puede seleccionar, verifica que exista como tile en TileSet:
el atlas debe tener casillas creadas, además de tener una imagen asignada.

## 2. Añadir este paquete a tu proyecto

1. Descomprime el ZIP.
2. Copia la carpeta completa cantuna_aparte dentro de la carpeta de tu proyecto,
   al lado de project.godot. Conserva el nombre y la ubicación de la carpeta.
3. Vuelve a Godot y espera a que importe los archivos.
4. En Sistema de Archivos abre cantuna_aparte/atrio_ejemplo.tscn.
5. Selecciona cualquiera de sus TileMapLayer para editarlo con el lápiz.

El ejemplo mide 448 × 384 píxeles y contiene seis capas. No incluye personaje
ni cámara: puedes añadir la escena de tu Cantuña con su Camera2D.

## 3. Hacer otro mapa desde cero en una escena aparte

Puedes abrir plantilla_vacia.tscn y usar Escena > Guardar escena como para
guardarla como mi_atrio.tscn. Así partes de las seis capas ya configuradas.

Para aprender a crearlas tú:

1. Pulsa Ctrl+N y elige Escena 2D. Renombra la raíz como MiAtrio.
2. Pulsa Ctrl+S y guarda la escena como mi_atrio.tscn.
3. Selecciona MiAtrio, pulsa Ctrl+A y busca TileMapLayer. Créalo y llámalo Cesped.
4. En su Inspector, localiza Tile Set. Arrastra tileset.tres desde Sistema de
   Archivos a esa propiedad, o abre su menú, elige Cargar y busca el archivo.
5. Repite para Tierra, Pavimento, Muros, Escalera y Objetos. Usa el mismo
   tileset.tres en todas las capas. Son nodos hermanos, hijos de MiAtrio.
6. Mantén ese orden en el árbol: las capas de abajo se dibujan encima cuando
   tienen el mismo Z Index. Puedes dejar Z Index en 0 durante este ejercicio.
7. Selecciona MiAtrio y ajusta Texture > Filter a Nearest, si aparece borroso.
   La plantilla y el ejemplo ya incluyen ese ajuste.

TileSet es el catálogo de piezas. TileMap es el panel donde las escoges y
pintas el mapa. Para este paquete no necesitas recrear el atlas.

## 4. Dibujar la distribución

| Capa | Qué pintar |
| --- | --- |
| Cesped | Un rectángulo verde que cubra todo el espacio |
| Tierra | Una zona amplia en el centro y un acceso hacia abajo |
| Pavimento | Losas dentro del atrio, con zonas sin terminar |
| Muros | Un rectángulo incompleto en la mitad superior; deja una entrada abajo |
| Escalera | Peldaños frente a la entrada del atrio |
| Objetos | Andamio arriba a la izquierda, piedras abajo a la izquierda, mesa y tablas abajo a la derecha; arbustos alrededor |

Primero haz un rectángulo de césped de 14 columnas por 12 filas. Dibuja tierra
en el centro y deja césped en el borde. Selecciona siempre la capa indicada
antes de pintar. Para rellenar zonas grandes usa la herramienta Rectángulo.

Guia_de_piezas.png identifica las casillas del atlas. Las coordenadas empiezan
en (0, 0), en la esquina superior izquierda. En la fila superior están césped,
tierra y pavimento. En la parte baja están muros, escalones y objetos.

Para los bordes de tierra y pavimento, puedes seleccionar sus variantes a mano.
El recurso también incluye dos terrenos preparados en la pestaña Terrenos:
Tierra sobre césped y Pavimento sobre tierra. Úsalos en su capa correspondiente.

La hoja grande de 1254 × 1254 enviada como referencia conserva líneas y fondo
claro. No equivale a una hoja con tiles de 32 × 32. Para pintar, usa el PNG
tileset_32x32.png del paquete con su recurso tileset.tres.

## 5. Añadir a Cantuña y probar

1. Busca la escena de tu personaje, la que termina en .tscn.
2. Arrástrala al mapa y coloca al personaje sobre la tierra, fuera de los muros.
3. Si su escena ya trae Camera2D, comprueba que esté habilitada.
4. Guarda y pulsa F6 para ejecutar esta escena.

El TileSet incluye colisiones en muros y algunos objetos. El personaje debe
tener un cuerpo con forma de colisión y una Collision Mask que incluya la
capa física 1 para chocar con ellos. Pintar una piedra aquí no programa la
interacción con E.

Documentación oficial:
- https://docs.godotengine.org/es/4.x/tutorials/2d/using_tilemaps.html
- https://docs.godotengine.org/es/4.x/tutorials/2d/using_tilesets.html
