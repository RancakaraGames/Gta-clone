extends Node2D

# Prototype foundation only. Replace placeholder art with authorized extracted assets.
const FISH_COUNT := 8
var fish: Array[Dictionary] = []
var bullets: Array[Dictionary] = []
var coins := 4000000
var cannon_angle := -PI / 2.0
var shot_cooldown := 0.0
var screen_size := Vector2(1280, 720)

func _ready() -> void:
    screen_size = get_viewport_rect().size
    for i in range(FISH_COUNT):
        fish.append({
            "pos": Vector2(randf_range(100, screen_size.x - 100), randf_range(150, screen_size.y - 190)),
            "speed": randf_range(35.0, 95.0) * (1.0 if i % 2 == 0 else -1.0),
            "size": randf_range(18.0, 34.0),
            "hue": randf_range(0.42, 0.62)
        })
    queue_redraw()

func _process(delta: float) -> void:
    shot_cooldown = maxf(0.0, shot_cooldown - delta)
    for f in fish:
        f.pos.x += f.speed * delta
        if f.pos.x < 45 or f.pos.x > screen_size.x - 45:
            f.speed *= -1.0
    for b in bullets:
        b.pos += b.velocity * delta
        b.life -= delta
    bullets = bullets.filter(func(b): return b.life > 0.0 and b.pos.y > 70.0)
    queue_redraw()

func _input(event: InputEvent) -> void:
    if event is InputEventScreenTouch and event.pressed:
        _aim_and_shoot(event.position)
    elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
        _aim_and_shoot(event.position)
    elif event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        _aim(event.position)

func _aim_and_shoot(target: Vector2) -> void:
    _aim(target)
    if shot_cooldown <= 0.0:
        var origin := Vector2(screen_size.x * 0.5, screen_size.y - 75.0)
        bullets.append({"pos": origin, "velocity": Vector2.RIGHT.rotated(cannon_angle) * 620.0, "life": 1.8})
        shot_cooldown = 0.22
        coins = maxi(0, coins - 100)

func _aim(target: Vector2) -> void:
    var origin := Vector2(screen_size.x * 0.5, screen_size.y - 75.0)
    cannon_angle = (target - origin).angle()
    cannon_angle = clampf(cannon_angle, -PI + 0.12, -0.12)

func _draw() -> void:
    # Temporary underwater backdrop and placeholder fish/cannon.
    draw_rect(Rect2(Vector2.ZERO, screen_size), Color(0.015, 0.16, 0.27))
    for y in range(8):
        var wave_y := 95.0 + y * 72.0
        draw_line(Vector2(0, wave_y), Vector2(screen_size.x, wave_y + sin(Time.get_ticks_msec() / 700.0 + y) * 9.0), Color(0.12, 0.48, 0.58, 0.22), 2.0)
    for f in fish:
        var p: Vector2 = f.pos
        var radius: float = f.size
        var tint := Color.from_hsv(float(f.hue), 0.72, 0.95)
        var direction := 1.0 if f.speed >= 0.0 else -1.0
        draw_colored_polygon(PackedVector2Array([
            p + Vector2(-radius * direction, 0),
            p + Vector2(-radius * 1.8 * direction, -radius * 0.65),
            p + Vector2(-radius * 1.8 * direction, radius * 0.65)
        ]), tint.darkened(0.12))
        draw_circle(p, radius, tint)
        draw_circle(p + Vector2(radius * 0.35 * direction, -radius * 0.2), maxf(2.0, radius * 0.12), Color.WHITE)
        draw_circle(p + Vector2(radius * 0.4 * direction, -radius * 0.2), maxf(1.0, radius * 0.06), Color.BLACK)
    for b in bullets:
        draw_circle(b.pos, 7.0, Color(1.0, 0.82, 0.28))
    var base := Vector2(screen_size.x * 0.5, screen_size.y - 75.0)
    draw_circle(base, 42.0, Color(0.12, 0.19, 0.25))
    draw_set_transform(base, cannon_angle + PI / 2.0)
    draw_rect(Rect2(-13, -72, 26, 78), Color(0.68, 0.72, 0.76), true)
    draw_rect(Rect2(-7, -70, 8, 65), Color(0.91, 0.94, 0.98), true)
    draw_set_transform(Vector2.ZERO)
    draw_rect(Rect2(0, 0, screen_size.x, 62), Color(0.015, 0.07, 0.13, 0.88))
    draw_string(ThemeDB.fallback_font, Vector2(28, 40), "FISHING FRENZY  |  DEMO", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color.WHITE)
    draw_string(ThemeDB.fallback_font, Vector2(screen_size.x - 270, 40), "COINS: %d" % coins, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color(1.0, 0.85, 0.35))
    draw_string(ThemeDB.fallback_font, Vector2(24, screen_size.y - 18), "Tap or drag to aim and fire", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(0.8, 0.92, 1.0))
