extends Node3D

@onready var fish_model: MeshInstance3D = $FishModel
var elapsed := 0.0
var base_y := 0.0

func _ready() -> void:
    base_y = fish_model.position.y

func _process(delta: float) -> void:
    elapsed += delta
    fish_model.position.y = base_y + sin(elapsed * 1.4) * 0.055
    fish_model.rotation_degrees.y = 90.0 + sin(elapsed * 0.65) * 5.0
    fish_model.rotation_degrees.z = sin(elapsed * 0.9) * 2.0
