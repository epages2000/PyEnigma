extends Node2D

signal terminada

@export var escena_diablo: PackedScene
@export var aparicion_diablo: Marker2D
@export var destino_diablo: Marker2D
@export var duracion_camara: float = 1.0
@export var tiempo_enfoque: float = 1.0
@export var velocidad_diablo: float = 45.0

var _jugador: CharacterBody2D
var _diablo: Node2D
var _sprite: AnimatedSprite2D
var _camara_original: Camera2D
var _camara_cine: Camera2D

var _iniciada: bool = false
var _caminando: bool = false
var _finalizada: bool = false
var _direccion: String = "down"
var _inicio: Vector2
var _meta: Vector2
var _scripts_hijos: Array[Dictionary] = []


func iniciar(jugador: CharacterBody2D) -> void:
	if _iniciada:
		return

	if escena_diablo == null or not is_instance_valid(jugador):
		push_error("Asigna diablo.tscn en Escena Diablo de CinematicaFinal.")
		return

	_camara_original = get_viewport().get_camera_2d()

	if _camara_original == null:
		push_error("Activa la Camera2D de Cantuna.")
		return

	var instancia: Node = escena_diablo.instantiate()

	if not instancia is Node2D:
		instancia.free()
		push_error("Escena Diablo debe ser una escena 2D.")
		return

	_iniciada = true
	_jugador = jugador
	_apagar_controles(_jugador)

	var centro_inicial: Vector2 = _camara_original.get_screen_center_position()

	_meta = (
		destino_diablo.global_position
		if is_instance_valid(destino_diablo)
		else _jugador.global_position + Vector2(0, -64)
	)

	_inicio = (
		aparicion_diablo.global_position
		if is_instance_valid(aparicion_diablo)
		else _meta + Vector2(0, -96)
	)

	# Evita que aparezca directamente encima de su destino.
	if _inicio.distance_to(_meta) <= 2.0:
		_inicio = _meta + Vector2(0, -96)

	_diablo = instancia as Node2D
	add_child(_diablo)

	_apagar_controles(_diablo)
	_diablo.remove_from_group("jugador")

	_diablo.process_mode = Node.PROCESS_MODE_INHERIT
	_diablo.global_position = _inicio
	_diablo.reset_physics_interpolation()
	_diablo.z_as_relative = false
	_diablo.z_index = 100

	for nodo: Node in _diablo.find_children("*", "", true, false):
		if nodo is Camera2D:
			(nodo as Camera2D).enabled = false
			_apagar_controles(nodo)
			continue

		if nodo is AnimationPlayer:
			(nodo as AnimationPlayer).stop(true)
		elif nodo is AnimationTree:
			(nodo as AnimationTree).active = false

		if nodo.get_script() != null:
			_scripts_hijos.append({
				"nodo": nodo,
				"estados": [
					nodo.is_physics_processing(),
					nodo.is_processing(),
					nodo.is_processing_input(),
					nodo.is_processing_unhandled_input(),
					nodo.is_processing_unhandled_key_input()
				]
			})

			_apagar_controles(nodo)

	_sprite = _buscar_sprite(_diablo)

	var actual: Node = _sprite if _sprite != null else _diablo

	while actual is CanvasItem:
		var dibujo: CanvasItem = actual as CanvasItem
		dibujo.show()
		dibujo.modulate.a = 1.0
		dibujo.self_modulate.a = 1.0
		dibujo.process_mode = Node.PROCESS_MODE_INHERIT

		if actual == _diablo:
			break

		actual = actual.get_parent()

	if _sprite != null and _sprite.sprite_frames != null:
		_sprite.sprite_frames = _sprite.sprite_frames.duplicate() as SpriteFrames

		for nombre: StringName in _sprite.sprite_frames.get_animation_names():
			if str(nombre).to_lower().begins_with("walk") or str(nombre).to_lower().begins_with("idle"):
				_sprite.sprite_frames.set_animation_loop(nombre, true)

	_diablo.modulate.a = 0.0

	_actualizar_direccion(_meta - _inicio)
	_animar_diablo(false)

	_camara_cine = Camera2D.new()
	_camara_cine.zoom = _camara_original.zoom
	_camara_cine.limit_enabled = false
	_camara_cine.position_smoothing_enabled = false
	add_child(_camara_cine)

	_camara_cine.global_position = centro_inicial
	_camara_cine.make_current()
	_camara_cine.force_update_scroll()

	await _mover_camara(_inicio)

	_crear_fuego(_inicio)
	await get_tree().create_timer(0.25).timeout

	var entrada := create_tween()
	entrada.tween_property(_diablo, "modulate:a", 1.0, 0.35)
	await entrada.finished

	await get_tree().create_timer(maxf(tiempo_enfoque, 0.1)).timeout

	var ruta: PackedVector2Array = _ruta_entrada()
	var paseo := create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)

	_caminando = true

	for indice in range(1, ruta.size()):
		var diferencia: Vector2 = ruta[indice] - ruta[indice - 1]

		paseo.tween_callback(_actualizar_direccion.bind(diferencia))
		paseo.tween_callback(_animar_diablo.bind(true))

		paseo.tween_property(
			_diablo,
			"global_position",
			ruta[indice],
			diferencia.length() / maxf(velocidad_diablo, 1.0)
		)

	await paseo.finished

	_caminando = false
	_animar_diablo(false)
	_camara_cine.global_position = _diablo.global_position

	await get_tree().create_timer(0.35).timeout
	await _mover_camara(centro_inicial)

	_camara_original.make_current()
	_camara_original.reset_smoothing()
	_camara_original.force_update_scroll()
	_camara_cine.queue_free()

	for datos: Dictionary in _scripts_hijos:
		var nodo: Node = datos.nodo

		if not is_instance_valid(nodo):
			continue

		nodo.set_physics_process(datos.estados[0])
		nodo.set_process(datos.estados[1])
		nodo.set_process_input(datos.estados[2])
		nodo.set_process_unhandled_input(datos.estados[3])
		nodo.set_process_unhandled_key_input(datos.estados[4])

	_scripts_hijos.clear()

	# Cantuña queda libre. Este script no maneja diálogos.
	_jugador.set_physics_process(true)
	_jugador.set_process(true)
	_jugador.set_process_input(true)
	_jugador.set_process_unhandled_input(true)
	_jugador.set_process_unhandled_key_input(true)

	_finalizada = true
	terminada.emit()


func _ruta_entrada() -> PackedVector2Array:
	for nodo: Node in get_tree().current_scene.find_children("*", "CharacterBody2D", true, false):
		if not nodo.has_method("_preparar_mapa_compartido"):
			continue

		var compartido: Node = nodo.get("_mapa") as Node

		if not is_instance_valid(compartido) or not compartido.get("listo"):
			continue

		var mapa: RID = compartido.call("get_navigation_map")
		var ruta: PackedVector2Array = NavigationServer2D.map_get_path(
			mapa, _inicio, _meta, true
		)

		if ruta.size() >= 2 and ruta[0].distance_to(_inicio) <= 4.0 and ruta[-1].distance_to(_meta) <= 4.0:
			ruta[0] = _inicio
			ruta[-1] = _meta
			return ruta

	return PackedVector2Array([_inicio, _meta])


func _physics_process(_delta: float) -> void:
	if _caminando and is_instance_valid(_diablo) and is_instance_valid(_camara_cine):
		_camara_cine.global_position = _diablo.global_position


func _mover_camara(destino: Vector2) -> void:
	var movimiento := create_tween()
	movimiento.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)

	movimiento.tween_property(
		_camara_cine,
		"global_position",
		destino,
		maxf(duracion_camara, 0.01)
	)

	await movimiento.finished
	_camara_cine.force_update_scroll()


func _apagar_controles(nodo: Node) -> void:
	nodo.set_physics_process(false)
	nodo.set_process(false)
	nodo.set_process_input(false)
	nodo.set_process_unhandled_input(false)
	nodo.set_process_unhandled_key_input(false)

	if nodo is CharacterBody2D:
		(nodo as CharacterBody2D).velocity = Vector2.ZERO


func _buscar_sprite(nodo: Node) -> AnimatedSprite2D:
	if nodo is AnimatedSprite2D:
		return nodo as AnimatedSprite2D

	var sprites: Array[Node] = nodo.find_children(
		"*", "AnimatedSprite2D", true, false
	)

	return null if sprites.is_empty() else sprites[0] as AnimatedSprite2D


func _actualizar_direccion(diferencia: Vector2) -> void:
	if absf(diferencia.x) < 0.1:
		_direccion = "up" if diferencia.y < 0.0 else "down"
	else:
		_direccion = "left_" if diferencia.x < 0.0 else "right_"
		_direccion += "up" if diferencia.y < 0.0 else "down"


func _animar_diablo(camina: bool) -> void:
	if _sprite == null or _sprite.sprite_frames == null:
		return

	var base: String = "walk" if camina else "idle"
	var candidatos: Array[String] = [base + "_" + _direccion, base]

	if camina and _direccion == "right_down":
		candidatos.append("wal_right_down")

	if camina and _direccion == "left_up":
		candidatos.append("walk_left_up_1")

	for candidato: String in candidatos:
		for nombre: StringName in _sprite.sprite_frames.get_animation_names():
			var clave: String = str(nombre).to_lower().replace("_", "").replace(" ", "")

			if clave == candidato.replace("_", "") and _sprite.sprite_frames.get_frame_count(nombre) > 0:
				_sprite.play(nombre)
				return

	for nombre: StringName in _sprite.sprite_frames.get_animation_names():
		if str(nombre).to_lower().begins_with(base) and _sprite.sprite_frames.get_frame_count(nombre) > 0:
			_sprite.play(nombre)
			return

	for nombre: StringName in _sprite.sprite_frames.get_animation_names():
		if _sprite.sprite_frames.get_frame_count(nombre) > 0:
			_sprite.play(nombre)
			return


func _crear_fuego(posicion: Vector2) -> void:
	var fuego := CPUParticles2D.new()
	fuego.emitting = false
	fuego.one_shot = true
	fuego.amount = 60
	fuego.lifetime = 1.2
	fuego.explosiveness = 1.0
	fuego.direction = Vector2.UP
	fuego.spread = 45.0
	fuego.gravity = Vector2(0, -65)
	fuego.initial_velocity_min = 35.0
	fuego.initial_velocity_max = 75.0
	fuego.scale_amount_min = 3.0
	fuego.scale_amount_max = 6.0
	fuego.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	fuego.emission_rect_extents = Vector2(18, 5)

	var colores := Gradient.new()
	colores.set_color(0, Color(1.0, 0.9, 0.2, 1.0))
	colores.set_color(1, Color(0.6, 0.05, 0.0, 0.0))
	colores.add_point(0.4, Color(1.0, 0.25, 0.0, 1.0))

	fuego.color_ramp = colores
	fuego.z_index = 101
	add_child(fuego)
	fuego.global_position = posicion

	fuego.finished.connect(fuego.queue_free)
	fuego.restart()
	fuego.emitting = true
