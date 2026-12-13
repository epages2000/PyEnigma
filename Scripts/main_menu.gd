extends Control


# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	RenderingServer.set_default_clear_color(Color.BLACK)

func _on_button_pressed() -> void:
	get_tree().change_scene_to_file("res://introduccion.tscn")
