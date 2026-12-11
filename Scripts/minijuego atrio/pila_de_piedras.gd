extends Area2D
@export var piedra_cargada: Sprite2D
var jugador_cerca: bool = false
@export var colision_bloque: CollisionShape2D
@export var hueco: Area2D
var cerca_del_hueco: bool = false
var hueco_construido: bool = false

func _ready() -> void:
	body_entered.connect(_cuando_entra)
	body_exited.connect(_cuando_sale)
	piedra_cargada.hide()



func _cuando_entra(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		jugador_cerca = true
		# print("Cantuña está cerca de las piedras")


func _cuando_sale(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		jugador_cerca = false
		# print("Cantuña se alejó de las piedras")
		
var tiene_piedra: bool = false

func _input(event: InputEvent) -> void:
	if event is InputEventKey:
		if event.pressed and not event.echo and event.keycode == KEY_E:
			if tiene_piedra:
				colocar_piedra()
			elif jugador_cerca:
				tiene_piedra = true
				piedra_cargada.show()
				# print("Recogiste una piedra")
			else:
				# print("Acércate a la pila de piedras")
				pass



func _entra_al_hueco(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		cerca_del_hueco = true
		# print("Cantuña está cerca del hueco")


func _sale_del_hueco(cuerpo: Node2D) -> void:
	if cuerpo.name == "Cantuna":
		cerca_del_hueco = false
		# print("Cantuña se alejó del hueco")
		

var count = 0
@export var Presionar_: CanvasLayer
@export var Contrato_: CanvasLayer


func colocar_piedra() -> void:
	var jugador: Node2D = piedra_cargada.get_parent() as Node2D
	var elegido: HuecoConstruible = null
	var distancia_menor: float = INF
	
	for nodo in get_tree().get_nodes_in_group("huecos"):
		var candidato: HuecoConstruible = nodo as HuecoConstruible

		if candidato != null and candidato.puede_construir(jugador):
			var distancia: float = jugador.global_position.distance_to(candidato.global_position)

			if distancia < distancia_menor:
				distancia_menor = distancia
				elegido = candidato
				count += 1
				print(Presionar_,Contrato_)
				if count == 1:
					Presionar_.visible = false
					Contrato_.visible = true

	if elegido == null:
		# print("Acércate a un hueco vacío")
		return

	elegido.construir()
	tiene_piedra = false
	piedra_cargada.hide()
	# print("Colocaste la piedra en: ", elegido.name)
	
