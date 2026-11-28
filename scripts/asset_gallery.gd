extends Control

const SPRITE_DIR := "res://assets/original/sprites"
const TILE_SIZE := Vector2(150, 132)

@onready var search_box: LineEdit = $Margin/VBox/Search
@onready var count_label: Label = $Margin/VBox/Count
@onready var grid: GridContainer = $Margin/VBox/Scroll/Grid

var all_files: Array[String] = []

func _ready() -> void:
    var dir := DirAccess.open(SPRITE_DIR)
    if dir == null:
        count_label.text = "Original sprites folder not found"
        return
    dir.list_dir_begin()
    var file := dir.get_next()
    while file != "":
        if not dir.current_is_dir() and file.to_lower().ends_with(".webp"):
            all_files.append(file)
        file = dir.get_next()
    dir.list_dir_end()
    all_files.sort()
    search_box.text_changed.connect(_on_search_changed)
    _rebuild("")

func _on_search_changed(value: String) -> void:
    _rebuild(value.strip_edges().to_lower())

func _rebuild(filter_text: String) -> void:
    for child in grid.get_children():
        child.queue_free()
    var shown := 0
    for file in all_files:
        if filter_text != "" and not file.to_lower().contains(filter_text):
            continue
        var texture := load(SPRITE_DIR + "/" + file) as Texture2D
        if texture == null:
            continue
        var tile := VBoxContainer.new()
        tile.custom_minimum_size = TILE_SIZE
        tile.add_theme_constant_override("separation", 4)
        var preview := TextureRect.new()
        preview.custom_minimum_size = Vector2(140, 96)
        preview.expand_mode = TextureRect.EXPAND_FIT_WIDTH_PROPORTIONAL
        preview.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
        preview.texture = texture
        tile.add_child(preview)
        var caption := Label.new()
        caption.text = file
        caption.add_theme_font_size_override("font_size", 9)
        caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        caption.custom_minimum_size.y = 32
        tile.add_child(caption)
        grid.add_child(tile)
        shown += 1
    count_label.text = "%d / %d original sprites" % [shown, all_files.size()]
