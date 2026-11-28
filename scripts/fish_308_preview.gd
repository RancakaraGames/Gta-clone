extends Node3D

@onready var fish: MeshInstance3D = $Fish308
var elapsed := 0.0
var start_rotation := Vector3.ZERO

func _ready() -> void:
    start_rotation = fish.rotation

func _process(delta: float) -> void:
    elapsed += delta
    fish.position.y = sin(elapsed * 1.1) * 0.06
    fish.rotation.y = start_rotation.y + sin(elapsed * 0.42) * 0.08
    fish.rotation.z = sin(elapsed * 0.7) * 0.025
