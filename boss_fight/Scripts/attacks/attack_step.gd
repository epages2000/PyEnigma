class_name AttackStep
extends Resource
## Un paso de un turno: lanza UNA oleada (un grupo de tridentes) con sus propios tiempos.
## Un turno (AttackRound) es una lista de pasos que se ejecutan en orden.

## Nombre EXACTO del nodo de la oleada dentro de "attacks" (ej. lower_side, upper_left, sides).
@export var wave: String = ""

@export_group("Tiempos")
## Espera antes de lanzar esta oleada.
@export_range(0.0, 10.0, 0.01, "or_greater") var start_delay: float = 0.0
## Tiempo entre el lanzamiento de un tridente y el siguiente DENTRO de la oleada.
@export_range(0.0, 5.0, 0.01, "or_greater") var stagger: float = 0.12
## Aviso antes de salir disparado (aparece y se echa hacia atrás).
@export_range(0.0, 5.0, 0.01, "or_greater") var telegraph_time: float = 0.6
## Tiempo ENTRE OLEADAS: espera antes de pasar al siguiente paso.
@export_range(0.0, 10.0, 0.01, "or_greater") var after_delay: float = 1.0
## true: after_delay cuenta desde que ESTA oleada termina de pasar.
## false: cuenta desde que empieza (la siguiente se superpone: así haces mezclas).
@export var wait_for_end: bool = true

@export_group("Movimiento")
@export_range(50.0, 3000.0, 1.0, "or_greater") var speed: float = 650.0
@export_range(0.0, 3000.0, 1.0, "or_greater") var travel_distance: float = 800.0
## Cuánto se echa hacia atrás durante el aviso.
@export_range(0.0, 100.0, 0.5, "or_greater") var windup_distance: float = 14.0

@export_group("Selección")
## Qué tridentes de la oleada se lanzan (0 = el primer hijo, 1 = el segundo...). Vacío = todos.
@export var trident_indices: Array[int] = []
@export_enum("Normal", "Inverso", "Aleatorio") var order: int = 0

@export_group("Daño")
## -1 = usar el daño general del nodo attacks.
@export var damage: int = -1


## Atajo para crear pasos desde código.
static func make(wave_name: StringName, stagger_time: float = 0.12, after: float = 1.0) -> AttackStep:
	var s := AttackStep.new()
	s.wave = String(wave_name)
	s.stagger = stagger_time
	s.after_delay = after
	return s
