extends CharacterBody2D

@export var text: PackedScene
@export var quest: PackedScene

var canvas := CanvasLayer.new()
@onready var text_obj = text.instantiate()
@onready var quest_obj = quest.instantiate()

var accepted := false

func _ready() -> void:
	canvas.layer = 10
	canvas.add_child(text_obj)
	
	# Conectamos las señales UNA sola vez al iniciar
	text_obj.op1.connect(Accepted)
	text_obj.op2.connect(Repeat)

func _on_area_2d_body_entered(body: Node2D) -> void:
	if body == self:
		return
	
	if not accepted and canvas.get_parent() == null:
		add_child(canvas)
	
	# Solo añade el canvas si no aceptó la misión y si el canvas no está ya en pantalla
	if not accepted and canvas.get_parent() == null:
		add_child(canvas)

func Accepted() -> void:
	accepted = true
	canvas.remove_child(text_obj)
	canvas.add_child(quest_obj)

func Repeat() -> void:
	if canvas.get_parent() != null:
		remove_child(canvas)
