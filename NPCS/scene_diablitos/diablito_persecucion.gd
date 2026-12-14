extends CharacterBody2D

@export var objetivo: CharacterBody2D
@export var velocidad: float = 140.0
@export var distancia_parada: float = 18.0
@export_range(2.0, 64.0, 0.5) var radio_cuerpo: float = 8.0
@export_range(0.1, 1.0, 0.05) var intervalo_recalculo: float = 0.25
@export var evitar_otros_diablitos: bool = true

var _agente: NavigationAgent2D
var _mapa: MapaPersecucion
var _reloj: float = 0.0
var _mapa_asignado: bool = false
var _puede_moverse: bool = false
var _sprite: AnimatedSprite2D
var _posicion_anterior: Vector2
var _tiempo_caminando: float = 0.0


func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	_posicion_anterior = global_position
	_preparar_animaciones()

	_agente = NavigationAgent2D.new()
	_agente.name = "NavegacionDiablito"
	_agente.path_desired_distance = 4.0
	_agente.target_desired_distance = distancia_parada
	_agente.path_max_distance = 32.0
	_agente.radius = radio_cuerpo
	_agente.max_speed = velocidad
	_agente.neighbor_distance = maxf(64.0, radio_cuerpo * 6.0)
	_agente.time_horizon_agents = 0.35
	_agente.velocity_computed.connect(_aplicar_velocidad)
	add_child(_agente)

	_preparar_mapa_compartido()

	if objetivo == null:
		push_warning("Asigna a Cantuna en Objetivo del diablito: " + str(name))


func _process(delta: float) -> void:
	var desplazamiento: Vector2 = global_position - _posicion_anterior
	_posicion_anterior = global_position

	# Detecta si el personaje realmente se está desplazando.
	if desplazamiento.length_squared() > maxf(delta * delta, 0.000001):
		_tiempo_caminando = 0.10
	else:
		_tiempo_caminando = maxf(0.0, _tiempo_caminando - delta)

	# Evita reiniciar walk entre dos pasos de física.
	_reproducir_animacion(
		&"walk" if _tiempo_caminando > 0.0 else &"idle"
	)


func _physics_process(delta: float) -> void:
	_puede_moverse = false

	if not is_instance_valid(objetivo) or not is_instance_valid(_mapa):
		_detener()
		return

	if not _mapa.listo:
		_detener()
		return

	if not _mapa_asignado:
		_agente.set_navigation_map(_mapa.get_navigation_map())
		_agente.avoidance_enabled = evitar_otros_diablitos
		_mapa_asignado = true

	if NavigationServer2D.map_get_iteration_id(_agente.get_navigation_map()) == 0:
		_detener()
		return

	_agente.max_speed = velocidad
	_agente.target_desired_distance = distancia_parada

	_reloj -= delta
	if _reloj <= 0.0:
		_reloj = intervalo_recalculo
		_agente.target_position = objetivo.global_position

	if global_position.distance_to(objetivo.global_position) <= distancia_parada:
		_detener()
		return

	if _agente.is_navigation_finished():
		_detener()
		return

	var siguiente: Vector2 = _agente.get_next_path_position()
	var movimiento: Vector2 = global_position.direction_to(siguiente) * velocidad

	_puede_moverse = true

	if _agente.avoidance_enabled:
		_agente.velocity = movimiento
	else:
		_aplicar_velocidad(movimiento)


func _detener() -> void:
	velocity = Vector2.ZERO

	if is_instance_valid(_agente) and _agente.avoidance_enabled:
		_agente.velocity = Vector2.ZERO


func _aplicar_velocidad(velocidad_segura: Vector2) -> void:
	if not _puede_moverse or not is_instance_valid(objetivo):
		velocity = Vector2.ZERO
		return

	velocity = velocidad_segura
	move_and_slide()


func _preparar_animaciones() -> void:
	for nodo: Node in find_children("*", "AnimatedSprite2D", true, false):
		var candidato: AnimatedSprite2D = nodo as AnimatedSprite2D
		var cuadros: SpriteFrames = candidato.sprite_frames

		if cuadros == null:
			continue

		if cuadros.has_animation(&"walk") and cuadros.has_animation(&"idle"):
			_sprite = candidato
			_sprite.sprite_frames = cuadros.duplicate() as SpriteFrames
			_sprite.process_mode = Node.PROCESS_MODE_INHERIT

			if _sprite.speed_scale <= 0.0:
				_sprite.speed_scale = 1.0

			for animacion: StringName in [&"walk", &"idle"]:
				_sprite.sprite_frames.set_animation_loop(animacion, true)

				if _sprite.sprite_frames.get_animation_speed(animacion) <= 0.0:
					_sprite.sprite_frames.set_animation_speed(animacion, 8.0)

			_reproducir_animacion(&"idle")
			return

	push_warning(
		"Falta un AnimatedSprite2D con las animaciones walk e idle en: "
		+ str(name)
	)


func _reproducir_animacion(animacion: StringName) -> void:
	if not is_instance_valid(_sprite) or _sprite.sprite_frames == null:
		return

	# No reinicia la animación en cada fotograma.
	if _sprite.animation != animacion or not _sprite.is_playing():
		_sprite.play(animacion)


func _preparar_mapa_compartido() -> void:
	var escena: Node = get_tree().current_scene

	if escena == null:
		push_error("Ejecuta Persecucion para preparar la navegacion de los diablitos.")
		return

	var clave := StringName(
		"_nav_diablitos_%d_%d"
		% [collision_mask, roundi(radio_cuerpo * 10.0)]
	)

	if escena.has_meta(clave):
		var existente: Variant = escena.get_meta(clave)

		if is_instance_valid(existente):
			_mapa = existente as MapaPersecucion
			return

	_mapa = MapaPersecucion.new()
	_mapa.name = "MapaPersecucionAutomatico"
	_mapa.radio = radio_cuerpo + 2.0
	_mapa.capas_obstaculos = collision_mask

	escena.set_meta(clave, _mapa)
	escena.add_child.call_deferred(_mapa)


class MapaPersecucion extends Node2D:
	var listo: bool = false
	var radio: float = 10.0
	var capas_obstaculos: int = 1

	var _mapa_rid: RID
	var _region_rid: RID
	var _region: NavigationRegion2D
	var _poligono: NavigationPolygon
	var _malla: NavigationMesh


	func _ready() -> void:
		_mapa_rid = NavigationServer2D.map_create()
		NavigationServer2D.map_set_active(_mapa_rid, true)
		NavigationServer2D.map_set_use_async_iterations(_mapa_rid, false)
		NavigationServer2D.map_set_cell_size(_mapa_rid, 1.0)

		_region = NavigationRegion2D.new()
		_region.name = "RegionPersecucion"
		_region.navigation_layers = 1
		_region.use_edge_connections = false
		add_child(_region)

		_region.set_navigation_map(_mapa_rid)
		_region_rid = _region.get_rid()
		_construir.call_deferred()


	func _construir() -> void:
		await get_tree().physics_frame
		await get_tree().physics_frame

		var escena: Node2D = get_tree().current_scene as Node2D

		if escena == null:
			push_error("La escena de Persecucion debe tener una raiz Node2D.")
			return

		global_transform = escena.global_transform

		var limites: Rect2 = _limites_del_tilemap(escena)

		if not limites.has_area():
			push_error("No hay tiles para calcular el area de navegacion de Persecucion.")
			return

		_poligono = NavigationPolygon.new()
		var poligono: NavigationPolygon = _poligono

		poligono.agent_radius = radio
		poligono.cell_size = 1.0
		poligono.parsed_geometry_type = NavigationPolygon.PARSED_GEOMETRY_STATIC_COLLIDERS
		poligono.parsed_collision_mask = capas_obstaculos
		poligono.source_geometry_mode = NavigationPolygon.SOURCE_GEOMETRY_ROOT_NODE_CHILDREN

		poligono.add_outline(PackedVector2Array([
			limites.position,
			Vector2(limites.end.x, limites.position.y),
			limites.end,
			Vector2(limites.position.x, limites.end.y)
		]))

		var geometria := NavigationMeshSourceGeometryData2D.new()

		NavigationServer2D.parse_source_geometry_data(
			poligono, geometria, escena
		)
		NavigationServer2D.bake_from_source_geometry_data(
			poligono, geometria
		)

		if poligono.get_polygon_count() == 0:
			push_error("No quedo espacio navegable. Revisa las colisiones y el radio del diablito.")
			return

		_malla = poligono.get_navigation_mesh()
		_region.navigation_polygon = poligono

		await get_tree().physics_frame
		await get_tree().physics_frame

		poligono.set_vertices(poligono.get_vertices())
		_region.navigation_polygon = null
		_region.navigation_polygon = poligono

		await get_tree().physics_frame
		await get_tree().physics_frame

		var centro: Vector2 = to_global(limites.get_center())

		while is_inside_tree() and not NavigationServer2D.map_get_closest_point_owner(
			_mapa_rid, centro
		).is_valid():
			await get_tree().physics_frame

		listo = true


	func _limites_del_tilemap(escena: Node2D) -> Rect2:
		var limites := Rect2()
		var hay_puntos: bool = false

		for nodo: Node in escena.find_children("*", "", true, false):
			if not (nodo is TileMapLayer or nodo is TileMap):
				continue

			var celdas: Rect2i = nodo.get_used_rect()
			var tileset: TileSet = nodo.tile_set

			if tileset == null or not celdas.has_area():
				continue

			var capa: Node2D = nodo as Node2D
			var tamano := Vector2(tileset.tile_size)
			var origen: Vector2 = Vector2(celdas.position) * tamano
			var extremo: Vector2 = Vector2(celdas.end) * tamano

			var esquinas := PackedVector2Array([
				origen,
				Vector2(extremo.x, origen.y),
				extremo,
				Vector2(origen.x, extremo.y)
			])

			for esquina: Vector2 in esquinas:
				var punto: Vector2 = to_local(capa.to_global(esquina))

				if not hay_puntos:
					limites = Rect2(punto, Vector2.ZERO)
					hay_puntos = true
				else:
					limites = limites.expand(punto)

		return limites


	func get_navigation_map() -> RID:
		return _mapa_rid


	func _exit_tree() -> void:
		if _mapa_rid.is_valid():
			NavigationServer2D.free_rid(_mapa_rid)
