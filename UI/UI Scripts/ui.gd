extends Control

signal op1
signal op2

func _on_option_1_pressed() -> void:
	op1.emit()

func _on_option_2_pressed() -> void:
	op2.emit()
