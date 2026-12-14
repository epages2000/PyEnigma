extends Node2D

signal terminada

@export var reloj: CanvasLayer
@export var puntos_final: Node2D
@export var cinematica_diablo: Node2D
@export var destino_cantuna: Marker2D

@export_range(20.0, 200.0, 5.0) var velocidad_retirada: float = 85.0
@export_range(20.0, 200.0, 5.0) var velocidad_cantuna: float = 100.0
@export_range(0.1, 0.5, 0.01) var duracion_parpadeo: float = 0.14

@export var probar_final_al_iniciar: bool = false

var _jugador: CharacterBody2D
var _iniciada: bool = false
var _protecciones: Array[NavigationAgent2D] = []
var _mapas_protegidos: Array[RID] = []
var _estados_reloj: Dictionary = {}
var _sprite_cantuna: AnimatedSprite2D
var _caminando_cantuna: bool = false
var _meta_cantuna: Vector2
var _ruta_cantuna: PackedVector2Array
var _siguiente_cantuna: int = 0


func _ready() -> void:
	_preparar.call_deferred()


func _preparar() -> void:
	_resolver_referencias()

	if not is_instance_valid(reloj):
		push_error(
			"FinalPersecucion: no se encontro RelojPersecucion en esta escena."
		)
		return

	if reloj.has_signal("capturado_sin_morir"):
		if not reloj.is_connected("capturado_sin_morir", _comenzar):
			reloj.connect("capturado_sin_morir", _comenzar)

	var script_reloj: Script = reloj.get_script() as Script

	if script_reloj != null:
		var estados: Variant = script_reloj.get_script_constant_map().get(
			"Estado", {}
		)

		if estados is Dictionary:
			_estados_reloj = estados

	print("[FinalPersecucion] LISTO. Esperando la captura.")

	if probar_final_al_iniciar:
		reloj.set_physics_process(false)

		var contador: Timer = reloj.get_node_or_null("Timer") as Timer

		if contador != null:
			contador.stop()

		if reloj.has_method("_bloquear_jugador"):
			reloj.call("_bloquear_jugador")

		if reloj.has_method("_detener_diablitos"):
			reloj.call("_detener_diablitos")

		await get_tree().create_timer(0.5).timeout
		_comenzar()


func _resolver_referencias() -> void:
	var escena: Node = get_tree().current_scene

	if escena == null:
		return

	if not is_instance_valid(reloj):
		reloj = get_tree().get_first_node_in_group(
			"control_persecucion"
		) as CanvasLayer

		if reloj == null:
			reloj = escena.find_child(
				"RelojPersecucion", true, false
			) as CanvasLayer

	if is_instance_valid(reloj):
		_jugador = reloj.get("jugador") as CharacterBody2D

	if not is_instance_valid(_jugador):
		_jugador = escena.find_child(
			"Cantuna", true, false
		) as CharacterBody2D

	if not is_instance_valid(puntos_final):
		puntos_final = escena.find_child(
			"PuntosFinal", true, false
		) as Node2D

		if puntos_final == null:
			puntos_final = escena.find_child(
				"Puntosfinal", true, false
			) as Node2D

	if not is_instance_valid(cinematica_diablo):
		cinematica_diablo = escena.find_child(
			"CinematicaFinal", true, false
		) as Node2D

	if not is_instance_valid(destino_cantuna):
		destino_cantuna = _buscar_marcador("DestinoCantuna")


func _process(_delta: float) -> void:
	if _iniciada or not is_instance_valid(reloj):
		return

	# También funciona si la señal de captura ya ocurrió.
	if _estados_reloj.has("CAPTURADO"):
		if reloj.get("estado") == _estados_reloj["CAPTURADO"]:
			_comenzar()


func _comenzar() -> void:
	if _iniciada:
		return

	_iniciada = true
	_resolver_referencias()

	if not is_instance_valid(_jugador) or not is_instance_valid(reloj):
		push_error(
			"FinalPersecucion: asigna a Cantuna en Jugador de RelojPersecucion."
		)
		return

	print("[FinalPersecucion] CAPTURA. Comienzan los dos parpadeos.")

	if _estados_reloj.has("CAPTURADO"):
		reloj.set("estado", _estados_reloj["CAPTURADO"])

	if reloj.has_method("_bloquear_jugador"):
		reloj.call("_bloquear_jugador")

	if reloj.has_method("_detener_diablitos"):
		reloj.call("_detener_diablitos")

	var contador: Timer = reloj.get_node_or_null("Timer") as Timer

	if contador != null:
		contador.stop()

	var texto: CanvasItem = reloj.get_node_or_null("Texto") as CanvasItem

	if texto != null:
		texto.hide()

	await _parpadear_pantalla()

	if not is_instance_valid(puntos_final):
		push_error("Asigna el nodo Puntosfinal en FinalPersecucion.")
		return

	# Los marcadores permanecen fijos al moverse Cantuna.
	if _jugador.is_ancestor_of(puntos_final):
		puntos_final.reparent(get_tree().current_scene, true)

	# Cantuna empieza a caminar mientras los diablitos se retiran.
	if not await _preparar_caminata_cantuna(false):
		return

	await _retirar_diablitos()

	if not await _mover_cantuna():
		return

	if not is_instance_valid(cinematica_diablo):
		push_error(
			"CinematicaFinal necesita el script cinematica_final_diablo.gd."
		)
		return

	if not cinematica_diablo.has_method("iniciar"):
		push_error(
			"CinematicaFinal necesita el script cinematica_final_diablo.gd."
		)
		return

	if cinematica_diablo.get("escena_diablo") == null:
		push_error(
			"Asigna la escena del Diablo en Escena Diablo de CinematicaFinal."
		)
		return

	await _aparecer_diablo()

	print("[FinalPersecucion] TERMINADO.")
	terminada.emit()


func _parpadear_pantalla() -> void:
	var capa := CanvasLayer.new()
	capa.layer = 1000
	add_child(capa)

	var negro := ColorRect.new()
	negro.color = Color.BLACK
	negro.mouse_filter = Control.MOUSE_FILTER_STOP
	capa.add_child(negro)
	negro.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	for _vuelta in range(2):
		negro.show()
		await get_tree().create_timer(duracion_parpadeo).timeout

		negro.hide()
		await get_tree().create_timer(duracion_parpadeo).timeout

	capa.queue_free()


func _retirar_diablitos() -> void:
	var pendientes: Array[Dictionary] = []
	var limite: float = 8.0

	for diablito: CharacterBody2D in _listar_diablitos():
		var punto: Marker2D = _buscar_marcador(str(diablito.name))

		if punto == null:
			push_warning(
				"Falta el marcador PuntosFinal/" + str(diablito.name)
			)
			continue

		var agente: NavigationAgent2D = diablito.get(
			"_agente"
		) as NavigationAgent2D

		if agente == null:
			continue

		var destino: Vector2 = punto.global_position
		var mapa: RID = agente.get_navigation_map()
		var compartido: Node = diablito.get("_mapa") as Node

		if is_instance_valid(compartido):
			for _intento in range(120):
				if compartido.get("listo"):
					break

				await get_tree().physics_frame

			if compartido.get("listo"):
				mapa = compartido.call("get_navigation_map")
				agente.set_navigation_map(mapa)
				diablito.set("_mapa_asignado", true)

		if mapa.is_valid():
			if NavigationServer2D.map_get_closest_point_owner(
				mapa, destino
			).is_valid():
				destino = NavigationServer2D.map_get_closest_point(
					mapa, destino
				)

				_proteger_jugador(mapa)

				var ruta: PackedVector2Array = NavigationServer2D.map_get_path(
					mapa, diablito.global_position, destino, true
				)

				limite = maxf(
					limite,
					8.0 + _longitud(ruta) / velocidad_retirada * 2.0
				)

		var objetivo := CharacterBody2D.new()
		objetivo.collision_layer = 0
		objetivo.collision_mask = 0
		add_child(objetivo)
		objetivo.global_position = destino

		pendientes.append({
			"diablito": diablito,
			"objetivo": objetivo,
			"anterior": diablito.get("objetivo"),
			"velocidad": diablito.get("velocidad"),
			"distancia": diablito.get("distancia_parada"),
			"prioridad": agente.avoidance_priority
		})

		diablito.set("objetivo", objetivo)
		diablito.set("velocidad", velocidad_retirada)
		diablito.set("distancia_parada", 2.0)
		diablito.set("_reloj", 0.0)

		agente.avoidance_priority = 0.5
		agente.max_speed = velocidad_retirada
		agente.target_position = destino
		agente.avoidance_enabled = true

		diablito.set_physics_process(true)

	var transcurrido: float = 0.0

	while not pendientes.is_empty() and transcurrido < limite:
		await get_tree().physics_frame
		transcurrido += get_physics_process_delta_time()

		for indice in range(pendientes.size() - 1, -1, -1):
			var datos: Dictionary = pendientes[indice]
			var diablito: CharacterBody2D = datos.diablito
			var objetivo: CharacterBody2D = datos.objetivo

			if not is_instance_valid(diablito):
				objetivo.queue_free()
				pendientes.remove_at(indice)

			elif diablito.global_position.distance_to(
				objetivo.global_position
			) <= 6.0:
				_terminar_retirada(datos)
				pendientes.remove_at(indice)

	for datos: Dictionary in pendientes:
		push_warning(
			"Revisa que el marcador de "
			+ str(datos.diablito.name)
			+ " quede en suelo libre."
		)
		_terminar_retirada(datos)

	for proteccion: NavigationAgent2D in _protecciones:
		proteccion.queue_free()

	_protecciones.clear()
	_mapas_protegidos.clear()


func _buscar_marcador(nombre: String) -> Marker2D:
	if not is_instance_valid(puntos_final):
		return null

	for nodo: Node in puntos_final.find_children(
		"*", "Marker2D", true, false
	):
		if str(nodo.name).to_lower() == nombre.to_lower():
			return nodo as Marker2D

	return null


func _listar_diablitos() -> Array[CharacterBody2D]:
	var resultado: Array[CharacterBody2D] = []

	for nodo: Node in get_tree().current_scene.find_children(
		"*", "CharacterBody2D", true, false
	):
		if nodo == _jugador:
			continue

		if not nodo.has_method("_preparar_mapa_compartido"):
			continue

		resultado.append(nodo as CharacterBody2D)

	return resultado


func _longitud(ruta: PackedVector2Array) -> float:
	var total: float = 0.0

	for indice in range(1, ruta.size()):
		total += ruta[indice - 1].distance_to(ruta[indice])

	return total


func _preparar_caminata_cantuna(esquivar_diablitos: bool) -> bool:
	if not is_instance_valid(destino_cantuna):
		push_error(
			"Crea DestinoCantuna dentro de Puntosfinal "
			+ "y asignalo en FinalPersecucion."
		)
		return false

	var diablitos: Array[CharacterBody2D] = _listar_diablitos()

	_ruta_cantuna = await _crear_ruta_cantuna(
		diablitos, esquivar_diablitos
	)

	if _ruta_cantuna.is_empty():
		push_error("No hay un camino libre hasta DestinoCantuna.")
		return false

	if _ruta_cantuna[-1].distance_to(
		destino_cantuna.global_position
	) > 5.0:
		push_error(
			"Separa DestinoCantuna de paredes y diablitos."
		)
		return false

	_meta_cantuna = _ruta_cantuna[-1]

	var sprites: Array[Node] = _jugador.find_children(
		"*", "AnimatedSprite2D", true, false
	)

	if not sprites.is_empty():
		_sprite_cantuna = sprites[0] as AnimatedSprite2D

	_siguiente_cantuna = 0
	_caminando_cantuna = true

	return true


func _mover_cantuna() -> bool:
	# Ajusta el camino restante para rodear a los diablitos quietos.
	if not await _preparar_caminata_cantuna(true):
		return false

	var limite: float = (
		8.0 + _longitud(_ruta_cantuna) / velocidad_cantuna * 3.0
	)
	var transcurrido: float = 0.0

	while _caminando_cantuna and transcurrido < limite:
		await get_tree().physics_frame
		transcurrido += get_physics_process_delta_time()

	var llego: bool = (
		_jugador.global_position.distance_to(_meta_cantuna) <= 4.0
	)

	_caminando_cantuna = false
	_jugador.velocity = Vector2.ZERO
	_animar_cantuna(Vector2.ZERO)

	if not llego:
		push_error(
			"Cantuna no pudo llegar. Coloca DestinoCantuna "
			+ "en suelo libre, separado de los diablitos."
		)
		return false

	var camara: Camera2D = get_viewport().get_camera_2d()

	if camara != null:
		camara.reset_smoothing()
		camara.force_update_scroll()

	return true


func _crear_ruta_cantuna(
	diablitos: Array[CharacterBody2D],
	esquivar_diablitos: bool
) -> PackedVector2Array:
	var original: NavigationPolygon

	for diablito: CharacterBody2D in diablitos:
		var compartido: Node = diablito.get("_mapa") as Node

		if is_instance_valid(compartido):
			original = compartido.get("_poligono") as NavigationPolygon

			if original != null:
				if not esquivar_diablitos:
					var mapa_compartido: RID = compartido.call(
						"get_navigation_map"
					)

					return NavigationServer2D.map_get_path(
						mapa_compartido,
						_jugador.global_position,
						destino_cantuna.global_position,
						true
					)

				break

	if original == null:
		return PackedVector2Array()

	var escena: Node2D = get_tree().current_scene as Node2D
	var poligono: NavigationPolygon = original.duplicate() as NavigationPolygon

	poligono.agent_radius = 12.0
	poligono.cell_size = 2.0

	var geometria := NavigationMeshSourceGeometryData2D.new()

	NavigationServer2D.parse_source_geometry_data(
		poligono, geometria, escena
	)

	if esquivar_diablitos:
		for diablito: CharacterBody2D in diablitos:
			var centro: Vector2 = escena.to_local(diablito.global_position)
			var contorno := PackedVector2Array()

			for indice in range(8):
				contorno.append(
					centro
					+ Vector2.from_angle(TAU * indice / 8.0) * 12.0
				)

			geometria.add_obstruction_outline(contorno)

	NavigationServer2D.bake_from_source_geometry_data(
		poligono, geometria
	)

	var mapa: RID = NavigationServer2D.map_create()
	NavigationServer2D.map_set_active(mapa, true)
	NavigationServer2D.map_set_cell_size(mapa, 2.0)
	NavigationServer2D.map_set_use_async_iterations(mapa, false)

	var region: RID = NavigationServer2D.region_create()
	NavigationServer2D.region_set_map(region, mapa)
	NavigationServer2D.region_set_navigation_polygon(region, poligono)
	NavigationServer2D.region_set_transform(region, escena.global_transform)

	await get_tree().physics_frame
	await get_tree().physics_frame

	var ruta: PackedVector2Array = NavigationServer2D.map_get_path(
		mapa,
		_jugador.global_position,
		destino_cantuna.global_position,
		true
	)

	NavigationServer2D.free_rid(region)
	NavigationServer2D.free_rid(mapa)

	return ruta


func _physics_process(delta: float) -> void:
	if not _caminando_cantuna:
		return

	while _siguiente_cantuna < _ruta_cantuna.size():
		if _jugador.global_position.distance_to(
			_ruta_cantuna[_siguiente_cantuna]
		) > 1.5:
			break

		_siguiente_cantuna += 1

	if _siguiente_cantuna >= _ruta_cantuna.size():
		_caminando_cantuna = false
		_jugador.velocity = Vector2.ZERO
		_animar_cantuna(Vector2.ZERO)
		_actualizar_evitacion_cantuna(Vector2.ZERO)
		return

	var siguiente: Vector2 = _ruta_cantuna[_siguiente_cantuna]
	var diferencia: Vector2 = siguiente - _jugador.global_position

	_caminar_cantuna(
		diferencia.normalized()
		* minf(
			velocidad_cantuna,
			diferencia.length() / maxf(delta, 0.001)
		)
	)


func _caminar_cantuna(velocidad: Vector2) -> void:
	if not _caminando_cantuna:
		return

	_jugador.velocity = velocidad
	_jugador.move_and_slide()

	_animar_cantuna(_jugador.get_real_velocity())
	_actualizar_evitacion_cantuna(_jugador.get_real_velocity())


func _actualizar_evitacion_cantuna(velocidad: Vector2) -> void:
	for proteccion: NavigationAgent2D in _protecciones:
		if is_instance_valid(proteccion):
			proteccion.velocity = velocidad


func _animar_cantuna(velocidad: Vector2) -> void:
	if not is_instance_valid(_sprite_cantuna):
		return

	if _sprite_cantuna.sprite_frames == null:
		return

	var candidatos: Array[String] = []

	if velocidad.length_squared() > 1.0:
		var direccion: String

		if absf(velocidad.x) < absf(velocidad.y) * 0.4:
			direccion = "up" if velocidad.y < 0.0 else "down"
		else:
			direccion = "left_" if velocidad.x < 0.0 else "right_"
			direccion += "up" if velocidad.y < -0.1 else "down"

		candidatos = ["walk_" + direccion, "walk"]
	else:
		candidatos = [
			str(_sprite_cantuna.animation).to_lower().replace("walk", "idle"),
			"idle_down",
			"idle"
		]

	for candidato: String in candidatos:
		for nombre: StringName in _sprite_cantuna.sprite_frames.get_animation_names():
			if str(nombre).to_lower().replace("_", "") == candidato.replace("_", ""):
				_sprite_cantuna.play(nombre)
				return


func _proteger_jugador(mapa: RID) -> void:
	if _mapas_protegidos.has(mapa):
		return

	var proteccion := NavigationAgent2D.new()
	proteccion.radius = 16.0
	proteccion.max_speed = velocidad_cantuna
	proteccion.avoidance_priority = 1.0
	proteccion.avoidance_mask = 0

	_jugador.add_child(proteccion)
	proteccion.set_navigation_map(mapa)
	proteccion.avoidance_enabled = true
	proteccion.velocity = Vector2.ZERO

	_protecciones.append(proteccion)
	_mapas_protegidos.append(mapa)


func _terminar_retirada(datos: Dictionary) -> void:
	var diablito: CharacterBody2D = datos.diablito

	diablito.set("_puede_moverse", false)
	diablito.call("_detener")
	diablito.set_physics_process(false)

	var agente: NavigationAgent2D = diablito.get(
		"_agente"
	) as NavigationAgent2D

	agente.avoidance_enabled = false
	agente.avoidance_priority = datos.prioridad

	diablito.set("objetivo", datos.anterior)
	diablito.set("velocidad", datos.velocidad)
	diablito.set("distancia_parada", datos.distancia)

	datos.objetivo.queue_free()


func _aparecer_diablo() -> void:
	var nueva := Node2D.new()
	nueva.set_script(cinematica_diablo.get_script())

	for propiedad: Dictionary in cinematica_diablo.get_property_list():
		var uso: int = propiedad.usage

		if uso & PROPERTY_USAGE_SCRIPT_VARIABLE and uso & PROPERTY_USAGE_STORAGE:
			nueva.set(
				propiedad.name,
				cinematica_diablo.get(propiedad.name)
			)

	var aparicion: Marker2D = puntos_final.get_node_or_null(
		"AparicionDiablo"
	) as Marker2D

	var destino: Marker2D = puntos_final.get_node_or_null(
		"DestinoDiablo"
	) as Marker2D

	if aparicion != null:
		nueva.set("aparicion_diablo", aparicion)

	if destino != null:
		nueva.set("destino_diablo", destino)

	get_tree().current_scene.add_child(nueva)
	await nueva.call("iniciar", _jugador)
