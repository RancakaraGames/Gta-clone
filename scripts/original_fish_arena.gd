extends Node2D

# Fish textures are preloaded so Godot includes them in the exported Android PCK.
# Gameplay is reconstructed around extracted art; it is not original Unity source.
const FISH_TEXTURES = [
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-1736680934566101212_Sprite_-1736680934566101212.webp"),
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-8667725452674184915_Sprite_-8667725452674184915.webp"),
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-8666678600068554612_Sprite_-8666678600068554612.webp"),
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-8636289581144187490_Sprite_-8636289581144187490.webp"),
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-8395186491848573371_Sprite_-8395186491848573371.webp"),
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-8355430458659559443_Sprite_-8355430458659559443.webp"),
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-8346620173253534391_Sprite_-8346620173253534391.webp"),
    preload("res://assets/original/sprites/0302d0b4a1876aef13aa177715bbccf5_-7328072527003346252_Sprite_-7328072527003346252.webp")
]
const FISH_REWARDS = [500, 300, 800, 600, 250, 450, 350, 700]
const FISH_TARGET_HEIGHTS: Array[float] = [132.0, 112.0, 145.0, 120.0, 105.0, 128.0, 115.0, 138.0]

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

func _ready() -> void:
    randomize()
    arena_size = get_viewport_rect().size
    cannon_base = Vector2(arena_size.x * 0.5, arena_size.y - 82.0)
    _spawn_fish()
    queue_redraw()

func _spawn_fish() -> void:
    for i in range(FISH_TEXTURES.size()):
        var texture: Texture2D = FISH_TEXTURES[i]
        if texture == null:
            push_error("Tekstur ikan nomor %d gagal dimuat." % i)
            continue
        var sprite := Sprite2D.new()
        sprite.texture = texture
        sprite.centered = true
        sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
        var target_height: float = FISH_TARGET_HEIGHTS[i]
        var scale_factor := target_height / maxf(1.0, float(texture.get_height()))
        sprite.scale = Vector2.ONE * clampf(scale_factor, 0.08, 1.5)
        var lane := i % 4
        sprite.position = Vector2(
            randf_range(140.0, maxf(150.0, arena_size.x - 140.0)),
            125.0 + float(lane) * maxf(82.0, (arena_size.y - 300.0) / 4.0)
        )
        sprite.z_index = 10
        sprite.show()
        add_child(sprite)
        fish_nodes.append(sprite)
        fish_hit_radius.append(maxf(35.0, maxf(float(texture.get_width()), float(texture.get_height())) * scale_factor * 0.34))
        var direction := 1.0 if i % 2 == 0 else -1.0
        fish_velocity.append(Vector2(direction * randf_range(55.0, 95.0), randf_range(-7.0, 7.0)))

func _process(delta: float) -> void:
    shot_cooldown = maxf(0.0, shot_cooldown - delta)
    for i in range(fish_nodes.size()):
        var fish := fish_nodes[i]
        fish.position += fish_velocity[i] * delta
        if fish.position.x < 75.0 or fish.position.x > arena_size.x - 75.0:
            fish_velocity[i].x *= -1.0
            fish.flip_h = fish_velocity[i].x < 0.0
        fish.position.y += sin(Time.get_ticks_msec() * 0.0018 + i * 1.7) * 7.0 * delta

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
    var reward: int = FISH_REWARDS[index % FISH_REWARDS.size()]
    coins += reward
    score += reward
    caught_count += 1
    hit_effects.append({"pos": hit_position, "life": 0.42, "max_life": 0.42})
    var fish := fish_nodes[index]
    fish.position = Vector2(
        -fish_hit_radius[index] - 30.0 if fish_velocity[index].x > 0.0 else arena_size.x + fish_hit_radius[index] + 30.0,
        randf_range(125.0, arena_size.y - 190.0)
    )
    fish.modulate = Color.WHITE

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
        var direction := Vector2.RIGHT.rotated(cannon_angle)
        bullets.append({"pos": cannon_base + direction * 58.0, "velocity": direction * 760.0, "life": 1.7})
        shot_cooldown = 0.18
        coins -= 100
        shots_fired += 1

func _aim(target: Vector2) -> void:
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
    # Guaranteed visible fish fallback: keeps the arena playable even when an
    # extracted Unity sprite is an atlas fragment or imports with full transparency.
    for i in range(fish_nodes.size()):
        var fish := fish_nodes[i]
        var p: Vector2 = fish.position
        var direction := 1.0 if fish_velocity[i].x >= 0.0 else -1.0
        var radius := 27.0 + float(i % 4) * 5.0
        var palette := [
            Color(0.98, 0.48, 0.18), Color(0.20, 0.78, 0.92),
            Color(0.96, 0.72, 0.18), Color(0.70, 0.48, 0.96),
            Color(0.30, 0.86, 0.55), Color(0.96, 0.42, 0.58),
            Color(0.35, 0.66, 1.0), Color(0.96, 0.62, 0.25)
        ]
        var body_color: Color = palette[i % palette.size()]
        var tail := PackedVector2Array([
            p + Vector2(-radius * 0.65 * direction, 0),
            p + Vector2(-radius * 1.55 * direction, -radius * 0.62),
            p + Vector2(-radius * 1.42 * direction, radius * 0.62)
        ])
        draw_colored_polygon(tail, body_color.darkened(0.22))
        draw_set_transform(p, 0.0, Vector2(1.0, 0.72))
        draw_circle(Vector2.ZERO, radius, body_color)
        draw_circle(Vector2(-radius * 0.18 * direction, -radius * 0.15), radius * 0.48, body_color.lightened(0.18))
        draw_set_transform(Vector2.ZERO)
        var eye := p + Vector2(radius * 0.48 * direction, -radius * 0.10)
        draw_circle(eye, 5.0, Color.WHITE)
        draw_circle(eye + Vector2(direction * 1.2, 0.0), 2.5, Color(0.02, 0.06, 0.12))
        draw_arc(p, radius + 3.0, 0.0, TAU, 24, Color(1.0, 1.0, 1.0, 0.28), 2.0)

    for effect in hit_effects:
        var progress: float = 1.0 - float(effect["life"]) / float(effect["max_life"])
        draw_arc(effect["pos"], 12.0 + progress * 42.0, 0.0, TAU, 28, Color(1.0, 0.84, 0.30, 1.0 - progress), 4.0)
    for bullet in bullets:
        draw_circle(bullet["pos"], 9.0, Color(1.0, 0.72, 0.18, 0.45))
        draw_circle(bullet["pos"], 5.0, Color(1.0, 0.91, 0.56))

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
