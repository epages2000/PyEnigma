extends Area2D

signal historia_terminada

@export var imagenes: Array[Texture2D] = []
@export var segundos_por_imagen: float = 4.0

@export_range(1, 4) var parpadeos: int = 2
@export_range(0.1, 1.0, 0.05) var duracion_parpadeo: float = 0.2

@export var destino_minijuego: Marker2D
@export var esquina_superior: Marker2D
@export var esquina_inferior: Marker2D

@onready var historia: CanvasLayer = $Historia
@onready var imagen: TextureRect = $Historia/Imagen

var fondo: ColorRect
var activada: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

	# Colocar la historia sobre la pantalla.
	historia.layer = 10
	historia.follow_viewport_enabled = false
	historia.offset = Vector2.ZERO
	historia.rotation = 0.0
	historia.scale = Vector2.ONE

	# Preparar las imágenes.
	imagen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	imagen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	imagen.scale = Vector2.ONE
	imagen.modulate = Color.WHITE
	imagen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	imagen.z_index = 1
	imagen.show()

	# Buscar el fondo negro o crearlo si falta.
	fondo = historia.get_node_or_null("Fondo") as ColorRect

	if fondo == null:
		fondo = ColorRect.new()
		fondo.name = "Fondo"
		historia.add_child(fondo)

	fondo.color = Color.BLACK
	fondo.modulate = Color.WHITE
	fondo.scale = Vector2.ONE
	fondo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	fondo.z_index = 0
	fondo.show()

	historia.hide()
	body_entered.connect(_al_entrar)


func _al_entrar(cuerpo: Node2D) -> void:
	if activada or not cuerpo.is_in_group("jugador"):
		return

	if imagenes.size() != 4 or imagenes.has(null):
		push_error("Asigna las cuatro imágenes en ZonaHistoria.")
		return

	if destino_minijuego == null:
		push_error("En ZonaHistoria falta asignar Destino Minijuego.")
		return

	if esquina_superior == null:
		push_error("En ZonaHistoria falta asignar Esquina Superior.")
		return

	if esquina_inferior == null:
		push_error("En ZonaHistoria falta asignar Esquina Inferior.")
		return

	activada = true
	set_deferred("monitoring", false)

	var arbol := get_tree()
	var pausa_anterior := arbol.paused

	# Detener el juego antes del parpadeo.
	arbol.paused = true

	# Parpadear antes de mostrar la primera imagen.
	await _parpadear()

	imagen.texture = imagenes[0]
	imagen.show()

	# Mostrar las cuatro imágenes.
	for textura in imagenes:
		imagen.texture = textura
		await arbol.create_timer(segundos_por_imagen, true).timeout

	# Trasladar a Cantuña al minijuego.
	cuerpo.global_position = destino_minijuego.global_position
	cuerpo.reset_physics_interpolation()

	if cuerpo is CharacterBody2D:
		cuerpo.velocity = Vector2.ZERO

	# Ajustar la cámara al nuevo terreno.
	var camara := get_viewport().get_camera_2d()

	if camara != null:
		var arriba := esquina_superior.global_position
		var abajo := esquina_inferior.global_position

		camara.limit_left = int(arriba.x)
		camara.limit_top = int(arriba.y)
		camara.limit_right = int(abajo.x)
		camara.limit_bottom = int(abajo.y)

		camara.reset_smoothing()
		camara.force_update_scroll()

	historia.hide()
	arbol.paused = pausa_anterior
	historia_terminada.emit()


func _parpadear() -> void:
	# Mostrar solamente el fondo durante el parpadeo.
	imagen.hide()
	fondo.color = Color(0.0, 0.0, 0.0, 0.0)
	historia.show()

	for _i in range(parpadeos):
		var tween := create_tween()
		tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)

		# Cerrar los ojos: oscurecer.
		tween.tween_property(
			fondo, "color:a", 1.0, duracion_parpadeo
		)
		tween.tween_interval(0.08)

		# Abrir los ojos: volver a mostrar el mapa.
		tween.tween_property(
			fondo, "color:a", 0.0, duracion_parpadeo
		)
		tween.tween_interval(0.12)

		await tween.finished

	# Fondo negro detrás de las imágenes de la historia.
	fondo.color = Color.BLACK
