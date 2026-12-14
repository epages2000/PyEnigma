extends Area2D

signal historia_terminada

@export var imagenes: Array[Texture2D] = []
@export_range(0.1, 30.0, 0.1) var segundos_por_imagen: float = 4.0

@export_group("Animación y pantalla negra")
@export_range(0.0, 2.0, 0.05) var duracion_fundido: float = 0.3
@export_range(0.0, 30.0, 0.1) var segundos_pantalla_negra: float = 1.5

@export_group("Destino dentro de este mapa")
@export var destino_minijuego: Marker2D
@export var esquina_superior: Marker2D
@export var esquina_inferior: Marker2D

@export_group("Otra escena (opcional)")
# Vacío: usa los marcadores del minijuego.
# Asignado: transporta a esa escena.
@export var escena_siguiente: PackedScene

@onready var historia: CanvasLayer = $Historia
@onready var imagen: TextureRect = $Historia/Imagen

var fondo: ColorRect
var activada: bool = false

var _arbol: SceneTree
var _pausa_anterior: bool = false
var _guarda_pausa: bool = false
var _trasladando_capa: bool = false


func _ready() -> void:
	_arbol = get_tree()
	process_mode = Node.PROCESS_MODE_ALWAYS

	# Preparar la capa de la historia.
	historia.layer = 100
	historia.follow_viewport_enabled = false
	historia.offset = Vector2.ZERO
	historia.rotation = 0.0
	historia.scale = Vector2.ONE

	# Preparar las imágenes.
	imagen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	imagen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	imagen.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	imagen.scale = Vector2.ONE
	imagen.modulate = Color.WHITE
	imagen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	imagen.z_index = 1
	imagen.show()

	# Buscar el fondo negro o crearlo.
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

	if not body_entered.is_connected(_al_entrar):
		body_entered.connect(_al_entrar)


func _al_entrar(cuerpo: Node2D) -> void:
	if activada or not cuerpo.is_in_group("jugador"):
		return

	if imagenes.size() != 4 or imagenes.has(null):
		push_error("Asigna las cuatro imágenes en ZonaHistoria.")
		return

	# Los marcadores solo se necesitan para moverse en el mismo mapa.
	if escena_siguiente == null:
		if destino_minijuego == null:
			push_error("En ZonaHistoria falta Destino Minijuego.")
			return

		if esquina_superior == null:
			push_error("En ZonaHistoria falta Esquina Superior.")
			return

		if esquina_inferior == null:
			push_error("En ZonaHistoria falta Esquina Inferior.")
			return

	activada = true
	set_deferred("monitoring", false)

	_pausa_anterior = _arbol.paused
	_guarda_pausa = true
	_arbol.paused = true

	if cuerpo is CharacterBody2D:
		(cuerpo as CharacterBody2D).velocity = Vector2.ZERO

	# Mostrar la primera imagen con un fundido.
	imagen.texture = imagenes[0]
	imagen.modulate.a = 0.0
	fondo.modulate.a = 0.0
	historia.show()

	await _mostrar_primera_imagen()
	await _esperar(segundos_por_imagen)

	# Mostrar las siguientes imágenes con fundidos.
	for indice in range(1, imagenes.size()):
		await _fundir(imagen, 0.0)

		imagen.texture = imagenes[indice]

		await _fundir(imagen, 1.0)
		await _esperar(segundos_por_imagen)

	# Ocultar la última imagen y conservar el fondo negro.
	await _fundir(imagen, 0.0)

	if segundos_pantalla_negra > 0.0:
		await _esperar(segundos_pantalla_negra)

	# Realizar el transporte mientras la pantalla sigue negra.
	var cambia_escena: bool = escena_siguiente != null
	var traslado_correcto: bool = false

	if cambia_escena:
		traslado_correcto = await _transportar_otra_escena()
	else:
		traslado_correcto = _transportar_al_minijuego(cuerpo)
		await _arbol.process_frame

	# Revelar el destino con un fundido.
	await _fundir(fondo, 0.0)

	historia.hide()
	_restaurar_pausa()

	if traslado_correcto:
		historia_terminada.emit()

	if cambia_escena:
		queue_free()


func _mostrar_primera_imagen() -> void:
	if duracion_fundido <= 0.0:
		fondo.modulate.a = 1.0
		imagen.modulate.a = 1.0
		return

	var transicion := create_tween()
	transicion.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	transicion.set_ignore_time_scale(true)
	transicion.set_parallel(true)

	transicion.tween_property(
		fondo,
		"modulate:a",
		1.0,
		duracion_fundido
	)

	transicion.tween_property(
		imagen,
		"modulate:a",
		1.0,
		duracion_fundido
	)

	await transicion.finished


func _transportar_al_minijuego(cuerpo: Node2D) -> bool:
	if not is_instance_valid(cuerpo):
		push_error("ZonaHistoria: el jugador ya no está en la escena.")
		return false

	cuerpo.global_position = destino_minijuego.global_position
	cuerpo.reset_physics_interpolation()

	if cuerpo is CharacterBody2D:
		(cuerpo as CharacterBody2D).velocity = Vector2.ZERO

	# Ajustar la cámara al terreno del minijuego.
	var camara := get_viewport().get_camera_2d()

	if camara != null:
		var arriba := esquina_superior.global_position
		var abajo := esquina_inferior.global_position

		camara.limit_left = int(minf(arriba.x, abajo.x))
		camara.limit_top = int(minf(arriba.y, abajo.y))
		camara.limit_right = int(maxf(arriba.x, abajo.x))
		camara.limit_bottom = int(maxf(arriba.y, abajo.y))

		camara.reset_smoothing()
		camara.reset_physics_interpolation()
		camara.force_update_scroll()

	return true


func _transportar_otra_escena() -> bool:
	# Mantener la pantalla negra al eliminar la escena anterior.
	_trasladando_capa = true

	if _arbol.current_scene == self:
		_arbol.current_scene = null

	if get_parent() != _arbol.root:
		reparent(_arbol.root)

	_trasladando_capa = false

	var error := _arbol.change_scene_to_packed(escena_siguiente)

	if error != OK:
		push_error(
			"ZonaHistoria: no se pudo abrir Escena Siguiente. Código: "
			+ str(error)
		)
		return false

	# Esperar hasta que la nueva escena esté preparada.
	await _arbol.scene_changed
	await _arbol.process_frame

	return true


func _esperar(segundos: float) -> void:
	await _arbol.create_timer(
		maxf(segundos, 0.0),
		true,
		false,
		true
	).timeout


func _fundir(elemento: CanvasItem, alfa: float) -> void:
	if duracion_fundido <= 0.0:
		elemento.modulate.a = alfa
		return

	var transicion := create_tween()
	transicion.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	transicion.set_ignore_time_scale(true)

	transicion.tween_property(
		elemento,
		"modulate:a",
		alfa,
		duracion_fundido
	)

	await transicion.finished


func _input(_evento: InputEvent) -> void:
	if _guarda_pausa:
		get_viewport().set_input_as_handled()


func _restaurar_pausa() -> void:
	if _guarda_pausa and is_instance_valid(_arbol):
		_arbol.paused = _pausa_anterior

	_guarda_pausa = false


func _exit_tree() -> void:
	if not _trasladando_capa:
		_restaurar_pausa()
