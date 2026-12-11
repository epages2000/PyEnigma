extends CharacterBody2D

const QUEST_THEME := preload("res://ui/quest/quest_theme.tres")

@export var text: PackedScene   # arrastra aquí res://ui/quest/quest_dialog.tscn
@export var quest: PackedScene
@export var npc_name: String = "Maestro constructor"
@export_multiline var dialog_text: String = "Necesito un constructor para la Iglesia de San Francisco! El más hábil de los trabajadores!\nSólo por recomendación del dueño del taller te permitiré intentarlo..."
@export var accept_text: String = "Acepto el trabajo!"

var canvas := CanvasLayer.new()
var text_obj    # sin tipo a propósito: tiene las señales op1/op2
var quest_obj
var accepted := false


func _ready() -> void:
	canvas.layer = 10

	text_obj = text.instantiate()
	text_obj.set("speaker_name", npc_name)
	text_obj.set("message", dialog_text)
	text_obj.set("accept_text", accept_text)

	quest_obj = quest.instantiate()
	if quest_obj is Control:
		quest_obj.theme = QUEST_THEME   # la UI de misión usa el mismo tema

	canvas.add_child(text_obj)

	# Conectamos las señales UNA sola vez al iniciar
	text_obj.op1.connect(Accepted)
	text_obj.op2.connect(Repeat)


func _on_area_2d_body_entered(body: Node2D) -> void:
	if body == self or accepted:
		return
	# Solo añade el canvas si no aceptó la misión y si no está ya en pantalla
	
	if canvas.get_parent() == null:
		add_child(canvas)


func Accepted() -> void:
	accepted = true
	canvas.remove_child(text_obj)
	canvas.add_child(quest_obj)


func Repeat() -> void:
	if canvas.get_parent() != null:
		remove_child(canvas)
