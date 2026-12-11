extends Node2D

signal terminada
signal ruta_lista
signal caminata_terminada

const PASO_RUTA: float = 8.0

@export var escena_diablo: PackedScene
@export var aparicion_diablo: Marker2D
@export var destino_diablo: Marker2D

@export var duracion_camara: float = 1.0
@export var velocidad_diablo: float = 45.0

var _jugador: CharacterBody2D
var _diablo: CharacterBody2D
var _sprite: AnimatedSprite2D
var _camara_ruta: Camera2D

var _modo := Node.PROCESS_MODE_INHERIT
var _modo_colision := CollisionObject2D.DISABLE_MODE_REMOVE
var _iniciada: bool = false

var _limites: Rect2
var _ruta: PackedVector2Array = []
var _indice: int = 0
var _pedir_ruta: bool = false
var _caminando: bool = false
var _tiempo: float = 0.0
var _direccion: String = "down"


func iniciar(jugador: CharacterBody2D) -> void:
	if _iniciada:
		return

	if escena_diablo == null or aparicion_diablo == null or destino_diablo == null:
		push_error("Asigna la escena del Diablo y los dos marcadores.")
		return

	var original := get_viewport().get_camera_2d()

	if original == null:
		push_error("Cantuña necesita una Camera2D activa.")
		return

	var personaje := escena_diablo.instantiate()

	if not personaje is CharacterBody2D:
		personaje.free()
		push_error("La raíz del Diablo debe ser CharacterBody2D.")
		return

	_iniciada = true
	_jugador = jugador

	var centro := original.get_screen_center_position()

	_limites = Rect2(
		Vector2(original.limit_left, original.limit_top),
		Vector2(
			original.limit_right - original.limit_left,
			original.limit_bottom - original.limit_top
		)
	)

	_control(false)

	# Cámara para la aparición.
	var camara := original.duplicate() as Camera2D
	camara.position_smoothing_enabled = false
	camara.drag_horizontal_enabled = false
	camara.drag_vertical_enabled = false

	add_child(camara)
	camara.global_position = centro
	camara.make_current()
	camara.force_update_scroll()

	_camara_ruta = camara

	# Preparar al Diablo.
	_diablo = personaje as CharacterBody2D
	_diablo.set_script(null)

	for otra_camara in _diablo.find_children("*", "Camera2D", true, false):
		(otra_camara as Camera2D).enabled = false

	_diablo.hide()
	add_child(_diablo)

	_diablo.global_position = aparicion_diablo.global_position
	_diablo.velocity = Vector2.ZERO
	_diablo.motion_mode = CharacterBody2D.MOTION_MODE_FLOATING

	_diablo.collision_mask = (
		_jugador.collision_mask | _jugador.collision_layer
	)

	_diablo.reset_physics_interpolation()
	_diablo.remove_from_group("jugador")

	_sprite = _diablo.get_node_or_null("AnimatedSprite2D") as AnimatedSprite2D

	await _enfocar(camara, aparicion_diablo.global_position)

	_fuego()
	_animar("idle_down")
	_diablo.show()

	await get_tree().create_timer(0.6).timeout

	# Buscar automáticamente por dónde caminar.
	_pedir_ruta = true
	await ruta_lista

	if not _ruta.is_empty():
		_indice = 0
		_tiempo = 2.0

		var anterior := _diablo.global_position

		for punto in _ruta:
			_tiempo += anterior.distance_to(punto) / maxf(velocidad_diablo, 1.0)
			anterior = punto

		_tiempo = _tiempo * 2.0 + 2.0
		_caminando = true

		await caminata_terminada
	else:
		push_warning("No hay camino libre. Revisa los marcadores y las colisiones.")

	_animar("idle_" + _direccion)

	await get_tree().create_timer(0.4).timeout
	await _enfocar(camara, centro)

	_control(true)

	original.make_current()
	original.reset_smoothing()
	original.force_update_scroll()

	camara.queue_free()
	terminada.emit()


func _physics_process(delta: float) -> void:
	if _pedir_ruta:
		_pedir_ruta = false
		_ruta = _buscar_ruta()
		ruta_lista.emit()

	if not _caminando:
		return

	while _indice < _ruta.size() and _diablo.global_position.distance_to(_ruta[_indice]) < 0.5:
		_indice += 1

	_tiempo -= delta

	if _indice >= _ruta.size() or _tiempo <= 0.0:
		_caminando = false
		_diablo.velocity = Vector2.ZERO
		caminata_terminada.emit()
		return

	var diferencia := _ruta[_indice] - _diablo.global_position

	var rapidez := minf(
		maxf(velocidad_diablo, 1.0),
		diferencia.length() / maxf(delta, 0.001)
	)

	_diablo.velocity = diferencia.normalized() * rapidez
	_diablo.move_and_slide()

	_camara_ruta.global_position = _diablo.global_position
	_orientar(_diablo.get_real_velocity())


func _buscar_ruta() -> PackedVector2Array:
	if _limites.size.x <= 0 or _limites.size.y <= 0:
		push_error("Configura los cuatro límites de la cámara del minijuego.")
		return PackedVector2Array()

	var columnas := ceili(_limites.size.x / PASO_RUTA) + 1
	var filas := ceili(_limites.size.y / PASO_RUTA) + 1

	if columnas * filas > 100000:
		push_error("Revisa los límites de la cámara: abarcan demasiado terreno.")
		return PackedVector2Array()

	var tiene_forma := false

	for propietario in _diablo.get_shape_owners():
		if not _diablo.is_shape_owner_disabled(propietario):
			if _diablo.shape_owner_get_shape_count(propietario) > 0:
				tiene_forma = true

	if not tiene_forma:
		push_error("El Diablo necesita una CollisionShape2D activa con una forma.")
		return PackedVector2Array()

	var mapa := AStarGrid2D.new()
	mapa.region = Rect2i(0, 0, columnas, filas)
	mapa.cell_size = Vector2(PASO_RUTA, PASO_RUTA)
	mapa.offset = _limites.position

	mapa.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	mapa.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	mapa.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	mapa.update()

	# Comprobar dónde cabe el cuerpo del Diablo.
	var transformacion := _diablo.global_transform

	for y in range(filas):
		for x in range(columnas):
			var celda := Vector2i(x, y)
			var punto := mapa.get_point_position(celda)

			transformacion.origin = punto

			var ocupado := not _limites.has_point(punto)

			if not ocupado:
				ocupado = _diablo.test_move(
					transformacion, Vector2.ZERO, null, 0.5, true
				)

			mapa.set_point_solid(celda, ocupado)

	var inicio := _celda_libre(_diablo.global_position, mapa)
	var fin := _celda_libre(destino_diablo.global_position, mapa)

	if inicio.x < 0 or fin.x < 0:
		return PackedVector2Array()

	var camino := mapa.get_point_path(inicio, fin)

	if not camino.is_empty():
		camino.append(destino_diablo.global_position)

	return _simplificar_camino(camino)


func _celda_libre(posicion: Vector2, mapa: AStarGrid2D) -> Vector2i:
	if not _limites.has_point(posicion):
		return Vector2i(-1, -1)

	var transformacion := _diablo.global_transform
	transformacion.origin = posicion

	if _diablo.test_move(transformacion, Vector2.ZERO, null, 0.5, true):
		return Vector2i(-1, -1)

	var aproximada := Vector2i(
		((posicion - mapa.offset) / PASO_RUTA).round()
	)

	var mejor := Vector2i(-1, -1)
	var distancia_menor: float = INF

	for y in range(aproximada.y - 2, aproximada.y + 3):
		for x in range(aproximada.x - 2, aproximada.x + 3):
			var celda := Vector2i(x, y)

			if not mapa.region.has_point(celda) or mapa.is_point_solid(celda):
				continue

			var punto := mapa.get_point_position(celda)

			if _diablo.test_move(
				transformacion, punto - posicion, null, 0.5, true
			):
				continue

			var distancia := posicion.distance_squared_to(punto)

			if distancia < distancia_menor:
				distancia_menor = distancia
				mejor = celda

	return mejor


func _simplificar_camino(camino: PackedVector2Array) -> PackedVector2Array:
	var salida := PackedVector2Array()
	var desde := _diablo.global_transform
	var indice := 0

	while indice < camino.size():
		var elegido := -1

		for siguiente in range(camino.size() - 1, indice - 1, -1):
			if not _diablo.test_move(
				desde, camino[siguiente] - desde.origin, null, 0.5, true
			):
				elegido = siguiente
				break

		if elegido < 0:
			return PackedVector2Array()

		salida.append(camino[elegido])
		desde.origin = camino[elegido]
		indice = elegido + 1

	return salida


func _orientar(movimiento: Vector2) -> void:
	if movimiento.length_squared() < 0.01:
		_animar("idle_" + _direccion)
		return

	if absf(movimiento.x) < 0.5 or absf(movimiento.x) < absf(movimiento.y) * 0.4:
		_direccion = "up" if movimiento.y < 0 else "down"
	else:
		_direccion = "left_" if movimiento.x < 0 else "right_"
		_direccion += "up" if movimiento.y < -0.5 else "down"

	_animar("walk_" + _direccion)


func _animar(nombre: String) -> void:
	if _sprite == null or _sprite.sprite_frames == null:
		return

	if not _sprite.sprite_frames.has_animation(nombre):
		if nombre == "walk_right_down":
			nombre = "wal_right_down"
		elif nombre == "walk_left_up":
			nombre = "walk_left_up_1"
		elif nombre.begins_with("idle_"):
			nombre = "idle_down"

	if _sprite.sprite_frames.has_animation(nombre):
		_sprite.play(nombre)


func _enfocar(camara: Camera2D, punto: Vector2) -> void:
	var movimiento := create_tween()
	movimiento.set_trans(Tween.TRANS_SINE)
	movimiento.set_ease(Tween.EASE_IN_OUT)

	movimiento.tween_property(
		camara,
		"global_position",
		punto,
		maxf(duracion_camara, 0.01)
	)

	await movimiento.finished


func _control(activar: bool) -> void:
	if activar:
		_jugador.process_mode = _modo
		_jugador.disable_mode = _modo_colision
	else:
		_modo = _jugador.process_mode
		_modo_colision = _jugador.disable_mode

		_jugador.disable_mode = CollisionObject2D.DISABLE_MODE_KEEP_ACTIVE
		_jugador.velocity = Vector2.ZERO

		var sprites := _jugador.find_children(
			"*", "AnimatedSprite2D", true, false
		)

		if not sprites.is_empty():
			var sprite := sprites[0] as AnimatedSprite2D
			var idle := String(sprite.animation).replace("walk_", "idle_")

			if sprite.sprite_frames.has_animation(idle):
				sprite.play(idle)

		_jugador.process_mode = Node.PROCESS_MODE_DISABLED


func _fuego() -> void:
	var fuego := CPUParticles2D.new()
	fuego.emitting = false
	fuego.one_shot = true
	fuego.amount = 40
	fuego.lifetime = 1.0
	fuego.explosiveness = 1.0

	fuego.direction = Vector2.UP
	fuego.gravity = Vector2(0, -60)
	fuego.initial_velocity_min = 30
	fuego.initial_velocity_max = 70
	fuego.scale_amount_min = 3
	fuego.scale_amount_max = 6

	var colores := Gradient.new()
	colores.set_color(0, Color.YELLOW)
	colores.set_color(1, Color(1, 0.15, 0, 0))
	fuego.color_ramp = colores

	add_child(fuego)
	fuego.global_position = aparicion_diablo.global_position
	fuego.z_index = 10

	fuego.finished.connect(fuego.queue_free)
	fuego.emitting = true
