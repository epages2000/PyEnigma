extends Sprite2D

signal exited_scene

@export var duracion_fade := 0.15
@export_file("*.tscn") var escena_destino: String = "res://exterior.tscn"
@export var marker_destino: String = "SpawnExterior"
@export var activar_historia_al_salir: bool = false

var jugador_encima := false


func _ready() -> void:
	var area := Area2D.new()
	area.collision_mask = 0xFFFFFFFF

	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	var tam: Vector2 = texture.get_size() if texture else Vector2(16, 16)

	rect.size = tam + Vector2(8, 8)
	shape.shape = rect
	shape.position = offset + (Vector2.ZERO if centered else tam / 2.0)

	area.add_child(shape)
	add_child(area)
	area.body_entered.connect(_on_body_entered)
	area.body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_encima = true


func _on_body_exited(body: Node2D) -> void:
	if body.is_in_group("jugador"):
		jugador_encima = false


func _process(_delta: float) -> void:
	if jugador_encima and not Transicion.en_transicion and Input.is_action_pressed("ui_down"):
		var ladrillo_robado: bool = (
			get_tree().root.get_meta("ladrillo_obtenido", false)
			or get_tree().get_meta("ladrillo_obtenido", false)
		)

		if activar_historia_al_salir and ladrillo_robado and not get_tree().get_meta("cantuna_salida_historia_vista", false):
			get_tree().set_meta("cantuna_salida_historia_pendiente", true)

		exited_scene.emit()
		Transicion.regresar(escena_destino, marker_destino, duracion_fade)
