extends CanvasLayer

@export var punto_presentacion: float = 1600.0
@export var fuente_titulo: FontFile

@onready var jugador: CharacterBody2D = $"../Jugador"
@onready var texto: Label = $Texto

var presentado: bool = false


func _ready() -> void:
	layer = 20

	texto.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT)
	texto.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	texto.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	texto.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	texto.mouse_filter = Control.MOUSE_FILTER_IGNORE
	texto.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	if fuente_titulo != null:
		var fuente_pixel: FontFile = fuente_titulo.duplicate() as FontFile
		fuente_pixel.antialiasing = TextServer.FONT_ANTIALIASING_NONE
		fuente_pixel.multichannel_signed_distance_field = false
		fuente_pixel.oversampling = 1.0
		fuente_pixel.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
		texto.add_theme_font_override("font", fuente_pixel)

	texto.add_theme_color_override("font_color", Color("#ffc15a"))
	texto.add_theme_color_override("font_outline_color", Color("#3e1c3b"))
	texto.add_theme_color_override("font_shadow_color", Color("#25132f"))
	texto.add_theme_constant_override("outline_size", 1)
	texto.add_theme_constant_override("shadow_offset_x", 1)
	texto.add_theme_constant_override("shadow_offset_y", 2)

	texto.text = ""
	texto.modulate.a = 0.0


func _process(_delta: float) -> void:
	if presentado:
		return

	if jugador.position.x >= punto_presentacion and jugador.velocity.x > 0.0:
		presentado = true
		_mostrar_presentacion()


func _mostrar_presentacion() -> void:
	await _mostrar_texto("Py Enigma presenta...", 16, 2.0, 1.8)

	await get_tree().create_timer(0.3).timeout

	await _mostrar_texto("Atrapados\nen la leyenda", 24, 4.0, 3.0)

	texto.text = ""


func _mostrar_texto(
	mensaje: String,
	tamano: int,
	escala: float,
	duracion: float
) -> void:
	texto.text = mensaje
	texto.add_theme_font_size_override("font_size", tamano)
	texto.scale = Vector2(escala, escala)
	texto.position = Vector2.ZERO
	texto.size = get_viewport().get_visible_rect().size / escala
	texto.modulate.a = 0.0

	var tween: Tween = create_tween()
	tween.tween_property(texto, "modulate:a", 1.0, 0.5)
	tween.tween_interval(duracion)
	tween.tween_property(texto, "modulate:a", 0.0, 0.5)

	await tween.finished
