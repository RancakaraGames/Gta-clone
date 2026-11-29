extends Node2D

# Original 2D fish sprites extracted from the supplied Unity archive.
# This is an asset-backed arena preview; it does not claim to restore Unity animation.
const CATALOG := "res://assets/original/fish_sprite_catalog.csv"
const FISH_IDS := ["tj_308", "tj_516", "tj_562", "tj_646", "tj_563", "tj_445", "tj_305", "tj_522"]

var fish_nodes: Array[Sprite2D] = []
var fish_velocity: Array[Vector2] = []
var arena_size := Vector2.ZERO
var coins := 4000000
var cannon_angle := -PI / 2.0
var shot_cooldown := 0.0
var bullets: Array[Dictionary] = []
var cannon_base := Vector2.ZERO

func _ready() -> void:
    arena_size = get_viewport_rect().size
    cannon_base = Vector2(arena_size.x * 0.5, arena_size.y - 78.0)
    _spawn_original_fish()
    queue_redraw()

func _spawn_original_fish() -> void:
    var lookup := _read_catalog()
    for i in range(FISH_IDS.size()):
        var fish_id: String = FISH_IDS[i]
        if not lookup.has(fish_id):
            continue
        var sprite := Sprite2D.new()
        sprite.texture = load(lookup[fish_id])
        if sprite.texture == null:
            continue
        sprite.centered = true
        var target_height := [82.0, 66.0, 92.0, 74.0, 62.0, 86.0, 70.0, 78.0][i]
        var scale_factor: float = target_height / maxf(1.0, sprite.texture.get_height())
        sprite.scale = Vector2.ONE * clampf(scale_factor, 0.08, 1.2)
        sprite.position = Vector2(
            randf_range(100.0, maxf(120.0, arena_size.x - 100.0)),
            145.0 + float(i % 4) * maxf(75.0, (arena_size.y - 330.0) / 4.0)
        )
        sprite.z_index = 5
        add_child(sprite)
        fish_nodes.append(sprite)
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
    file.get_csv_line() # header
    while not file.eof_reached():
        var row := file.get_csv_line()
        if row.size() < 4:
            continue
        if FISH_IDS.has(row[2]):
            result[row[2]] = "res://" + row[3].trim_prefix("assets/")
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
    for bullet in bullets:
        bullet.pos += bullet.velocity * delta
        bullet.life -= delta
    bullets = bullets.filter(func(b): return b.life > 0.0 and b.pos.y > 65.0)
    queue_redraw()

func _input(event: InputEvent) -> void:
    if event is InputEventScreenTouch and event.pressed:
        _fire_at(event.position)
    elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
        _fire_at(event.position)
    elif event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
        _aim(event.position)

func _fire_at(target: Vector2) -> void:
    _aim(target)
    if shot_cooldown <= 0.0:
        bullets.append({"pos": cannon_base, "velocity": Vector2.RIGHT.rotated(cannon_angle) * 700.0, "life": 1.5})
        shot_cooldown = 0.2
        coins = maxi(0, coins - 100)

func _aim(target: Vector2) -> void:
    cannon_angle = clampf((target - cannon_base).angle(), -PI + 0.12, -0.12)

func _draw() -> void:
    var rect := Rect2(Vector2.ZERO, arena_size)
    draw_rect(rect, Color(0.008, 0.10, 0.20))
    for i in range(9):
        var y := 90.0 + float(i) * arena_size.y / 10.0
        draw_line(Vector2(0, y), Vector2(arena_size.x, y + sin(Time.get_ticks_msec() * 0.0008 + i) * 7.0), Color(0.12, 0.50, 0.64, 0.22), 2.0)
    for bubble in range(32):
        var x := fposmod(float(bubble * 137) + Time.get_ticks_msec() * 0.012, arena_size.x)
        var y := fposmod(float(bubble * 83) - Time.get_ticks_msec() * 0.025, arena_size.y)
        draw_circle(Vector2(x, y), 2.0 + float(bubble % 3), Color(0.55, 0.88, 0.96, 0.30))
    for bullet in bullets:
        draw_circle(bullet.pos, 7.0, Color(1.0, 0.82, 0.25))
        draw_circle(bullet.pos, 3.0, Color.WHITE)
    draw_rect(Rect2(0, 0, arena_size.x, 58), Color(0.015, 0.055, 0.12, 0.92))
    draw_string(ThemeDB.fallback_font, Vector2(22, 38), "FISHING FRENZY  |  ORIGINAL FISH ASSETS", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color.WHITE)
    draw_string(ThemeDB.fallback_font, Vector2(arena_size.x - 230, 38), "COINS: %d" % coins, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1.0, 0.84, 0.32))
    draw_circle(cannon_base, 35.0, Color(0.08, 0.17, 0.26))
    draw_set_transform(cannon_base, cannon_angle + PI / 2.0)
    draw_rect(Rect2(-12, -67, 24, 70), Color(0.75, 0.79, 0.84))
    draw_rect(Rect2(-6, -63, 7, 58), Color(1.0, 0.85, 0.42))
    draw_set_transform(Vector2.ZERO)
    draw_string(ThemeDB.fallback_font, Vector2(20, arena_size.y - 18), "Sentuh ikan untuk membidik dan menembak • 100 koin per peluru", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(0.82, 0.93, 1.0))
