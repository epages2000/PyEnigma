extends CanvasLayer

@export var jugador: CharacterBody2D
@export var punto_presentacion: float = 1280.0

@onready var texto: Label = $Texto

var presentado: bool = false


func _ready() -> void:
	layer = 20
	_buscar_jugador()

	texto.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	texto.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	texto.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	texto.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	texto.mouse_filter = Control.MOUSE_FILTER_IGNORE

	texto.add_theme_color_override("font_color", Color.WHITE)
	texto.add_theme_color_override("font_outline_color", Color.BLACK)
	texto.add_theme_constant_override("outline_size", 4)

	texto.text = ""
	texto.modulate.a = 0.0

	if not is_instance_valid(jugador):
		push_warning("Asigna el personaje en el campo Jugador del Inspector.")
		set_process(false)


func _buscar_jugador() -> void:
	if is_instance_valid(jugador):
		return

	var nivel: Node = get_tree().current_scene

	if nivel == null:
		nivel = get_parent()

	if nivel == null:
		return

	for nombre in ["Jugador", "Cantuna", "Cantuña"]:
		var candidato: Node = nivel.find_child(nombre, true, false)

		if candidato is CharacterBody2D:
			jugador = candidato as CharacterBody2D
			return


func _process(_delta: float) -> void:
	if presentado or not is_instance_valid(jugador):
		return

	if jugador.position.x >= punto_presentacion and jugador.velocity.x > 0.0:
		presentado = true
		_mostrar_presentacion()


func _mostrar_presentacion() -> void:
	await _mostrar_texto("Py Enigma presenta...", 24, 1.8)

	await get_tree().create_timer(0.3).timeout

	await _mostrar_texto("Atrapados en la leyenda", 40, 3.0)

	texto.text = ""


func _mostrar_texto(
	mensaje: String,
	tamano: int,
	duracion: float
) -> void:
	texto.text = mensaje
	texto.add_theme_font_size_override("font_size", tamano)
	texto.modulate.a = 0.0

	var tween: Tween = create_tween()
	tween.tween_property(texto, "modulate:a", 1.0, 0.5)
	tween.tween_interval(duracion)
	tween.tween_property(texto, "modulate:a", 0.0, 0.5)

	await tween.finished
