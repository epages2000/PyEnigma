extends Node

var rect_fade: ColorRect
var en_transicion := false

var escena_regreso: String = ""
var marcador_regreso: String = ""

func _ready() -> void:
	var canvas := CanvasLayer.new()
	canvas.layer = 100
	add_child(canvas)

	rect_fade = ColorRect.new()
	rect_fade.color = Color.BLACK
	rect_fade.modulate.a = 0.0
	rect_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	canvas.add_child(rect_fade)

# Para puertas que comparten interior (recuerda por cuál puerta entraste)
func entrar_y_recordar(ruta_interior: String, marker_interior: String, marker_salida: String, duracion: float = 0.15) -> void:
	if en_transicion:
		return
	var origen := get_tree().current_scene.scene_file_path if get_tree().current_scene else ""
	_ejecutar_transicion(ruta_interior, marker_interior, duracion, origen, marker_salida)

# Para puertas con interior único (no guarda regreso)
func cambiar_escena(ruta_escena: String, nombre_marcador: String = "", duracion: float = 0.15) -> void:
	if en_transicion:
		return
	_ejecutar_transicion(ruta_escena, nombre_marcador, duracion, "", "")

# Para alfombras: vuelve a la puerta recordada o usa el destino fijo de su Inspector
func regresar(escena_fija: String, marker_fijo: String, duracion: float = 0.15) -> void:
	if en_transicion:
		return
	var ruta := escena_regreso if escena_regreso != "" else escena_fija
	var marker := marcador_regreso if marcador_regreso != "" else marker_fijo
	_ejecutar_transicion(ruta, marker, duracion, "", "")

func _ejecutar_transicion(ruta_escena: String, nombre_marcador: String, duracion: float, guardar_escena: String, guardar_marker: String) -> void:
	if ruta_escena == "":
		return
	en_transicion = true
	print("Iniciando transición hacia: ", ruta_escena)

	# 1. Oscurecer pantalla
	var t_out := create_tween()
	t_out.tween_property(rect_fade, "modulate:a", 1.0, duracion)
	await t_out.finished

	escena_regreso = guardar_escena
	marcador_regreso = guardar_marker

	# 2. Cambiar de escena y esperar a que cargue
	var error := get_tree().change_scene_to_file(ruta_escena)
	if error != OK:
		push_error("Transicion: No se pudo abrir " + ruta_escena)
		rect_fade.modulate.a = 0.0
		en_transicion = false
		return

	while get_tree().current_scene == null:
		await get_tree().process_frame
	await get_tree().process_frame

	# 3. Ubicar al jugador en el Marker2D
	if nombre_marcador != "":
		var escena := get_tree().current_scene
		var marker := escena.find_child(nombre_marcador, true, false) as Node2D
		var jugador := get_tree().get_first_node_in_group("jugador") as Node2D

		if marker and jugador:
			jugador.global_position = marker.global_position
			var cam := jugador.find_child("Camera2D", true, false) as Camera2D
			if cam:
				cam.reset_smoothing()
		elif not marker:
			push_warning("Transicion: No existe el marcador '%s' en %s" % [nombre_marcador, ruta_escena])

	# 4. Aclarar pantalla
	var t_in := create_tween()
	t_in.tween_property(rect_fade, "modulate:a", 0.0, duracion)
	await t_in.finished

	en_transicion = false
