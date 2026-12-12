extends CharacterBody2D

const QUEST_THEME := preload("res://ui/quest/quest_theme.tres")

@export var text: PackedScene = preload("res://ui/Scenes/Dialogue/aldeano.tscn")  # arrastra aquí res://ui/quest/quest_dialog.tscn
@export var npc_name: String = "Aldeano"
var list_texts: Array[String] = [
"Hola, espero tengas un buen día!",
"Sabías que hay músicos en el mercado?",
"El día está relajado... No crees?",
"Dicen que el diablo se aparece por la noche... Será verdad?",
"La tortuga de la ESPOL está en el mercado!"
]
var dialog_text: String = list_texts.pick_random()

var list_accept: Array[String] = [
"Gracias !",
" ?! ",
"Tienes razón",
"No le temo al diablo",
"Voy enseguida!"
]
var idx_dialog = list_texts.find(dialog_text)
var accept_text: String = list_accept[idx_dialog]

var canvas := CanvasLayer.new()
var text_obj    # sin tipo a propósito: tiene las señales op1/op2
var accepted := false


func _ready() -> void:
	canvas.layer = 10

	text_obj = text.instantiate()
	text_obj.set("speaker_name", npc_name)
	text_obj.set("message", dialog_text)
	text_obj.set("accept_text", accept_text)

	canvas.add_child(text_obj)

	# Conectamos las señales UNA sola vez al iniciar
	text_obj.op1.connect(Accepted)
	text_obj.op2.connect(Repeat)


func Accepted() -> void:
	accepted = true
	canvas.remove_child(text_obj)


func Repeat() -> void:
	if canvas.get_parent() != null:
		remove_child(canvas)


func _on_area_2d_body_entered(body: Node2D) -> void:
	if not body.is_in_group("jugador") or accepted:
		return

	if canvas.get_parent() == null:
		add_child(canvas)
	# Solo añade el canvas si no aceptó la misión y si no está ya en pantalla
	
	if canvas.get_parent() == null:
		add_child(canvas)
