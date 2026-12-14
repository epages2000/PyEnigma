class_name AttackRound
extends Resource
## Un turno de la pelea = una combinación de pasos (oleadas) que se ejecutan en orden.
## El turno 1 se usa tras el primer clic en un botón, el 2 tras el segundo, etc.

@export var steps: Array[AttackStep] = []
