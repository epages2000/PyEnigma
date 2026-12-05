extends Area2D
## Un lugar donde se puede colocar exactamente una piedra.

signal pieza_colocada

@export_enum("Muro horizontal", "Muro vertical", "Escalón") var tipo_pieza: int = 0

const ATLAS: Texture2D = preload("res://construccion_cantuna/piezas.png")

var construido: bool = false

@onready var marca: Sprite2D = $Marca
@onready var piedra: Sprite2D = $Piedra
@onready var solido: StaticBody2D = $Solido
@onready var forma_solida: CollisionShape2D = $Solido/CollisionShape2D


func _ready() -> void:
	# Cada punto obtiene su propia forma: cambiar uno no cambia los demás.
	var rectangulo := RectangleShape2D.new()
	var imagen := AtlasTexture.new()
	imagen.atlas = ATLAS
	match tipo_pieza:
		1:
			imagen.region = Rect2(224, 192, 32, 32)
			rectangulo.size = Vector2(16, 32)
			forma_solida.position = Vector2.ZERO
		2:
			imagen.region = Rect2(192, 224, 32, 32)
			rectangulo.size = Vector2(32, 12)
			# Los escalones son caminables: su dibujo no bloquea al personaje.
			solido.collision_layer = 0
		_:
			imagen.region = Rect2(192, 192, 32, 32)
			rectangulo.size = Vector2(32, 23)
			forma_solida.position = Vector2(0, 3.5)
	piedra.texture = imagen
	forma_solida.shape = rectangulo
	forma_solida.disabled = true
	piedra.hide()
	marca.show()


func esta_cerca(jugador: PhysicsBody2D) -> bool:
	return not construido and overlaps_body(jugador)


func jugador_ocupa_el_hueco(jugador: PhysicsBody2D) -> bool:
	# Evita crear un muro encima del personaje y dejarlo atrapado.
	if tipo_pieza == 2:
		return false
	var consulta := PhysicsShapeQueryParameters2D.new()
	consulta.shape = forma_solida.shape
	consulta.transform = forma_solida.global_transform
	consulta.collision_mask = jugador.collision_layer
	consulta.exclude = [solido.get_rid()]
	var resultados := get_world_2d().direct_space_state.intersect_shape(consulta)
	for resultado in resultados:
		if resultado.get("collider") == jugador:
			return true
	return false


func resaltar(activar: bool) -> void:
	marca.modulate = Color(1, 1, 1, 1) if activar else Color(1, 1, 1, 0.55)


func construir() -> bool:
	if construido:
		return false
	construido = true
	marca.hide()
	piedra.show()
	if tipo_pieza != 2:
		forma_solida.set_deferred("disabled", false)
	pieza_colocada.emit()
	return true
