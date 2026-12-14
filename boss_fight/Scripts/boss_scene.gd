extends Control

signal Fight

@onready var hp_row = $PanelContainer/VBoxContainer/HBoxContainer
@onready var attacks = $Panel2/attacks
@onready var heart = $Heart
@export var anim_diablo: AnimatedSprite2D
@export var diablo_sprite: Sprite2D
var new_texture = preload("res://boss_fight/diablo_textures/pose3_agachado.png")
var new_texture2 = preload("res://boss_fight/diablo_textures/pose2_ataque.png")
@export var huma: AnimatedSprite2D

@onready var big: PanelContainer = $PanelContainer

@onready var buttons = $PanelContainer/VBoxContainer/hbox
@onready var big_panel = $Panel
@onready var fight_panel = $Panel2
@onready var final: CanvasLayer = $CanvasLayer
@onready var final_text: Label = $CanvasLayer/Panel/VBoxContainer/HBoxContainer/mess


@export var chat1: Label
@export var chat2: Label

var finished: bool = false
var etapa2: bool = false
var talking: bool = false
var endgame: bool = false
var lost_game: bool = false

var count: int = 0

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
	if lost_game == true:
			finished = false
			endgame = true
	if finished == true:
		
		finished = false
		count += 1
		big_panel.visible = true
		heart.visible = false
		fight_panel.visible = false
		
		talking = true
		if count == 1:
			chat1.text = "
			  - TE ATREVES A DESAFIARME!!!!!"
			chat2.text = ""
			await get_tree().create_timer(1.5).timeout
			
			chat2.text = "  - PAGARÁS POR ESO!"
			
			await get_tree().create_timer(4).timeout
		elif count == 2:
			etapa2 = true
			chat1.text = "
			  - NUNCA VAS A PODER GANARME!!"
			chat2.text = ""
			await get_tree().create_timer(1.5).timeout
			
			chat2.text = "  - CREES QUE UN SIMPLE HUMANO ME PUEDE DERRORTAR?!!"
			await get_tree().create_timer(4).timeout
		elif count == 3:
			chat1.text = "
			  - ..."
			chat2.text = ""
			await get_tree().create_timer(1.5).timeout
			
			chat2.text = "  - Vas a seguirlo intentando? Me sorprendes, Humano."
			await get_tree().create_timer(4).timeout
		elif count == 3:
			chat1.text = "
			  - ..."
			chat2.text = ""
			await get_tree().create_timer(1.5).timeout
			
			chat2.text = "  - Vas a seguirlo intentando? Me sorprendes, Humano."
			await get_tree().create_timer(4).timeout
		elif count == 4:
			huma.visible = true
			diablo_sprite.texture = new_texture2
			chat1.text = "
			  - DIABLO HUMA?! QUÉ HACES AQUÍ?"
			chat2.text = ""
			await get_tree().create_timer(1.5).timeout
			
			chat2.text = "  - VINE A DETENERTE!, NO TE LLEVARÁS SU ALMA SI NO CUMPLISTE
			EL CONTRATO"
			await get_tree().create_timer(4).timeout
			endgame = true
		talking = false
	if endgame == true:
		heart.visible = false
		big.visible = false
		big_panel.visible = false
		fight_panel.visible = false
		diablo_sprite.visible = false
		
		final.visible = true
		await get_tree().create_timer(1.5).timeout
		
		if lost_game == true:
			final_text.text = "A PESAR DE TÚ VALENTÍA, EL DIABLO HA SIDO MÁS ASTUTO Y TE HA CAPTURADO A TIEMPO"
		
		final_text.visible = true
		
# FIGHT
func _on_button_pressed() -> void:   # FIGHT		
		if lost_game == true:
			return
	
		_start_turn()
		if etapa2 == false:
			anim_diablo.play("attack1")
		else:
			diablo_sprite.texture = new_texture
			anim_diablo.play("attack1")


func _on_button_2_pressed() -> void:
		if lost_game == true:
			return
		
		_start_turn()
		if etapa2 == false:
			anim_diablo.play("attack1")
		else:
			diablo_sprite.texture = new_texture
			anim_diablo.play("attack1")


func _on_button_3_pressed() -> void:
		if lost_game == true:
			return
		
		_start_turn()
		if etapa2 == false:
			anim_diablo.play("attack1")
		else:
			diablo_sprite.texture = new_texture
			anim_diablo.play("attack1")


func _on_attacks_attack_finished() -> void:
	finished = true


func _on_h_box_container_died() -> void:
	lost_game = true
