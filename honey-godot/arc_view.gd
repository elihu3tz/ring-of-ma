extends Control

func _draw() -> void:
	var c := Vector2(size.x * 0.5, size.y - 25)
	var radius := minf(size.x * 0.38, size.y - 35)
	draw_arc(c, radius, PI, TAU, 15, Color("#efb54d"), 2.0, true)
	for i in range(16):
		var angle := PI + float(i) * PI / 15.0
		var p := c + Vector2(cos(angle), sin(angle)) * radius
		draw_circle(p, 4.0 if i == 0 or i == 15 else 2.0, Color("#f6db89"))
	var font := ThemeDB.fallback_font
	draw_string(font, c + Vector2(-radius - 7, 19), "0", HORIZONTAL_ALIGNMENT_LEFT, -1, 14)
	draw_string(font, c + Vector2(radius - 9, 19), "π", HORIZONTAL_ALIGNMENT_LEFT, -1, 14)
