extends Node2D

var failures := 0
var game: Node

func _ready() -> void:
    var packed_scene: PackedScene = load("res://scenes/original_fish_arena.tscn") as PackedScene
    game = packed_scene.instantiate()
    add_child(game)
    await get_tree().process_frame

    _expect(bool(game.get("in_lobby")), "Game harus dimulai dari lobby")
    game.call("_start_game")
    _expect(not bool(game.get("in_lobby")), "Tombol mulai harus masuk ke arena")

    var coins_before_shot := int(game.get("coins"))
    game.call("_fire_at", Vector2(640.0, 260.0))
    _expect(int(game.get("coins")) == coins_before_shot - 100, "Tembakan harus mengurangi 100 koin")
    var bullets_after_shot: Array = game.get("bullets")
    _expect(not bullets_after_shot.is_empty(), "Tembakan pemain harus menghasilkan peluru")

    game.set("shot_cooldown", 0.0)
    game.call("_select_cannon_at", Vector2(250.0, 650.0))
    var unlocks: Array = game.get("cannon_unlocked")
    _expect(bool(unlocks[2]), "Meriam level 3 harus bisa dibeli dengan saldo cukup")
    _expect(int(game.get("cannon_level")) == 2, "Meriam yang dibeli harus langsung dipilih")

    var coins_before_catch := int(game.get("coins"))
    var test_fish: Array[Dictionary] = [{
        "pos": Vector2(400.0, 300.0),
        "vel": Vector2(80.0, 0.0),
        "kind": 0,
        "rare": false,
        "boss": false,
        "hp": 1,
        "max_hp": 1,
        "phase": 0.0
    }]
    game.set("fish", test_fish)
    game.call("_damage_fish", 0, false, Vector2(400.0, 300.0))
    _expect(int(game.get("coins")) == coins_before_catch + 500, "Menangkap ikan biasa harus memberi 500 koin")
    _expect(int(game.get("score")) == 500, "Skor pemain harus bertambah saat ikan tertangkap")

    var previous_round := int(game.get("round_number"))
    game.call("_start_next_round")
    _expect(int(game.get("round_number")) == previous_round + 1, "Ronde harus bertambah")
    _expect(float(game.get("round_time_left")) == 60.0, "Timer ronde baru harus kembali ke 60 detik")

    game.set("score", 100)
    game.set("bot_score", 50)
    game.call("_finish_match")
    _expect(bool(game.get("match_finished")), "Pertandingan harus masuk status selesai")
    _expect(str(game.get("match_result")) == "KEMENANGAN!", "Hasil harus menyatakan pemain menang")

    game.call("_restart_match")
    _expect(not bool(game.get("match_finished")), "Main lagi harus membuka pertandingan baru")
    _expect(int(game.get("score")) == 0 and int(game.get("bot_score")) == 0, "Skor harus direset saat main lagi")
    _expect(int(game.get("round_number")) == 1, "Pertandingan baru harus dimulai dari ronde pertama")

    game.set("coins", 0)
    game.set("shot_cooldown", 0.0)
    var bullets_before_empty_shot: Array = game.get("bullets")
    var bullet_count_before_empty_shot := bullets_before_empty_shot.size()
    game.call("_fire_at", Vector2(640.0, 260.0))
    _expect(int(game.get("coins")) == 0, "Saldo tidak boleh menjadi negatif saat koin habis")
    var bullets_after_empty_shot: Array = game.get("bullets")
    _expect(bullets_after_empty_shot.size() == bullet_count_before_empty_shot, "Pemain tidak boleh menembak jika koin tidak cukup")

    game.set("coins", 123456)
    game.call("_save_progress")
    var saved_progress := ConfigFile.new()
    var save_error := saved_progress.load("user://royalplay_progress.cfg")
    _expect(save_error == OK, "Progres harus tersimpan ke file lokal")
    _expect(int(saved_progress.get_value("progress", "coins", -1)) == 123456, "Saldo tersimpan harus sama dengan saldo permainan")
    var saved_unlocks = saved_progress.get_value("progress", "cannon_unlocked", [])
    _expect(saved_unlocks is Array and bool(saved_unlocks[2]), "Status meriam yang dibeli harus tersimpan")

    game.call("_return_to_lobby")
    _expect(bool(game.get("in_lobby")), "Menu utama harus kembali ke lobby")
    _expect(not bool(game.get("match_finished")), "Kembali ke lobby harus membersihkan status hasil pertandingan")

    if failures > 0:
        push_error("ROYALPLAY GAMEPLAY TEST: %d pemeriksaan gagal" % failures)
        get_tree().quit(1)
    else:
        print("ROYALPLAY GAMEPLAY TEST: semua pemeriksaan berhasil")
        get_tree().quit(0)

func _expect(condition: bool, message: String) -> void:
    if not condition:
        failures += 1
        push_error("GAMEPLAY TEST FAILED: " + message)
