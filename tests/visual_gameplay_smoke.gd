extends Node2D

func _ready() -> void:
    var packed_scene: PackedScene = load("res://scenes/original_fish_arena.tscn") as PackedScene
    var game_scene: Node = packed_scene.instantiate()
    add_child(game_scene)
    await get_tree().process_frame
    game_scene.call("_start_game")
    await get_tree().create_timer(1.0).timeout
    var frame := get_viewport().get_texture().get_image()
    var result := frame.save_png("/tmp/royalplay-gameplay.png")
    if result != OK:
        push_error("Gagal menyimpan screenshot gameplay: %s" % error_string(result))
        get_tree().quit(1)
        return
    get_tree().quit(0)
