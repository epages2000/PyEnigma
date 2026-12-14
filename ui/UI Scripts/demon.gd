extends CharacterBody2D

const QUEST_THEME := preload("res://ui/quest/quest_theme.tres")

@export var text: PackedScene = preload("res://ui/Scenes/Dialogue/demon_dialog.tscn")
@export var npc_name: String = "Diablo"
@export var dialog_text: String = "Tienes un problema con el tiempo, Cantuña"
@export var answer_text: String = "Quién eres?"
@export var Contrato_: CanvasLayer
@export var Presionar_: CanvasLayer

var canvas := CanvasLayer.new()
var text_obj: Control
var accepted := false
var fixed := false
var count: int = 1

signal finish


func _ready() -> void:
	canvas.layer = 10
	text_obj = text.instantiate()
	canvas.add_child(text_obj)
	text_obj.op1.connect(answers)


func _on_area_2d_body_entered(body: Node2D) -> void:
	if not visible or not (body is CharacterBody2D) or body == self or accepted or fixed:
		return

	if canvas.get_parent() == null:
		if Presionar_ != null:
			Presionar_.hide()

		add_child(canvas)
		# Call open() AFTER add_child(canvas) so @onready nodes (%Speaker, %Text, %Button1) are ready
		text_obj.open(npc_name, dialog_text, answer_text)


func answers() -> void:
	match count:
		1:
			fixed = true
			dialog_text = "Alguien capaz de terminar esta obra antes del amanecer"
			answer_text = "¿Con cuántos trabajadores?"
		2:
			dialog_text = "Los suficientes."
			answer_text = "¿Y cuál sería el precio?"
		3:
			dialog_text = "Tu alma"
			answer_text = "Quieres una vida entera por una noche de trabajo."
		4:
			dialog_text = "Una noche que puede ahorrarte la ruina. Lee"
			answer_text = "..."
		5:
			dialog_text = "¿Qué dices?"
			answer_text = "¿Todas las piedras?"
		6:
			dialog_text = "Todas. Hasta la última"
			answer_text = "Entonces cumple tu parte"
		7:
			accepted = true
			canvas.queue_free()
			return
	count += 1
	text_obj.open(npc_name, dialog_text, answer_text)

	if count == 4:
		await get_tree().create_timer(3.5).timeout
		if Contrato_ != null:
			Contrato_.show()
