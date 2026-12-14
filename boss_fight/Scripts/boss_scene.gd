extends Control

signal Fight

@onready var hp_row = $PanelContainer/VBoxContainer/HBoxContainer
@onready var attacks = $Panel2/attacks
@onready var heart = $Heart
@export var anim_diablo: AnimatedSprite2D

@export var chat1: Label
@export var chat2: Label

var finished: bool = true

# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	hp_row.set_stats(92, 92)
	attacks.player_hit.connect(hp_row.take_damage)
	hp_row.died.connect(attacks.stop_attack)

func _start_turn() -> void:
	finished = false
	big_panel.visible = false
	heart.visible = true
	fight_panel.visible = true
	Fight.emit()
	attacks.start_next_round()

func recibir_dano(n: int) -> void:
	hp_row.take_damage(n)

# Called every frame. 'delta' is the elapsed time since the previous frame.
func _process(delta: float) -> void:
	pass

@onready var buttons = $PanelContainer/VBoxContainer/hbox
@onready var big_panel = $Panel
@onready var fight_panel = $Panel2

# FIGHT
func _on_button_pressed() -> void:   # FIGHT
	big_panel.visible = true
	heart.visible = false
	fight_panel.visible = false
	
	chat1.text = "
	  - TE ATREVES A DESAFIARME!!!!!"
	chat2.text = ""
	await get_tree().create_timer(1.5).timeout
	
	chat2.text = "  - PAGARÁS POR ESO!"
	
	await get_tree().create_timer(5).timeout
	
	_start_turn()
	anim_diablo.play("attack1")


func _on_button_2_pressed() -> void:
	_start_turn()
	anim_diablo.play("attack1")

func _on_button_3_pressed() -> void:
	_start_turn()
	anim_diablo.play("attack1")


func _on_attacks_attack_finished() -> void:
	finished = true
