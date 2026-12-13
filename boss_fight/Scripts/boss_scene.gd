extends Control

signal Fight

# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	pass # Replace with function body.


# Called every frame. 'delta' is the elapsed time since the previous frame.
func _process(delta: float) -> void:
	pass

@onready var buttons = $PanelContainer/hbox
@onready var big_panel = $Panel
@onready var fight_panel = $Panel2

# FIGHT
func _on_button_pressed() -> void:
	# await get_tree().create_timer(0.1).timeout # WAIT 2 SECONDS
	buttons.visible = false
	big_panel.visible = false
	
	# await get_tree().create_timer(0.1).timeout # WAIT 2 SECONDS
	fight_panel.visible = true
	
	Fight.emit()
