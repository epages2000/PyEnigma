extends CanvasLayer

signal terminada

@export var imagenes: Array[Texture2D] = []
@export var segundos_antes_de_imagenes: float = 3.0
@export var segundos_por_imagen: float = 3.0
@export var indice_pantalla_negra: int = -1
@export var segundos_pantalla_negra: float = 1.2
@export var duracion_fundido: float = 0.35

@export_file("*.tscn") var escena_persecucion: String = "res://boss_fight/boss_ui.tscn"
@export var marker_persecucion: String = "InicioPersecucion"
@export var teletransportar_al_terminar: bool = true

var reproduciendo: bool = false
var pantalla: Control
var imagen: TextureRect
var salida: Area2D
var jugador_en_salida: bool = false
var salida_armada: bool = false
var cambiando: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	layer = 90

	pantalla = Control.new()
	add_child(pantalla)
	pantalla.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	var fondo := ColorRect.new()
	fondo.color = Color.BLACK
	fondo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pantalla.add_child(fondo)
	fondo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	imagen = TextureRect.new()
	imagen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	imagen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	imagen.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	imagen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pantalla.add_child(imagen)
	imagen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	pantalla.hide()
	preparar_regreso.call_deferred()


func preparar_regreso() -> void:
	crear_salida()

	if get_tree().get_meta("cantuna_salida_historia_vista", false):
		habilitar_salida()
		return

	var ladrillo_robado: bool = (
		get_tree().root.get_meta("ladrillo_obtenido", false)
		or get_tree().get_meta("ladrillo_obtenido", false)
	)
	var pendiente: bool = get_tree().get_meta("cantuna_salida_historia_pendiente", false)

	if not pendiente and not ladrillo_robado:
		return

	while Transicion.en_transicion:
		await get_tree().process_frame

	await get_tree().create_timer(segundos_antes_de_imagenes, false).timeout
	await reproducir()


func reproducir() -> void:
	if reproduciendo:
		return

	if imagenes.is_empty() or imagenes.has(null):
		push_error("Asigna las imágenes sin espacios vacíos en HistoriaSalida > Imagenes.")
		return

	reproduciendo = true
	get_tree().set_meta("cantuna_salida_historia_pendiente", false)

	var pausa_anterior: bool = get_tree().paused
	get_tree().paused = true
	pantalla.show()

	for indice in range(imagenes.size()):
		imagen.texture = imagenes[indice]
		imagen.modulate.a = 0.0

		await fundir(1.0)

		var segundos: float = segundos_por_imagen
		if indice == indice_pantalla_negra:
			segundos = segundos_pantalla_negra

		await get_tree().create_timer(maxf(segundos, 0.01), true).timeout
		await fundir(0.0)

	pantalla.hide()
	imagen.texture = null

	get_tree().set_meta("cantuna_salida_historia_vista", true)
	get_tree().paused = pausa_anterior
	reproduciendo = false

	terminada.emit()

	if teletransportar_al_terminar:
		ir_a_persecucion.call_deferred()
	else:
		habilitar_salida()


func fundir(opacidad: float) -> void:
	if duracion_fundido <= 0.0:
		imagen.modulate.a = opacidad
		return

	var tween := create_tween()
	tween.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tween.tween_property(imagen, "modulate:a", opacidad, duracion_fundido)
	await tween.finished


func crear_salida() -> bool:
	salida = get_parent().get_node_or_null("SalidaPersecucion") as Area2D

	if salida == null:
		return false

	salida.collision_layer = 0
	salida.collision_mask = 0xFFFFFFFF
	salida.hide()
	salida.set_deferred("monitoring", false)

	if not salida.body_entered.is_connected(al_entrar_salida):
		salida.body_entered.connect(al_entrar_salida)
	if not salida.body_exited.is_connected(al_salir_salida):
		salida.body_exited.connect(al_salir_salida)
	return true


func habilitar_salida() -> void:
	if salida == null:
		return
	salida.show()
	salida.set_deferred("monitoring", true)
	salida_armada = not jugador_en_salida


func al_entrar_salida(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_en_salida = true

		if salida.visible and salida_armada and not cambiando:
			ir_a_persecucion.call_deferred()


func al_salir_salida(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_en_salida = false
		salida_armada = true


func ir_a_persecucion() -> void:
	if cambiando or reproduciendo:
		return

	if not ResourceLoader.exists(escena_persecucion):
		push_error("Asigna Persecucion.tscn en Escena persecucion.")
		return

	cambiando = true
	Transicion.cambiar_escena(
		escena_persecucion,
		marker_persecucion,
		0.3
	)


func _input(_evento: InputEvent) -> void:
	if reproduciendo:
		get_viewport().set_input_as_handled()
