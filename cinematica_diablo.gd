class_name CinematicaDiablo
extends Node2D

signal terminada
signal caminata_terminada

@export var diablo: CharacterBody2D
@export var destino_diablo: Marker2D
@export var velocidad: float = 45.0

var _sprite: AnimatedSprite2D
var _camara: Camera2D
var _preparada: bool = false
var _iniciada: bool = false
var _caminando: bool = false
var _direccion: String = "down"
var _ultima_animacion: String = ""
var _capa: int = 0
var _mascara: int = 0
var _atascado: float = 0.0


func _ready() -> void:
	if diablo == null or destino_diablo == null:
		push_error("CinematicaDiablo: arrastra Diablo y DestinoDiablo al Inspector.")
		return

	var sprites := diablo.find_children("*", "AnimatedSprite2D", true, false)

	if sprites.is_empty():
		push_error("La escena del Diablo necesita un AnimatedSprite2D.")
		return

	_sprite = sprites[0] as AnimatedSprite2D

	if _sprite.sprite_frames == null:
		push_error("El AnimatedSprite2D del Diablo no tiene SpriteFrames.")
		return

	# Detener su control propio y conservar sus animaciones.
	# diablo.set_process(false)
	# diablo.set_physics_process(false)
	# diablo.set_process_input(false)
	# diablo.set_process_unhandled_input(false)
	# diablo.set_process_unhandled_key_input(false)
	# diablo.velocity = Vector2.ZERO

	for nodo in diablo.find_children("*", "Camera2D", true, false):
		(nodo as Camera2D).enabled = false

	_capa = diablo.collision_layer
	_mascara = diablo.collision_mask

	# diablo.collision_layer = 0
	# diablo.collision_mask = 0
	# diablo.hide()

	for nodo in diablo.find_children("*", "Area2D", true, false):
		(nodo as Area2D).set_deferred("monitoring", false)

	_sprite.show()
	_sprite.speed_scale = 1.0
	_preparada = true


func iniciar(jugador: CharacterBody2D = null) -> void:
	if not _preparada:
		push_error("No se pudo preparar al Diablo. Revisa los errores y el Inspector.")
		return

	if _iniciada:
		return

	_iniciada = true

	var modo_anterior: int = Node.PROCESS_MODE_INHERIT
	var colision_anterior: int = CollisionObject2D.DISABLE_MODE_REMOVE

	if jugador != null:
		modo_anterior = jugador.process_mode
		colision_anterior = jugador.disable_mode

		jugador.velocity = Vector2.ZERO
		jugador.disable_mode = CollisionObject2D.DISABLE_MODE_KEEP_ACTIVE
		jugador.process_mode = Node.PROCESS_MODE_DISABLED

	var original: Camera2D = get_viewport().get_camera_2d()
	var centro: Vector2 = Vector2.ZERO

	if original != null:
		centro = original.get_screen_center_position()

		_camara = Camera2D.new()
		_camara.zoom = original.zoom
		add_child(_camara)

		_camara.global_position = centro
		_camara.make_current()

		await _enfocar(diablo.global_position)

	_fuego()

	await get_tree().create_timer(0.2).timeout

	diablo.show()
	diablo.collision_layer = _capa
	diablo.collision_mask = _mascara
	_animar("idle_")

	await get_tree().create_timer(0.8).timeout

	_caminando = true

	await caminata_terminada
	await get_tree().create_timer(0.3).timeout

	if is_instance_valid(original):
		await _enfocar(centro)
		original.make_current()
		original.reset_smoothing()

	if is_instance_valid(_camara):
		_camara.queue_free()
		_camara = null

	if is_instance_valid(jugador):
		jugador.process_mode = modo_anterior
		jugador.disable_mode = colision_anterior

	for nodo in diablo.find_children("*", "Area2D", true, false):
		(nodo as Area2D).set_deferred("monitoring", true)

	terminada.emit()


func _physics_process(delta: float) -> void:
	if not _caminando:
		return

	var diferencia: Vector2 = destino_diablo.global_position - diablo.global_position

	if diferencia.length() <= 0.5:
		_detener()
		return

	var direccion: Vector2 = diferencia.normalized()

	if absf(direccion.x) < absf(direccion.y) * 0.4:
		_direccion = "up" if direccion.y < 0.0 else "down"
	else:
		_direccion = "left_" if direccion.x < 0.0 else "right_"
		_direccion += "up" if direccion.y < -0.1 else "down"

	_animar("walk_")

	var anterior: Vector2 = diablo.global_position

	diablo.velocity = direccion * minf(
		maxf(velocidad, 1.0),
		diferencia.length() / delta
	)

	diablo.move_and_slide()

	if is_instance_valid(_camara):
		_camara.global_position = diablo.global_position

	if diablo.global_position.distance_to(anterior) < 0.001:
		_atascado += delta
	else:
		_atascado = 0.0

	if _atascado >= 1.2:
		push_warning("El camino del Diablo esta bloqueado. Coloca el destino en un camino despejado.")
		_detener()


func _detener() -> void:
	_caminando = false
	diablo.velocity = Vector2.ZERO
	_animar("idle_")
	caminata_terminada.emit()


func _animar(prefijo: String) -> void:
	var nombre: String = prefijo + _direccion

	if nombre == _ultima_animacion:
		return

	_ultima_animacion = nombre

	if not _sprite.sprite_frames.has_animation(nombre):
		if nombre == "walk_right_down":
			nombre = "wal_right_down"
		elif nombre == "walk_left_up":
			nombre = "walk_left_up_1"
		elif prefijo == "idle_":
			nombre = "idle_down"

	if _sprite.sprite_frames.has_animation(nombre):
		_sprite.play(nombre)
	else:
		push_warning("Falta la animacion del Diablo: " + nombre)


func _enfocar(punto: Vector2) -> void:
	if not is_instance_valid(_camara):
		return

	var movimiento := create_tween()
	movimiento.set_trans(Tween.TRANS_SINE)
	movimiento.set_ease(Tween.EASE_IN_OUT)
	movimiento.tween_property(
		_camara,
		"global_position",
		punto,
		0.8
	)

	await movimiento.finished


func _fuego() -> void:
	var fuego := CPUParticles2D.new()

	fuego.emitting = false
	fuego.one_shot = true
	fuego.amount = 64
	fuego.lifetime = 1.0
	fuego.explosiveness = 1.0

	fuego.direction = Vector2.UP
	fuego.gravity = Vector2(0, -60)
	fuego.initial_velocity_min = 30.0
	fuego.initial_velocity_max = 70.0
	fuego.scale_amount_min = 3.0
	fuego.scale_amount_max = 6.0

	fuego.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	fuego.emission_rect_extents = Vector2(12, 3)
	fuego.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	var colores := Gradient.new()
	colores.set_color(0, Color(1.0, 0.9, 0.2, 1.0))
	colores.add_point(0.4, Color(1.0, 0.35, 0.0, 1.0))
	colores.set_color(2, Color(1.0, 0.05, 0.0, 0.0))

	fuego.color_ramp = colores
	fuego.z_index = diablo.z_index + 1

	add_child(fuego)
	fuego.global_position = diablo.global_position
	fuego.finished.connect(fuego.queue_free)
	fuego.emitting = true
