extends Node2D

# Reconstructed fish arena. Fish are drawn directly by this node so they remain
# visible even if extracted Unity sprite textures fail to import on Android.
const FISH_REWARDS := [500, 300, 800, 600, 250, 450, 350, 700]
const FISH_COLORS := [
    Color(0.98, 0.48, 0.18), Color(0.20, 0.78, 0.92),
    Color(0.96, 0.72, 0.18), Color(0.70, 0.48, 0.96),
    Color(0.30, 0.86, 0.55), Color(0.96, 0.42, 0.58),
    Color(0.35, 0.66, 1.0), Color(0.96, 0.62, 0.25)
]
const FISH_SIZES := [42.0, 36.0, 50.0, 40.0, 34.0, 46.0, 38.0, 48.0]
const FISH_HP := [2, 1, 3, 2, 1, 2, 1, 3]
const ROUND_LENGTH := 60.0
const MAX_ROUNDS := 3
const CANNON_COSTS := [100, 250, 500]
const CANNON_DAMAGE := [1, 2, 3]
const CANNON_SPEEDS := [760.0, 850.0, 950.0]
const CANNON_UNLOCK_COSTS := [0, 100000, 300000]
const RARE_FISH_CHANCE := 0.07
const RARE_FISH_HP := 4
const RARE_REWARD_MULTIPLIER := 5
const RARE_FISH_SIZE_MULTIPLIER := 1.22
const RARE_FISH_COLOR := Color(1.0, 0.78, 0.20)
const BOSS_FISH_CHANCE := 0.012
const BOSS_FISH_HP := 12
const BOSS_REWARD_MULTIPLIER := 15
const BOSS_FISH_SIZE_MULTIPLIER := 1.7
const BOSS_FISH_COLOR := Color(0.68, 0.34, 1.0)

var arena_size := Vector2.ZERO
var in_lobby := true
var fish: Array[Dictionary] = []
var bullets: Array[Dictionary] = []
var bot_bullets: Array[Dictionary] = []
var bot_score := 0
var bot_cooldown := 1.1
var bot_angle := PI / 2.0
var bot_base := Vector2.ZERO
var hit_effects: Array[Dictionary] = []
var reward_effects: Array[Dictionary] = []
var catch_particles: Array[Dictionary] = []
var catch_rings: Array[Dictionary] = []
var coins := 4000000
var starting_coins := 4000000
var coins_earned := 0
var score := 0
var match_finished := false
var match_result := ""
var shots_fired := 0
var round_number := 1
var round_time_left := ROUND_LENGTH
var cannon_angle := -PI / 2.0
var cannon_level := 0
var cannon_unlocked: Array[bool] = [true, false, false]
var shop_notice := ""
var shop_notice_time := 0.0
var shot_cooldown := 0.0
var touch_firing := false
var touch_target := Vector2.ZERO
var cannon_base := Vector2.ZERO
var boss_active := false
var audio_players: Array[AudioStreamPlayer] = []
var sound_bank: Dictionary = {}

func _ready() -> void:
    randomize()
    arena_size = get_viewport_rect().size
    _load_progress()
    # Defer procedural audio generation so a device audio issue cannot block the first lobby frame.
    call_deferred("_setup_audio")
    cannon_base = Vector2(arena_size.x * 0.5, arena_size.y - 82.0)
    bot_base = Vector2(arena_size.x * 0.5, 88.0)
    _spawn_fish()
    queue_redraw()


func _setup_audio() -> void:
    # Procedural PCM sounds avoid external audio assets and work offline on Android.
    sound_bank["player_shot"] = _make_tone(520.0, 0.095, 0.42, 0.42)
    sound_bank["bot_shot"] = _make_tone(245.0, 0.13, 0.30, 0.58)
    sound_bank["hit"] = _make_tone(760.0, 0.075, 0.28, 0.34)
    sound_bank["catch"] = _make_tone(920.0, 0.22, 0.40, 0.24)
    sound_bank["rare"] = _make_tone(1180.0, 0.34, 0.48, 0.18)
    sound_bank["boss"] = _make_tone(165.0, 0.52, 0.52, 0.72)
    for i in range(8):
        var player := AudioStreamPlayer.new()
        player.name = "SFXPlayer%d" % i
        player.volume_db = -3.0
        add_child(player)
        audio_players.append(player)

func _make_tone(frequency: float, duration: float, volume: float, decay: float) -> AudioStreamWAV:
    var sample_rate := 22050
    var sample_count := int(sample_rate * duration)
    var pcm := PackedByteArray()
    pcm.resize(sample_count * 2)
    for i in range(sample_count):
        var t := float(i) / float(sample_rate)
        var envelope := pow(maxf(0.0, 1.0 - float(i) / float(sample_count)), decay * 5.0)
        var sweep := frequency * (1.0 - 0.28 * float(i) / float(sample_count))
        var phase := TAU * sweep * t
        var wave := sin(phase) * 0.72 + sin(phase * 2.01) * 0.20 + sin(phase * 3.97) * 0.08
        var sample := clampf(wave * envelope * volume, -1.0, 1.0)
        pcm.encode_s16(i * 2, int(sample * 32767.0))
    var stream := AudioStreamWAV.new()
    stream.format = AudioStreamWAV.FORMAT_16_BITS
    stream.mix_rate = sample_rate
    stream.stereo = false
    stream.data = pcm
    return stream

func _play_sfx(sound_name: String, pitch: float = 1.0) -> void:
    if not sound_bank.has(sound_name):
        return
    for player in audio_players:
        if not player.playing:
            player.stream = sound_bank[sound_name]
            player.pitch_scale = pitch
            player.play()
            return
    # Reuse the oldest slot if many effects happen on the same frame.
    var fallback: AudioStreamPlayer = audio_players[0]
    fallback.stop()
    fallback.stream = sound_bank[sound_name]
    fallback.pitch_scale = pitch
    fallback.play()

func _load_progress() -> void:
    var save := ConfigFile.new()
    if save.load("user://royalplay_progress.cfg") != OK:
        coins = starting_coins
        cannon_unlocked = [true, false, false]
        cannon_level = 0
        return
    coins = maxi(0, int(save.get_value("progress", "coins", starting_coins)))
    var saved_unlocks = save.get_value("progress", "cannon_unlocked", [true, false, false])
    if saved_unlocks is Array and saved_unlocks.size() == 3:
        cannon_unlocked = [bool(saved_unlocks[0]), bool(saved_unlocks[1]), bool(saved_unlocks[2])]
    cannon_unlocked[0] = true
    cannon_level = clampi(int(save.get_value("progress", "cannon_level", 0)), 0, 2)
    if not cannon_unlocked[cannon_level]:
        cannon_level = 0

func _save_progress() -> void:
    var save := ConfigFile.new()
    save.set_value("progress", "coins", coins)
    save.set_value("progress", "cannon_unlocked", cannon_unlocked)
    save.set_value("progress", "cannon_level", cannon_level)
    var error := save.save("user://royalplay_progress.cfg")
    if error != OK:
        push_warning("Gagal menyimpan progres ROYALPLAY: %s" % error_string(error))

func _process(delta: float) -> void:
    if in_lobby:
        queue_redraw()
        return
    if match_finished:
        queue_redraw()
        return
    shot_cooldown = maxf(0.0, shot_cooldown - delta)
    if touch_firing and shot_cooldown <= 0.0:
        _fire_at(touch_target)
    shop_notice_time = maxf(0.0, shop_notice_time - delta)
    round_time_left -= delta
    if round_time_left <= 0.0:
        if round_number >= MAX_ROUNDS:
            _finish_match()
            return
        _start_next_round()
    bot_cooldown = maxf(0.0, bot_cooldown - delta)
    if bot_cooldown <= 0.0:
        _bot_fire()
    for i in range(fish.size()):
        var f: Dictionary = fish[i]
        var p: Vector2 = f["pos"]
        var v: Vector2 = f["vel"]
        p += v * delta
        if p.x < 65.0 or p.x > arena_size.x - 65.0:
            v.x *= -1.0
            f["vel"] = v
        p.y += sin(Time.get_ticks_msec() * 0.0018 + float(f["phase"])) * 8.0 * delta
        f["pos"] = p
        fish[i] = f

    for i in range(bullets.size() - 1, -1, -1):
        var b: Dictionary = bullets[i]
        b["pos"] = Vector2(b["pos"]) + Vector2(b["vel"]) * delta
        b["life"] = float(b["life"]) - delta
        var target := _find_hit_fish(Vector2(b["pos"]))
        if target >= 0:
            _damage_fish(target, false, Vector2(b["pos"]), int(b.get("damage", 1)))
            bullets.remove_at(i)
        elif float(b["life"]) <= 0.0 or Vector2(b["pos"]).y < 55.0:
            bullets.remove_at(i)
        else:
            bullets[i] = b

    for i in range(bot_bullets.size() - 1, -1, -1):
        var bb: Dictionary = bot_bullets[i]
        bb["pos"] = Vector2(bb["pos"]) + Vector2(bb["vel"]) * delta
        bb["life"] = float(bb["life"]) - delta
        var bot_target := _find_hit_fish(Vector2(bb["pos"]))
        if bot_target >= 0:
            _damage_fish(bot_target, true, Vector2(bb["pos"]))
            bot_bullets.remove_at(i)
        elif float(bb["life"]) <= 0.0 or Vector2(bb["pos"]).y > arena_size.y - 55.0:
            bot_bullets.remove_at(i)
        else:
            bot_bullets[i] = bb

    for i in range(hit_effects.size() - 1, -1, -1):
        hit_effects[i]["life"] = float(hit_effects[i]["life"]) - delta
        if float(hit_effects[i]["life"]) <= 0.0:
            hit_effects.remove_at(i)
    for i in range(catch_particles.size() - 1, -1, -1):
        var particle: Dictionary = catch_particles[i]
        particle["pos"] = Vector2(particle["pos"]) + Vector2(particle["vel"]) * delta
        particle["vel"] = Vector2(particle["vel"]) * 0.94
        particle["life"] = float(particle["life"]) - delta
        if float(particle["life"]) <= 0.0:
            catch_particles.remove_at(i)
        else:
            catch_particles[i] = particle
    for i in range(catch_rings.size() - 1, -1, -1):
        catch_rings[i]["life"] = float(catch_rings[i]["life"]) - delta
        if float(catch_rings[i]["life"]) <= 0.0:
            catch_rings.remove_at(i)
    for i in range(reward_effects.size() - 1, -1, -1):
        var reward_effect: Dictionary = reward_effects[i]
        reward_effect["life"] = float(reward_effect["life"]) - delta
        reward_effect["pos"] = Vector2(reward_effect["pos"]) + Vector2(0.0, -34.0 * delta)
        if float(reward_effect["life"]) <= 0.0:
            reward_effects.remove_at(i)
        else:
            reward_effects[i] = reward_effect
    queue_redraw()

func _roll_fish_variant(kind: int, allow_boss: bool = true) -> Dictionary:
    var is_boss := allow_boss and not boss_active and randf() < BOSS_FISH_CHANCE
    var is_rare := not is_boss and randf() < RARE_FISH_CHANCE
    if is_boss:
        boss_active = true
    var hp: int = BOSS_FISH_HP if is_boss else (RARE_FISH_HP if is_rare else FISH_HP[kind])
    return {"boss": is_boss, "rare": is_rare, "hp": hp}

func _spawn_fish() -> void:
    fish.clear()
    boss_active = false
    for i in range(12):
        var lane := i % 5
        var direction := 1.0 if i % 2 == 0 else -1.0
        var kind := i % FISH_COLORS.size()
        var variant := _roll_fish_variant(kind)
        var is_boss: bool = bool(variant["boss"])
        var is_rare: bool = bool(variant["rare"])
        var fish_hp: int = int(variant["hp"])
        fish.append({
            "pos": Vector2(randf_range(90.0, arena_size.x - 90.0), 115.0 + lane * maxf(75.0, (arena_size.y - 260.0) / 5.0)),
            "vel": Vector2(direction * randf_range(55.0, 105.0), randf_range(-9.0, 9.0)),
            "kind": kind,
            "rare": is_rare,
            "boss": is_boss,
            "hp": fish_hp,
            "max_hp": fish_hp,
            "phase": randf_range(0.0, TAU)
        })

func _finish_match() -> void:
    match_finished = true
    if score > bot_score:
        match_result = "KEMENANGAN!"
    elif score < bot_score:
        match_result = "KALAH"
    else:
        match_result = "SERI"
    bullets.clear()
    bot_bullets.clear()
    queue_redraw()

func _restart_match() -> void:
    coins_earned = 0
    score = 0
    bot_score = 0
    shots_fired = 0
    round_number = 1
    round_time_left = ROUND_LENGTH
    if not cannon_unlocked[cannon_level]:
        cannon_level = 0
    boss_active = false
    shop_notice = ""
    shop_notice_time = 0.0
    cannon_angle = -PI / 2.0
    shot_cooldown = 0.0
    touch_firing = false
    touch_target = Vector2.ZERO
    bot_cooldown = 1.1
    bot_angle = PI / 2.0
    match_finished = false
    match_result = ""
    bullets.clear()
    bot_bullets.clear()
    hit_effects.clear()
    reward_effects.clear()
    catch_particles.clear()
    catch_rings.clear()
    _spawn_fish()
    _save_progress()
    queue_redraw()

func _start_next_round() -> void:
    round_number += 1
    round_time_left = ROUND_LENGTH
    var bonus := 1000 * round_number
    coins += bonus
    coins_earned += bonus
    _save_progress()
    score += bonus
    bot_score += bonus
    reward_effects.append({"pos": Vector2(arena_size.x * 0.5, arena_size.y * 0.42), "life": 1.5, "amount": bonus})
    var speed_scale := minf(1.0 + float(round_number - 1) * 0.08, 1.6)
    for i in range(fish.size()):
        var f: Dictionary = fish[i]
        f["vel"] = Vector2(f["vel"]).normalized() * 80.0 * speed_scale
        fish[i] = f
    bot_cooldown = minf(bot_cooldown, maxf(0.45, 1.1 - float(round_number - 1) * 0.05))

func _find_hit_fish(point: Vector2) -> int:
    for i in range(fish.size()):
        var f: Dictionary = fish[i]
        var size_scale := BOSS_FISH_SIZE_MULTIPLIER if bool(f.get("boss", false)) else (RARE_FISH_SIZE_MULTIPLIER if bool(f.get("rare", false)) else 1.0)
        var radius: float = FISH_SIZES[int(f["kind"])] * size_scale + 13.0
        if Vector2(f["pos"]).distance_to(point) <= radius:
            return i
    return -1

func _damage_fish(index: int, by_bot: bool, hit_position: Vector2, damage_amount: int = 1) -> void:
    var f: Dictionary = fish[index]
    f["hp"] = int(f["hp"]) - damage_amount
    fish[index] = f
    hit_effects.append({"pos": hit_position, "life": 0.35})
    _play_sfx("hit", 0.82 if by_bot else randf_range(0.96, 1.08))
    if int(f["hp"]) <= 0:
        var kind: int = int(f["kind"])
        var is_boss := bool(f.get("boss", false))
        var is_rare := bool(f.get("rare", false))
        var reward_multiplier := BOSS_REWARD_MULTIPLIER if is_boss else (RARE_REWARD_MULTIPLIER if is_rare else 1)
        var reward: int = FISH_REWARDS[kind] * reward_multiplier
        _play_sfx("boss" if is_boss else ("rare" if is_rare else "catch"), 1.0 if not by_bot else 0.88)
        if by_bot:
            bot_score += reward
        else:
            coins += reward
            coins_earned += reward
            _save_progress()
            score += reward
            reward_effects.append({"pos": Vector2(f["pos"]), "life": 1.15, "amount": reward})
        var catch_position: Vector2 = Vector2(f["pos"])
        var burst_color := BOSS_FISH_COLOR if is_boss else (RARE_FISH_COLOR if is_rare else (Color(1.0, 0.78, 0.22) if not by_bot else Color(1.0, 0.32, 0.25)))
        catch_rings.append({"pos": catch_position, "life": 0.48, "color": burst_color})
        for particle_index in range(12):
            var particle_angle := TAU * float(particle_index) / 12.0 + randf_range(-0.18, 0.18)
            var particle_speed := randf_range(65.0, 190.0)
            var particle_color := BOSS_FISH_COLOR if is_boss else (RARE_FISH_COLOR if is_rare else (Color(1.0, 0.83, 0.30) if not by_bot else Color(1.0, 0.38, 0.30)))
            catch_particles.append({"pos": catch_position, "vel": Vector2.RIGHT.rotated(particle_angle) * particle_speed, "life": randf_range(0.28, 0.62), "color": particle_color})
        if is_boss:
            boss_active = false
        var direction := 1.0 if Vector2(f["vel"]).x > 0.0 else -1.0
        f["pos"] = Vector2(-90.0 if direction > 0.0 else arena_size.x + 90.0, randf_range(105.0, arena_size.y - 185.0))
        var respawn_variant := _roll_fish_variant(kind)
        var respawn_rare: bool = bool(respawn_variant["rare"])
        f["rare"] = respawn_rare
        f["boss"] = bool(respawn_variant["boss"])
        f["hp"] = int(respawn_variant["hp"])
        f["max_hp"] = int(respawn_variant["hp"])
        fish[index] = f

func _bot_fire() -> void:
    if fish.is_empty():
        return
    var target: Dictionary = fish[randi_range(0, fish.size() - 1)]
    var target_pos: Vector2 = target["pos"]
    var direction := (target_pos - bot_base).normalized()
    bot_angle = direction.angle()
    bot_bullets.append({"pos": bot_base + direction * 48.0, "vel": direction * 440.0, "life": 2.0})
    _play_sfx("bot_shot", randf_range(0.92, 1.08))
    var difficulty := float(round_number - 1) * 0.04
    bot_cooldown = randf_range(maxf(0.45, 0.85 - difficulty), maxf(0.65, 1.45 - difficulty))

func _input(event: InputEvent) -> void:
    if in_lobby:
        if event is InputEventScreenTouch and event.pressed and _lobby_start_rect().has_point(event.position):
            _start_game()
        elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and _lobby_start_rect().has_point(event.position):
            _start_game()
        return
    if match_finished:
        if event is InputEventScreenTouch and event.pressed:
            if _restart_button_rect().has_point(event.position):
                _restart_match()
            elif _lobby_button_rect().has_point(event.position):
                _return_to_lobby()
        elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
            if _restart_button_rect().has_point(event.position):
                _restart_match()
            elif _lobby_button_rect().has_point(event.position):
                _return_to_lobby()
        return
    if event is InputEventScreenTouch:
        if event.pressed:
            if not _select_cannon_at(event.position):
                touch_firing = true
                touch_target = event.position
                _fire_at(touch_target)
        else:
            touch_firing = false
    elif event is InputEventScreenDrag:
        if touch_firing:
            touch_target = event.position
            _aim(touch_target)
    elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
        if not _select_cannon_at(event.position):
            _fire_at(event.position)
    elif event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        _aim(event.position)

func _lobby_start_rect() -> Rect2:
    return Rect2(arena_size.x * 0.5 - 170.0, arena_size.y * 0.64, 340.0, 68.0)

func _lobby_button_rect() -> Rect2:
    return Rect2(arena_size.x * 0.5 - 125.0, arena_size.y * 0.5 + 150.0, 250.0, 48.0)

func _return_to_lobby() -> void:
    in_lobby = true
    _restart_match()
    in_lobby = true
    queue_redraw()

func _start_game() -> void:
    in_lobby = false
    round_number = 1
    round_time_left = ROUND_LENGTH
    bot_cooldown = 1.1
    queue_redraw()

func _draw_lobby() -> void:
    draw_rect(Rect2(Vector2.ZERO, arena_size), Color(0.008, 0.025, 0.075))
    draw_rect(Rect2(0.0, 0.0, arena_size.x, arena_size.y * 0.28), Color(0.025, 0.075, 0.16))
    for i in range(18):
        var px := fposmod(float(i * 113) + Time.get_ticks_msec() * 0.008, arena_size.x)
        var py := fposmod(float(i * 71) + Time.get_ticks_msec() * 0.012, arena_size.y)
        draw_circle(Vector2(px, py), 2.0 + float(i % 3), Color(0.30, 0.72, 0.92, 0.22))
    var panel := Rect2(arena_size.x * 0.5 - 310.0, arena_size.y * 0.16, 620.0, arena_size.y * 0.68)
    draw_rect(panel, Color(0.018, 0.065, 0.14, 0.96))
    draw_rect(panel, Color(0.78, 0.59, 0.22, 0.95), false, 3.0)
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 65.0), "ROYALPLAY", HORIZONTAL_ALIGNMENT_CENTER, -1, 42, Color(1.0, 0.82, 0.35))
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 99.0), "ARCADE GAME", HORIZONTAL_ALIGNMENT_CENTER, -1, 16, Color(0.70, 0.83, 0.98))
    draw_line(Vector2(panel.position.x + 70.0, panel.position.y + 122.0), Vector2(panel.end.x - 70.0, panel.position.y + 122.0), Color(0.70, 0.52, 0.22, 0.8), 2.0)
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 166.0), "PILIH PERMAINAN", HORIZONTAL_ALIGNMENT_CENTER, -1, 21, Color.WHITE)
    var game_card := Rect2(arena_size.x * 0.5 - 220.0, panel.position.y + 190.0, 440.0, 82.0)
    draw_rect(game_card, Color(0.07, 0.15, 0.27, 1.0))
    draw_rect(game_card, Color(0.58, 0.43, 0.20, 0.95), false, 2.0)
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, game_card.position.y + 34.0), "TEMBAK IKAN", HORIZONTAL_ALIGNMENT_CENTER, -1, 25, Color(0.94, 0.83, 0.53))
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, game_card.position.y + 60.0), "MODE LATIHAN  •  LAWAN BOT", HORIZONTAL_ALIGNMENT_CENTER, -1, 14, Color(0.74, 0.87, 0.98))
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 307.0), "SALDO KOIN: %s" % _format_coins(coins), HORIZONTAL_ALIGNMENT_CENTER, -1, 22, Color(1.0, 0.83, 0.30))
    var start_rect := _lobby_start_rect()
    draw_rect(start_rect, Color(0.42, 0.28, 0.09))
    draw_rect(start_rect, Color(1.0, 0.82, 0.34), false, 3.0)
    draw_string(ThemeDB.fallback_font, start_rect.position + Vector2(start_rect.size.x * 0.5, 43.0), "MULAI BERMAIN", HORIZONTAL_ALIGNMENT_CENTER, -1, 23, Color.WHITE)
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.end.y - 16.0), "3 RONDE  •  PROGRES TERSIMPAN OTOMATIS", HORIZONTAL_ALIGNMENT_CENTER, -1, 13, Color(0.65, 0.78, 0.91))

func _restart_button_rect() -> Rect2:
    return Rect2(arena_size.x * 0.5 - 125.0, arena_size.y * 0.5 + 78.0, 250.0, 62.0)

func _select_cannon_at(point: Vector2) -> bool:
    if point.y < arena_size.y - 112.0 or point.x > 350.0:
        return false
    var selected := clampi(int(point.x / 112.0), 0, 2)
    if cannon_unlocked[selected]:
        cannon_level = selected
        shop_notice = "MERIAM %d DIPILIH" % (selected + 1)
    else:
        var unlock_cost: int = CANNON_UNLOCK_COSTS[selected]
        if coins >= unlock_cost:
            coins -= unlock_cost
            cannon_unlocked[selected] = true
            cannon_level = selected
            shop_notice = "MERIAM %d BERHASIL DIBELI!" % (selected + 1)
        else:
            shop_notice = "KOIN TIDAK CUKUP!"
    shop_notice_time = 2.0
    _save_progress()
    queue_redraw()
    return true

func _fire_at(target: Vector2) -> void:
    _aim(target)
    var shot_cost: int = CANNON_COSTS[cannon_level]
    if shot_cooldown <= 0.0 and coins >= shot_cost:
        var direction := Vector2.RIGHT.rotated(cannon_angle)
        bullets.append({"pos": cannon_base + direction * 58.0, "vel": direction * CANNON_SPEEDS[cannon_level], "life": 1.7, "damage": CANNON_DAMAGE[cannon_level]})
        shot_cooldown = 0.18
        _play_sfx("player_shot", 1.0 + float(cannon_level) * 0.12)
        coins -= shot_cost
        _save_progress()
        shots_fired += 1

func _aim(target: Vector2) -> void:
    cannon_angle = clampf((target - cannon_base).angle(), -PI + 0.12, -0.12)

func _draw_fish(p: Vector2, radius: float, color: Color, direction: float) -> void:
    # Draw every part in arena coordinates. Avoid CanvasItem transform state so
    # fish cannot accidentally be translated off-screen on mobile renderers.
    var tail := PackedVector2Array([
        p + Vector2(-radius * 0.58 * direction, 0.0),
        p + Vector2(-radius * 1.55 * direction, -radius * 0.72),
        p + Vector2(-radius * 1.55 * direction, radius * 0.72)
    ])
    draw_colored_polygon(tail, color.darkened(0.30))

    var body := PackedVector2Array()
    for point_index in range(24):
        var angle := TAU * float(point_index) / 24.0
        body.append(p + Vector2(cos(angle) * radius, sin(angle) * radius * 0.68))
    draw_colored_polygon(body, color)
    draw_polyline(body + PackedVector2Array([body[0]]), Color(0.04, 0.10, 0.16, 0.95), 3.0, true)

    var fin := PackedVector2Array([
        p + Vector2(-radius * 0.12, -radius * 0.38),
        p + Vector2(radius * 0.34, -radius * 0.96),
        p + Vector2(radius * 0.56, -radius * 0.30)
    ])
    draw_colored_polygon(fin, color.lightened(0.18))
    var belly := PackedVector2Array()
    for point_index in range(13):
        var angle := PI * float(point_index) / 12.0
        belly.append(p + Vector2(cos(angle) * radius * 0.66, sin(angle) * radius * 0.43 + radius * 0.08))
    draw_colored_polygon(belly, color.lightened(0.28))

    # Subtle scale pattern and gill details give the procedural fish more depth.
    for scale_row in range(2):
        for scale_col in range(3):
            var scale_pos := p + Vector2(
                -radius * 0.34 + float(scale_col) * radius * 0.24,
                -radius * 0.10 + float(scale_row) * radius * 0.25
            )
            draw_arc(scale_pos, radius * 0.105, -0.35, PI * 0.85, 10, color.lightened(0.42), 1.5)
    var gill_pos := p + Vector2(radius * 0.22 * direction, radius * 0.02)
    draw_arc(gill_pos, radius * 0.30, -1.05, 1.05, 16, color.darkened(0.34), 2.0)
    draw_line(p + Vector2(-radius * 0.38, radius * 0.43), p + Vector2(radius * 0.35, radius * 0.43), Color(1.0, 1.0, 1.0, 0.16), 1.5)

    var eye := p + Vector2(radius * 0.53 * direction, -radius * 0.13)
    draw_circle(eye, maxf(5.0, radius * 0.19), Color.WHITE)
    draw_circle(eye + Vector2(direction * 1.5, 0.0), maxf(2.8, radius * 0.105), Color(0.02, 0.06, 0.12))
    draw_arc(p, radius + 2.0, 0.0, TAU, 28, Color(1, 1, 1, 0.78), 2.2)

func _draw() -> void:
    if in_lobby:
        _draw_lobby()
        return
    draw_rect(Rect2(Vector2.ZERO, arena_size), Color(0.008, 0.10, 0.20))
    for i in range(10):
        var y := 80.0 + float(i) * arena_size.y / 10.0
        draw_line(Vector2(0, y), Vector2(arena_size.x, y + sin(Time.get_ticks_msec() * 0.0008 + i) * 7.0), Color(0.12, 0.50, 0.64, 0.22), 2.0)
    for i in range(32):
        var x := fposmod(float(i * 137) + Time.get_ticks_msec() * 0.012, arena_size.x)
        var y := fposmod(float(i * 83) - Time.get_ticks_msec() * 0.025, arena_size.y)
        draw_circle(Vector2(x, y), 2.0 + float(i % 3), Color(0.55, 0.88, 0.96, 0.30))

    # Draw fish directly in the arena canvas; no external sprite is required.
    for f in fish:
        var kind: int = int(f["kind"])
        var direction := 1.0 if Vector2(f["vel"]).x >= 0.0 else -1.0
        var fish_pos: Vector2 = f["pos"]
        var is_boss := bool(f.get("boss", false))
        var is_rare := bool(f.get("rare", false))
        var size_scale := BOSS_FISH_SIZE_MULTIPLIER if is_boss else (RARE_FISH_SIZE_MULTIPLIER if is_rare else 1.0)
        var fish_radius: float = FISH_SIZES[kind] * size_scale
        var fish_color: Color = BOSS_FISH_COLOR if is_boss else (RARE_FISH_COLOR if is_rare else FISH_COLORS[kind])
        _draw_fish(fish_pos, fish_radius, fish_color, direction)
        if is_boss:
            draw_string(ThemeDB.fallback_font, fish_pos + Vector2(0.0, -fish_radius - 24.0), "BOSS IKAN 15X", HORIZONTAL_ALIGNMENT_CENTER, -1, 17, Color(0.88, 0.72, 1.0))
        elif is_rare:
            draw_string(ThemeDB.fallback_font, fish_pos + Vector2(0.0, -fish_radius - 22.0), "IKAN LANGKA 5X", HORIZONTAL_ALIGNMENT_CENTER, -1, 13, RARE_FISH_COLOR)
        # Small durability bar makes multi-hit fish readable during play.
        var hp_ratio := clampf(float(f["hp"]) / maxf(1.0, float(f["max_hp"])), 0.0, 1.0)
        var bar_width := fish_radius * 1.35
        var bar_rect := Rect2(fish_pos.x - bar_width * 0.5, fish_pos.y - fish_radius - 16.0, bar_width, 5.0)
        draw_rect(bar_rect, Color(0.015, 0.035, 0.06, 0.85))
        draw_rect(Rect2(bar_rect.position, Vector2(bar_width * hp_ratio, bar_rect.size.y)), Color(0.30, 0.95, 0.58, 0.95))

    for ring in catch_rings:
        var ring_progress := 1.0 - float(ring["life"]) / 0.48
        draw_arc(Vector2(ring["pos"]), 18.0 + ring_progress * 58.0, 0.0, TAU, 32, Color(ring["color"], 1.0 - ring_progress), 5.0)
    for particle in catch_particles:
        var particle_alpha := clampf(float(particle["life"]) / 0.62, 0.0, 1.0)
        draw_circle(Vector2(particle["pos"]), 3.0 + particle_alpha * 2.5, Color(particle["color"], particle_alpha))
    for effect in hit_effects:
        var progress := clampf(1.0 - float(effect["life"]) / 0.35, 0.0, 1.0)
        draw_arc(Vector2(effect["pos"]), 12.0 + progress * 42.0, 0.0, TAU, 28, Color(1.0, 0.84, 0.30, 1.0 - progress), 4.0)
    for reward_effect in reward_effects:
        var reward_progress := clampf(float(reward_effect["life"]) / 1.15, 0.0, 1.0)
        var reward_alpha := minf(1.0, reward_progress * 2.5)
        var reward_text := "+%d KOIN" % int(reward_effect["amount"])
        var reward_pos: Vector2 = reward_effect["pos"]
        draw_string(ThemeDB.fallback_font, reward_pos + Vector2(1.5, 1.5), reward_text, HORIZONTAL_ALIGNMENT_CENTER, -1, 19, Color(0.02, 0.04, 0.08, reward_alpha * 0.8))
        draw_string(ThemeDB.fallback_font, reward_pos, reward_text, HORIZONTAL_ALIGNMENT_CENTER, -1, 19, Color(1.0, 0.86, 0.30, reward_alpha))

    for b in bullets:
        draw_circle(Vector2(b["pos"]), 9.0, Color(1.0, 0.72, 0.18, 0.45))
        draw_circle(Vector2(b["pos"]), 5.0, Color(1.0, 0.91, 0.56))
    for bb in bot_bullets:
        draw_circle(Vector2(bb["pos"]), 8.0, Color(1.0, 0.25, 0.22, 0.55))
        draw_circle(Vector2(bb["pos"]), 4.5, Color(1.0, 0.55, 0.42))

    draw_rect(Rect2(0, 0, arena_size.x, 66), Color(0.015, 0.055, 0.12, 0.94))
    draw_string(ThemeDB.fallback_font, Vector2(20, 28), "ROYALPLAY  |  TEMBAK IKAN", HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color.WHITE)
    draw_string(ThemeDB.fallback_font, Vector2(20, 51), "KAMU %d  :  BOT %d" % [score, bot_score], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.70, 0.88, 0.98))
    var round_seconds := int(ceil(maxf(0.0, round_time_left)))
    var round_label := "RONDE %d  |  %02d:%02d" % [round_number, int(round_seconds / 60), round_seconds % 60]
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x - 430, 25), round_label, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color(0.76, 0.88, 1.0))
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x - 245, 50), "KOIN: %s" % _format_coins(coins), HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color(1.0, 0.84, 0.32))
    draw_rect(Rect2(0, arena_size.y - 122, arena_size.x, 122), Color(0.015, 0.045, 0.10, 0.90))
    for level in range(3):
        var button_rect := Rect2(16.0 + float(level) * 112.0, arena_size.y - 105.0, 102.0, 54.0)
        var button_color := Color(0.42, 0.28, 0.10, 0.98) if level == cannon_level else Color(0.08, 0.16, 0.25, 0.98)
        draw_rect(button_rect, button_color)
        draw_rect(button_rect, Color(1.0, 0.82, 0.35, 0.9) if level == cannon_level else Color(0.35, 0.52, 0.66, 0.8), false, 2.0)
        draw_string(ThemeDB.fallback_font, button_rect.position + Vector2(10, 19), "MERIAM %d" % (level + 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color.WHITE)
        var cannon_status := "AKTIF" if cannon_unlocked[level] else "BELI %s" % _format_coins(CANNON_UNLOCK_COSTS[level])
        draw_string(ThemeDB.fallback_font, button_rect.position + Vector2(7, 39), cannon_status, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(1.0, 0.86, 0.40))
    draw_circle(bot_base, 30.0, Color(0.22, 0.07, 0.10))
    draw_circle(bot_base, 21.0, Color(0.42, 0.15, 0.18))
    draw_set_transform(bot_base, bot_angle - PI / 2.0)
    draw_rect(Rect2(-10, -48, 20, 54), Color(0.78, 0.34, 0.30))
    draw_set_transform(Vector2.ZERO)
    draw_circle(cannon_base, 38.0, Color(0.08, 0.17, 0.26))
    draw_circle(cannon_base, 28.0, Color(0.24, 0.34, 0.42))
    draw_set_transform(cannon_base, cannon_angle + PI / 2.0)
    draw_rect(Rect2(-13, -70, 26, 76), Color(0.75, 0.79, 0.84))
    draw_rect(Rect2(-6, -65, 7, 58), Color(1.0, 0.85, 0.42))
    draw_set_transform(Vector2.ZERO)
    draw_string(ThemeDB.fallback_font, Vector2(365, arena_size.y - 18), "PILIH MERIAM DI KIRI  •  SENTUH IKAN UNTUK MENEMBAK  •  BOT AKTIF", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.82, 0.93, 1.0))
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x - 155, arena_size.y - 18), "TEMBAKAN: %d" % shots_fired, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.82, 0.93, 1.0))
    if shop_notice_time > 0.0:
        var notice_color := Color(1.0, 0.86, 0.35) if not shop_notice.contains("TIDAK") else Color(1.0, 0.40, 0.35)
        draw_string(ThemeDB.fallback_font, Vector2(180.0, arena_size.y - 82.0), shop_notice, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, notice_color)

    if match_finished:
        draw_rect(Rect2(Vector2.ZERO, arena_size), Color(0.005, 0.012, 0.035, 0.82))
        var panel := Rect2(arena_size.x * 0.5 - 220.0, arena_size.y * 0.5 - 155.0, 440.0, 310.0)
        draw_rect(panel, Color(0.025, 0.075, 0.15, 0.98))
        draw_rect(panel, Color(1.0, 0.78, 0.28, 0.95), false, 3.0)
        draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 48.0), "HASIL PERTANDINGAN", HORIZONTAL_ALIGNMENT_CENTER, -1, 25, Color(1.0, 0.86, 0.42))
        var result_color := Color(0.35, 1.0, 0.65) if match_result == "KEMENANGAN!" else (Color(1.0, 0.82, 0.35) if match_result == "SERI" else Color(1.0, 0.40, 0.38))
        draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 100.0), match_result, HORIZONTAL_ALIGNMENT_CENTER, -1, 34, result_color)
        draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 145.0), "SKOR KAMU  %d    |    BOT  %d" % [score, bot_score], HORIZONTAL_ALIGNMENT_CENTER, -1, 19, Color.WHITE)
        draw_string(ThemeDB.fallback_font, Vector2(arena_size.x * 0.5, panel.position.y + 180.0), "KOIN DIDAPAT  +%s" % _format_coins(coins_earned), HORIZONTAL_ALIGNMENT_CENTER, -1, 18, Color(1.0, 0.84, 0.32))
        var restart_rect := _restart_button_rect()
        draw_rect(restart_rect, Color(0.48, 0.31, 0.09, 1.0))
        draw_rect(restart_rect, Color(1.0, 0.84, 0.36), false, 2.0)
        draw_string(ThemeDB.fallback_font, restart_rect.position + Vector2(restart_rect.size.x * 0.5, 39.0), "MAIN LAGI", HORIZONTAL_ALIGNMENT_CENTER, -1, 21, Color.WHITE)
        var lobby_rect := _lobby_button_rect()
        draw_rect(lobby_rect, Color(0.07, 0.16, 0.27, 1.0))
        draw_rect(lobby_rect, Color(0.55, 0.68, 0.82, 0.9), false, 2.0)
        draw_string(ThemeDB.fallback_font, lobby_rect.position + Vector2(lobby_rect.size.x * 0.5, 31.0), "MENU UTAMA", HORIZONTAL_ALIGNMENT_CENTER, -1, 17, Color.WHITE)

func _format_coins(value: int) -> String:
    var digits := str(value)
    var output := ""
    for i in range(digits.length()):
        if i > 0 and (digits.length() - i) % 3 == 0:
            output += "."
        output += digits[i]
    return output
