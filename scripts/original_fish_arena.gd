extends Node2D

# Asset-backed fishing arena using sprites extracted from the supplied Unity archive.
# Fish movement and rewards are reconstructed gameplay, not restored Unity code.
const CATALOG := "res://assets/original/fish_sprite_catalog.csv"
const FISH_IDS := ["tj_308", "tj_516", "tj_562", "tj_646", "tj_563", "tj_445", "tj_305", "tj_522"]
const FISH_REWARDS := [500, 300, 800, 600, 250, 450, 350, 700]

var fish_nodes: Array[Sprite2D] = []
var fish_velocity: Array[Vector2] = []
var fish_hit_radius: Array[float] = []
var arena_size := Vector2.ZERO
var coins := 4000000
var score := 0
var caught_count := 0
var shots_fired := 0
var cannon_angle := -PI / 2.0
var shot_cooldown := 0.0
var bullets: Array[Dictionary] = []
var hit_effects: Array[Dictionary] = []
var cannon_base := Vector2.ZERO
var last_aim := Vector2.ZERO

func _ready() -> void:
    arena_size = get_viewport_rect().size
    cannon_base = Vector2(arena_size.x * 0.5, arena_size.y - 82.0)
    _spawn_original_fish()
    queue_redraw()

func _spawn_original_fish() -> void:
    var lookup := _read_catalog()
    for i in range(FISH_IDS.size()):
        var fish_id: String = FISH_IDS[i]
        if not lookup.has(fish_id):
            push_warning("Sprite ikan tidak ditemukan di katalog: " + fish_id)
            continue
        var sprite := Sprite2D.new()
        var texture := load(lookup[fish_id]) as Texture2D
        if texture == null:
            continue
        sprite.texture = texture
        sprite.centered = true
        var target_height := [82.0, 66.0, 92.0, 74.0, 62.0, 86.0, 70.0, 78.0][i]
        var scale_factor: float = target_height / maxf(1.0, texture.get_height())
        sprite.scale = Vector2.ONE * clampf(scale_factor, 0.08, 1.2)
        sprite.position = Vector2(
            randf_range(100.0, maxf(120.0, arena_size.x - 100.0)),
            145.0 + float(i % 4) * maxf(75.0, (arena_size.y - 330.0) / 4.0)
        )
        sprite.z_index = 5
        add_child(sprite)
        fish_nodes.append(sprite)
        fish_hit_radius.append(maxf(22.0, maxf(texture.get_width(), texture.get_height()) * scale_factor * 0.30))
        var direction := 1.0 if i % 2 == 0 else -1.0
        fish_velocity.append(Vector2(direction * randf_range(42.0, 78.0), randf_range(-4.0, 4.0)))

func _read_catalog() -> Dictionary:
    var result := {}
    if not FileAccess.file_exists(CATALOG):
        push_warning("Original fish sprite catalog is missing.")
        return result
    var file := FileAccess.open(CATALOG, FileAccess.READ)
    if file == null:
        return result
    file.get_csv_line()
    while not file.eof_reached():
        var row := file.get_csv_line()
        if row.size() < 4:
            continue
        if FISH_IDS.has(row[2]):
            result[row[2]] = "res://" + row[3]
    file.close()
    return result

func _process(delta: float) -> void:
    shot_cooldown = maxf(0.0, shot_cooldown - delta)
    for i in range(fish_nodes.size()):
        var sprite := fish_nodes[i]
        sprite.position += fish_velocity[i] * delta
        if sprite.position.x < 65.0 or sprite.position.x > arena_size.x - 65.0:
            fish_velocity[i].x *= -1.0
            sprite.flip_h = fish_velocity[i].x < 0.0
        sprite.position.y += sin(Time.get_ticks_msec() * 0.0018 + i * 1.7) * 5.0 * delta

    for bullet_index in range(bullets.size() - 1, -1, -1):
        var bullet: Dictionary = bullets[bullet_index]
        bullet["pos"] = bullet["pos"] + bullet["velocity"] * delta
        bullet["life"] = float(bullet["life"]) - delta
        var hit_fish := _find_hit_fish(bullet["pos"])
        if hit_fish >= 0:
            _catch_fish(hit_fish, bullet["pos"])
            bullets.remove_at(bullet_index)
        elif float(bullet["life"]) <= 0.0 or bullet["pos"].y < 55.0:
            bullets.remove_at(bullet_index)
        else:
            bullets[bullet_index] = bullet

    for i in range(hit_effects.size() - 1, -1, -1):
        hit_effects[i]["life"] = float(hit_effects[i]["life"]) - delta
        if float(hit_effects[i]["life"]) <= 0.0:
            hit_effects.remove_at(i)

    queue_redraw()

func _find_hit_fish(point: Vector2) -> int:
    for i in range(fish_nodes.size()):
        if fish_nodes[i].visible and fish_nodes[i].position.distance_to(point) <= fish_hit_radius[i]:
            return i
    return -1

func _catch_fish(index: int, hit_position: Vector2) -> void:
    var reward_index: int = mini(index, FISH_REWARDS.size() - 1)
    var reward: int = FISH_REWARDS[reward_index]
    coins += reward
    score += reward
    caught_count += 1
    hit_effects.append({"pos": hit_position, "life": 0.42, "max_life": 0.42})
    var fish := fish_nodes[index]
    fish.position = Vector2(
        -fish_hit_radius[index] - 20.0 if fish_velocity[index].x > 0.0 else arena_size.x + fish_hit_radius[index] + 20.0,
        randf_range(145.0, arena_size.y - 210.0)
    )
    fish.modulate = Color(1.0, 1.0, 1.0, 1.0)

func _find_fish_hit(point: Vector2) -> int:
    for i in range(fish_nodes.size()):
        var fish := fish_nodes[i]
        if fish.texture == null:
            continue
        var radius := maxf(22.0, float(fish.texture.get_height()) * fish.scale.y * 0.34)
        if fish.position.distance_to(point) <= radius:
            return i
    return -1

func _respawn_fish(index: int) -> void:
    var fish := fish_nodes[index]
    fish.position = Vector2(randf_range(90.0, maxf(110.0, arena_size.x - 90.0)), randf_range(135.0, maxf(180.0, arena_size.y - 190.0)))
    fish_velocity[index] = Vector2((1.0 if randf() > 0.5 else -1.0) * randf_range(42.0, 82.0), randf_range(-5.0, 5.0))

func _input(event: InputEvent) -> void:
    if event is InputEventScreenTouch and event.pressed:
        _fire_at(event.position)
    elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
        _fire_at(event.position)
    elif event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        _aim(event.position)

func _fire_at(target: Vector2) -> void:
    _aim(target)
    if shot_cooldown <= 0.0 and coins >= 100:
        bullets.append({"pos": cannon_base + Vector2.RIGHT.rotated(cannon_angle) * 58.0, "velocity": Vector2.RIGHT.rotated(cannon_angle) * 760.0, "life": 1.7})
        shot_cooldown = 0.18
        coins -= 100
        shots_fired += 1

func _aim(target: Vector2) -> void:
    last_aim = target
    cannon_angle = clampf((target - cannon_base).angle(), -PI + 0.12, -0.12)

func _draw() -> void:
    draw_rect(Rect2(Vector2.ZERO, arena_size), Color(0.008, 0.10, 0.20))
    for i in range(10):
        var y := 80.0 + float(i) * arena_size.y / 10.0
        draw_line(Vector2(0, y), Vector2(arena_size.x, y + sin(Time.get_ticks_msec() * 0.0008 + i) * 7.0), Color(0.12, 0.50, 0.64, 0.22), 2.0)
    for bubble in range(32):
        var x := fposmod(float(bubble * 137) + Time.get_ticks_msec() * 0.012, arena_size.x)
        var y := fposmod(float(bubble * 83) - Time.get_ticks_msec() * 0.025, arena_size.y)
        draw_circle(Vector2(x, y), 2.0 + float(bubble % 3), Color(0.55, 0.88, 0.96, 0.30))

    for effect in hit_effects:
        var progress: float = 1.0 - float(effect["life"]) / float(effect["max_life"])
        var radius: float = 12.0 + progress * 42.0
        draw_arc(effect["pos"], radius, 0.0, TAU, 28, Color(1.0, 0.84, 0.30, 1.0 - progress), 4.0)

    for bullet in bullets:
        draw_circle(bullet["pos"], 9.0, Color(1.0, 0.72, 0.18, 0.45))
        draw_circle(bullet["pos"], 5.0, Color(1.0, 0.91, 0.56))

    # Top information bar and lower control deck.
    draw_rect(Rect2(0, 0, arena_size.x, 66), Color(0.015, 0.055, 0.12, 0.94))
    draw_string(ThemeDB.fallback_font, Vector2(20, 28), "FISHING FRENZY", HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color.WHITE)
    draw_string(ThemeDB.fallback_font, Vector2(20, 51), "TANGKAP: %d   SKOR: %d" % [caught_count, score], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.70, 0.88, 0.98))
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x - 245, 40), "KOIN: %s" % _format_coins(coins), HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1.0, 0.84, 0.32))

    draw_rect(Rect2(0, arena_size.y - 122, arena_size.x, 122), Color(0.015, 0.045, 0.10, 0.90))
    draw_circle(cannon_base, 38.0, Color(0.08, 0.17, 0.26))
    draw_circle(cannon_base, 28.0, Color(0.24, 0.34, 0.42))
    draw_set_transform(cannon_base, cannon_angle + PI / 2.0)
    draw_rect(Rect2(-13, -70, 26, 76), Color(0.75, 0.79, 0.84))
    draw_rect(Rect2(-6, -65, 7, 58), Color(1.0, 0.85, 0.42))
    draw_set_transform(Vector2.ZERO)
    draw_string(ThemeDB.fallback_font, Vector2(18, arena_size.y - 18), "SENTUH AREA IKAN UNTUK MENEMBAK  •  BIAYA 100 KOIN", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.82, 0.93, 1.0))
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x - 155, arena_size.y - 18), "TEMBAKAN: %d" % shots_fired, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.82, 0.93, 1.0))

func _format_coins(value: int) -> String:
    var digits := str(value)
    var output := ""
    for i in range(digits.length()):
        if i > 0 and (digits.length() - i) % 3 == 0:
            output += "."
        output += digits[i]
    return output
