extends CharacterBody2D

@export var text: PackedScene
@export var quest: PackedScene

var canvas = CanvasLayer.new()
@onready var text_obj = text.instantiate()
@onready var quest_obj = quest.instantiate()

var count: int = 0
var accepted = false

func _on_area_2d_body_entered(body: CharacterBody2D) -> void:
	if accepted == false:
		count += 1
		if count > 1:
			canvas.layer = 10
			add_child(canvas)
			
			canvas.add_child(text_obj)
			
			text_obj.op1.connect(Accepted)
			text_obj.op2.connect(Repeat)

func Accepted() -> void:
	accepted = true
	
	canvas.remove_child(text_obj)
	canvas.add_child(quest_obj)

func Repeat() -> void:
	remove_child(canvas)
