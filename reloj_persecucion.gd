extends CanvasLayer

signal minuto_superado
signal capturado_sin_morir
signal jugador_muerto

enum Estado {
	PREPARANDO,
	SOBREVIVIENDO,
	CAPTURA_FINAL,
	REUNION,
	CAPTURADO,
	MUERTO
}

const MUERTE: PackedScene = preload(
	"res://pantalla_muerte/PantallaMuerte.tscn"
)

@export var jugador: CharacterBody2D
@export_file("*.tscn") var escena_inicio: String = ""
@export_range(1.0, 600.0, 1.0) var duracion_segundos: float = 60.0
@export_range(8.0, 64.0, 1.0) var distancia_captura: float = 24.0
@export var diablo_final: Node2D
@export var punto_aparicion_diablo: Marker2D

@onready var texto: RichTextLabel = $Texto
@onready var contador: Timer = $Timer

var fuente: FontFile
var estado: Estado = Estado.PREPARANDO
var tiempo_restante: float = 60.0

var _diablitos: Array[CharacterBody2D] = []
var _revisar_nuevos: float = 0.0
var _tiempo_reunion: float = 0.0
var _pantalla_muerte: CanvasLayer
var _rayo := PhysicsRayQueryParameters2D.new()
var _mensaje: String = "SOBREVIVE"


func _ready() -> void:
	_preparar_reloj()
	add_to_group("control_persecucion")

	if jugador == null:
		jugador = get_tree().current_scene.find_child(
			"Cantuna", true, false
		) as CharacterBody2D

	if jugador == null:
		push_error(
			"Arrastra Cantuna al campo Jugador de RelojPersecucion."
		)
		return

	if is_instance_valid(diablo_final):
		diablo_final.hide()

	tiempo_restante = duracion_segundos
	_actualizar_tiempo(tiempo_restante)
	_buscar_diablitos()

	estado = Estado.SOBREVIVIENDO
	contador.start(duracion_segundos)


func _physics_process(delta: float) -> void:
	if (
		estado == Estado.PREPARANDO
		or estado == Estado.MUERTO
		or estado == Estado.CAPTURADO
	):
		return

	if not is_instance_valid(jugador):
		return

	_revisar_nuevos -= delta

	if _revisar_nuevos <= 0.0:
		_revisar_nuevos = 0.5
		_buscar_diablitos()

	if estado == Estado.SOBREVIVIENDO:
		tiempo_restante = maxf(0.0, contador.time_left)
		_actualizar_tiempo(tiempo_restante)

		if tiempo_restante <= 0.00001:
			_empezar_captura_final()
			return

		if _hay_diablito_cerca():
			_morir()

	elif estado == Estado.CAPTURA_FINAL:
		if _hay_diablito_cerca():
			estado = Estado.REUNION
			_tiempo_reunion = 1.2
			_mostrar_atrapado()

	elif estado == Estado.REUNION:
		_tiempo_reunion -= delta

		if _tiempo_reunion <= 0.0:
			_terminar_captura()


func _buscar_diablitos() -> void:
	var personajes: Array[Node] = get_tree().current_scene.find_children(
		"*", "CharacterBody2D", true, false
	)

	for nodo: Node in personajes:
		if nodo == jugador:
			continue

		if not nodo.has_method("_preparar_mapa_compartido"):
			continue

		var diablito: CharacterBody2D = nodo as CharacterBody2D

		if not _diablitos.has(diablito):
			_diablitos.append(diablito)
			diablito.set("objetivo", jugador)
			diablito.add_to_group("diablitos_persecucion")


func _hay_diablito_cerca() -> bool:
	var ignorar: Array[RID] = [jugador.get_rid()]

	var personajes: Array[Node] = get_tree().current_scene.find_children(
		"*", "CharacterBody2D", true, false
	)

	for nodo: Node in personajes:
		ignorar.append((nodo as CharacterBody2D).get_rid())

	_rayo.exclude = ignorar
	_rayo.collide_with_areas = false
	_rayo.collide_with_bodies = true
	_rayo.hit_from_inside = true

	for diablito: CharacterBody2D in _diablitos:
		if not is_instance_valid(diablito):
			continue

		var distancia: float = diablito.global_position.distance_to(
			jugador.global_position
		)

		if distancia > distancia_captura:
			continue

		# Una pared entre ambos impide la captura.
		_rayo.from = jugador.global_position
		_rayo.to = diablito.global_position
		_rayo.collision_mask = (
			jugador.collision_mask | diablito.collision_mask
		)

		var obstaculo: Dictionary = (
			jugador.get_world_2d().direct_space_state.intersect_ray(_rayo)
		)

		if obstaculo.is_empty():
			return true

	return false


func _empezar_captura_final() -> void:
	if estado != Estado.SOBREVIVIENDO:
		return

	contador.stop()
	tiempo_restante = 0.0
	estado = Estado.CAPTURA_FINAL

	_bloquear_jugador()
	_mostrar_captura_final()
	minuto_superado.emit()


func _morir() -> void:
	if estado != Estado.SOBREVIVIENDO:
		return

	estado = Estado.MUERTO
	contador.stop()

	_bloquear_jugador()
	_detener_diablitos()
	texto.hide()

	jugador_muerto.emit()
	_mostrar_muerte.call_deferred()


func _mostrar_muerte() -> void:
	if is_instance_valid(_pantalla_muerte):
		return

	_pantalla_muerte = MUERTE.instantiate() as CanvasLayer
	_pantalla_muerte.configurar(escena_inicio)
	add_child(_pantalla_muerte)

	get_tree().paused = true


func _bloquear_jugador() -> void:
	jugador.velocity = Vector2.ZERO
	jugador.set_physics_process(false)
	jugador.set_process(false)
	jugador.set_process_input(false)
	jugador.set_process_unhandled_input(false)

	for nodo: Node in jugador.find_children(
		"*", "AnimatedSprite2D", true, false
	):
		var sprite: AnimatedSprite2D = nodo as AnimatedSprite2D

		if sprite.sprite_frames == null:
			continue

		var actual: String = str(sprite.animation)
		var reposo: String = actual.replace(
			"Walk", "Idle"
		).replace("walk", "idle")

		if (
			reposo != actual
			and sprite.sprite_frames.has_animation(reposo)
		):
			sprite.play(reposo)

		elif sprite.sprite_frames.has_animation(&"idle"):
			sprite.play(&"idle")

		elif sprite.sprite_frames.has_animation(&"Idle"):
			sprite.play(&"Idle")

		else:
			sprite.pause()


func _detener_diablitos() -> void:
	for diablito: CharacterBody2D in _diablitos:
		if not is_instance_valid(diablito):
			continue

		diablito.set("_puede_moverse", false)
		diablito.call("_detener")

		var agente: NavigationAgent2D = (
			diablito.get("_agente") as NavigationAgent2D
		)

		if is_instance_valid(agente):
			agente.avoidance_enabled = false

		diablito.set_physics_process(false)


func _terminar_captura() -> void:
	estado = Estado.CAPTURADO
	_detener_diablitos()

	if is_instance_valid(diablo_final):
		if is_instance_valid(punto_aparicion_diablo):
			diablo_final.global_position = (
				punto_aparicion_diablo.global_position
			)
		else:
			diablo_final.global_position = (
				jugador.global_position + Vector2(0.0, -72.0)
			)

		diablo_final.show()

		var color_final: Color = diablo_final.modulate
		diablo_final.modulate.a = 0.0

		create_tween().tween_property(
			diablo_final,
			"modulate:a",
			color_final.a,
			0.35
		)

	capturado_sin_morir.emit()


func _preparar_reloj() -> void:
	layer = 50

	fuente = preload(
		"res://pantalla_muerte/fuentes/PyEnigmaPixel.ttf"
	).duplicate() as FontFile

	fuente.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	fuente.hinting = TextServer.HINTING_NONE
	fuente.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	fuente.fixed_size = 8
	fuente.fixed_size_scale_mode = TextServer.FIXED_SIZE_SCALE_INTEGER_ONLY
	fuente.generate_mipmaps = false

	texto.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	texto.bbcode_enabled = true
	texto.scroll_active = false
	texto.mouse_filter = Control.MOUSE_FILTER_IGNORE
	texto.focus_mode = Control.FOCUS_NONE
	texto.vertical_alignment = VERTICAL_ALIGNMENT_CENTER

	texto.add_theme_font_override("normal_font", fuente)
	texto.add_theme_font_size_override("normal_font_size", 16)
	texto.add_theme_color_override(
		"default_color",
		Color("161208")
	)

	var estilo := StyleBoxFlat.new()
	estilo.bg_color = Color("f4e6bb")
	estilo.border_color = Color("b49365")
	estilo.set_border_width_all(1)

	estilo.content_margin_left = 6.0
	estilo.content_margin_right = 6.0
	estilo.content_margin_top = 4.0
	estilo.content_margin_bottom = 4.0

	estilo.shadow_color = Color("3b280c")
	estilo.shadow_size = 1
	estilo.shadow_offset = Vector2(1, 1)
	estilo.anti_aliasing = false

	texto.add_theme_stylebox_override("normal", estilo)

	contador.one_shot = true
	contador.autostart = false
	contador.process_callback = Timer.TIMER_PROCESS_PHYSICS
	contador.process_physics_priority = -10
	contador.timeout.connect(_empezar_captura_final)

	get_viewport().size_changed.connect(_adaptar_reloj)
	_adaptar_reloj()


func _actualizar_tiempo(segundos: float) -> void:
	var total: int = maxi(0, ceili(segundos))
	var reloj: String = "%02d:%02d" % [total / 60, total % 60]

	var color_reloj: String = (
		"#902b20" if total > 0 and total <= 10 else "#161208"
	)

	var contenido: String = (
		"[center][font_size=16]%s[/font_size]"
		+ "\n[font_size=24][color=%s]%s[/color][/font_size][/center]"
	) % [_mensaje, color_reloj, reloj]

	if texto.text != contenido:
		texto.text = contenido


func _mostrar_captura_final() -> void:
	_mensaje = "SOBREVIVISTE"
	_actualizar_tiempo(0.0)


func _mostrar_atrapado() -> void:
	_mensaje = "ATRAPADO"
	_actualizar_tiempo(0.0)


func _adaptar_reloj() -> void:
	var pantalla: Vector2 = get_viewport().get_visible_rect().size

	var factor: float = maxf(
		0.2,
		minf(pantalla.x / 1152.0, pantalla.y / 648.0)
	)

	texto.set_anchors_preset(Control.PRESET_CENTER_TOP)
	texto.pivot_offset = Vector2(78.0, 0.0)
	texto.scale = Vector2.ONE * factor

	texto.offset_left = -78.0
	texto.offset_right = 78.0
	texto.offset_top = roundf(10.0 * factor)
	texto.offset_bottom = texto.offset_top + 72.0
