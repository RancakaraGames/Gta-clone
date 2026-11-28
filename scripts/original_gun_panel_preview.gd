extends Control

@onready var view_button: Button = $PanelRoot/ViewButton

func _ready() -> void:
    view_button.pressed.connect(_on_view_button_pressed)

func _on_view_button_pressed() -> void:
    view_button.text = "炮台信息已打开"
