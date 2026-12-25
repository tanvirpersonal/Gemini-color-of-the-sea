extends Control
# Creative Build Mode HUD & Strategic Controls:
# Top-center ornate "Build Mode" banner, top-left circular compass island minimap,
# top-right "Build Your Pirate Base" objective card, bottom-left interactive controls &
# Creative Mode status strip, bottom-center 10-slot illustrated building dock,
# bottom-right emerald "Build" button, and glowing emerald snap-grid + footprint highlight.

const LABELS := {
	"crew_house": "House",
	"barracks": "Barracks",
	"cargo_vault": "Storage",
	"farm": "Farm",
	"market": "Market",
	"bastion_tower": "Watchtower",
	"palisade_wall": "Wall",
	"fort_gate": "Gate",
	"harbor_dock": "Dock",
	"decor": "Decor",
}

const NAVY := Color(0.06, 0.10, 0.14, 0.92)
const NAVY_DARK := Color(0.04, 0.07, 0.10, 0.96)
const GOLD := Color(0.86, 0.70, 0.36, 0.95)
const GOLD_DIM := Color(0.68, 0.54, 0.28, 0.65)
const GOLD_BRIGHT := Color(1.0, 0.88, 0.48, 1.0)
const CREAM := Color(0.96, 0.93, 0.84, 1.0)
const EMERALD := Color(0.11, 0.46, 0.24, 0.96)
const EMERALD_HI := Color(0.18, 0.62, 0.32, 0.98)
const RED_SOFT := Color(0.86, 0.26, 0.22, 0.95)

var main: Node
var _fingers := {}  # finger id -> Vector2
var _start := Vector2.ZERO
var _travel := 0.0
var _pan_button := 0
var _hover_pos := Vector2(-9999.0, -9999.0)
var _is_touch_drag := false

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false

func _process(delta: float) -> void:
	var kg = main._kingdom
	var on: bool = kg != null and bool(kg.build_mode) and not main._ui.is_open()
	if visible != on:
		visible = on
		_fingers.clear()
		_pan_button = 0
	if kg == null or not kg.build_mode:
		return
	kg.show_people(false)
	var keys := Vector2(Input.get_axis("turn_left", "turn_right"), Input.get_axis("sail_up", "sail_down"))
	if keys != Vector2.ZERO and on:
		kg.pan(-keys * 560.0 * delta)
	if on:
		if Input.is_key_pressed(KEY_Q):
			kg.view_yaw = fposmod(float(kg.view_yaw) - 1.45 * delta, TAU)
		elif Input.is_key_pressed(KEY_E):
			kg.view_yaw = fposmod(float(kg.view_yaw) + 1.45 * delta, TAU)
	kg.apply_view()
	queue_redraw()

func _edges() -> Vector2:
	return main._touch._safe_margins() if main._touch else Vector2.ZERO

# ---------------- RESPONSIVE LAYOUT GEOMETRY ----------------

func _is_touch_layout() -> bool:
	return OS.has_feature("mobile") or size.x < 920.0

func _build_btn_rect() -> Rect2:
	var touch := _is_touch_layout()
	var w := clampf(size.x * 0.135, 134.0, 170.0)
	var h := 52.0 if touch else 46.0
	return Rect2(size.x - w - 18.0 - _edges().y, size.y - h - 12.0, w, h)

func _orbit_rects() -> Array:
	var br := _build_btn_rect()
	var h := 36.0 if _is_touch_layout() else 30.0
	var gap := 6.0
	var bw := (br.size.x - gap) * 0.5
	var y := br.position.y - h - 8.0
	return [
		Rect2(br.position.x, y, bw, h),
		Rect2(br.position.x + bw + gap, y, bw, h),
	]

func _dock_metrics() -> Dictionary:
	var count := 10
	var pad := 8.0
	var gap := 6.0
	var br := _build_btn_rect()
	var right_reserve := br.size.x + 28.0 + _edges().y
	var max_w := maxf(size.x - 360.0, size.x * 0.54)
	if size.x < 960.0:
		max_w = size.x - right_reserve - 166.0 - _edges().x
	var tile := clampf((max_w - pad * 2.0 - gap * float(count - 1)) / float(count), 42.0, 74.0)
	var dock_w := pad * 2.0 + tile * float(count) + gap * float(count - 1)
	var dock_h := tile + 26.0
	var dock_x := clampf((size.x - dock_w) * 0.5, 14.0 + _edges().x, size.x - dock_w - right_reserve)
	var dock_y := size.y - dock_h - 62.0
	if size.y < 520.0:
		dock_y = size.y - dock_h - 48.0
	return {
		"rect": Rect2(dock_x, dock_y, dock_w, dock_h),
		"tile": tile,
		"pad": pad,
		"gap": gap,
		"count": count,
	}

func _slot_rect(i: int, dm: Dictionary) -> Rect2:
	var r: Rect2 = dm.rect
	var tile: float = dm.tile
	var pad: float = dm.pad
	var gap: float = dm.gap
	return Rect2(r.position.x + pad + float(i) * (tile + gap), r.position.y + 8.0, tile, tile + 10.0)

func _controls_card_rect() -> Rect2:
	var touch := _is_touch_layout()
	var w := 152.0 if touch else 146.0
	var row_h := 32.0 if touch else 27.0
	var h := row_h * 5.0 + 13.0
	var y := size.y - h - 62.0
	return Rect2(18.0 + _edges().x, y, w, h)

func _control_rows() -> Array:
	var r := _controls_card_rect()
	var touch := _is_touch_layout()
	var row_h := 32.0 if touch else 27.0
	var labels := [
		["PLACE", "Place", "Tap" if touch else "Click"],
		["ROTATE", "Rotate", "R"],
		["FLIP", "Flip", "F"],
		["REMOVE", "Remove", "X"],
		["CANCEL", "Cancel", "Esc"],
	]
	var out := []
	for i in labels.size():
		var rr := Rect2(r.position.x + 8.0, r.position.y + 7.0 + float(i) * row_h, r.size.x - 16.0, row_h - 2.0)
		out.append({"id": labels[i][0], "label": labels[i][1], "key": labels[i][2], "rect": rr})
	return out

func _status_bar_rect() -> Rect2:
	var w := clampf(size.x * 0.24, 256.0, 304.0)
	return Rect2(18.0 + _edges().x, size.y - 46.0, w, 34.0)

func _banner_rect() -> Rect2:
	var w := clampf(size.x * 0.23, 240.0, 310.0)
	return Rect2((size.x - w) * 0.5, 14.0, w, 46.0)

func _objective_rect() -> Rect2:
	var w := clampf(size.x * 0.22, 232.0, 286.0)
	return Rect2(size.x - w - 18.0 - _edges().y, 16.0, w, 74.0)

func _minimap_center() -> Vector2:
	return Vector2(82.0 + _edges().x, 82.0)

func _point_in_ui(at: Vector2) -> bool:
	var dm := _dock_metrics()
	if (dm.rect as Rect2).grow(4.0).has_point(at):
		return true
	if _build_btn_rect().grow(4.0).has_point(at):
		return true
	for orb in _orbit_rects():
		if (orb as Rect2).grow(3.0).has_point(at):
			return true
	if _controls_card_rect().grow(4.0).has_point(at):
		return true
	if _status_bar_rect().grow(4.0).has_point(at):
		return true
	if _banner_rect().grow(4.0).has_point(at):
		return true
	if _objective_rect().grow(4.0).has_point(at):
		return true
	if at.distance_to(_minimap_center()) <= 72.0:
		return true
	return false

# ---------------- INPUT HANDLING ----------------

func _input(event: InputEvent) -> void:
	if not visible:
		return
	var kg = main._kingdom
	if event is InputEventKey and event.pressed and not event.echo:
		var kc: int = event.physical_keycode if event.physical_keycode != 0 else event.keycode
		match kc:
			KEY_R:
				kg.rotate_blueprint()
				get_viewport().set_input_as_handled()
				return
			KEY_F:
				kg.flip_blueprint()
				get_viewport().set_input_as_handled()
				return
			KEY_X, KEY_DELETE, KEY_BACKSPACE:
				kg.demolish_nearest_structure()
				get_viewport().set_input_as_handled()
				return
			KEY_ESCAPE, KEY_B:
				kg.exit_build_mode()
				get_viewport().set_input_as_handled()
				return
			KEY_SPACE, KEY_ENTER:
				kg.place_current_blueprint()
				get_viewport().set_input_as_handled()
				return
			KEY_Z, KEY_TAB:
				kg.cycle_selected_structure(1)
				get_viewport().set_input_as_handled()
				return
			KEY_1, KEY_2, KEY_3, KEY_4, KEY_5, KEY_6, KEY_7, KEY_8, KEY_9, KEY_0:
				var idx := 9 if kc == KEY_0 else (kc - KEY_1)
				if idx >= 0 and idx < kg.DOCK_ORDER.size():
					kg.select_structure(String(kg.DOCK_ORDER[idx]))
					get_viewport().set_input_as_handled()
					return

	var real_mouse: bool = event is InputEventMouse and event.device != InputEvent.DEVICE_ID_EMULATION
	if real_mouse and event is InputEventMouseButton and event.pressed and event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		kg.zoom_view(0.9 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.1)
		get_viewport().set_input_as_handled()
		return

	if real_mouse and event is InputEventMouseMotion:
		var mpos: Vector2 = make_input_local(event).position
		_hover_pos = mpos
		if _fingers.is_empty() and not _point_in_ui(mpos):
			kg.aim_screen(get_global_transform() * mpos)

	var finger := 100
	var down := false
	var up := false
	var moved := false
	var is_right_pan := false
	if event is InputEventScreenTouch:
		finger = event.index
		down = event.pressed
		up = not event.pressed
		_is_touch_drag = true
	elif event is InputEventScreenDrag:
		finger = event.index
		moved = true
		_is_touch_drag = true
	elif real_mouse and event is InputEventMouseButton and event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE]:
		down = event.pressed
		up = not event.pressed
		_is_touch_drag = false
		if down:
			_pan_button = event.button_index
		is_right_pan = event.button_index != MOUSE_BUTTON_LEFT
	elif real_mouse and event is InputEventMouseMotion and _fingers.has(100):
		moved = true
		is_right_pan = _pan_button != MOUSE_BUTTON_LEFT
	else:
		return

	var at: Vector2 = make_input_local(event).position
	if down:
		get_viewport().set_input_as_handled()
		if not is_right_pan and _press_ui(at):
			return
		if _fingers.is_empty():
			_start = at
			_travel = 0.0
		else:
			_travel = 100.0
		_fingers[finger] = at
	elif moved and _fingers.has(finger):
		var old: Vector2 = _fingers[finger]
		_fingers[finger] = at
		_travel += old.distance_to(at)
		if _fingers.size() == 1:
			if _travel > 6.0 or is_right_pan:
				kg.pan(at - old)
		else:
			for other in _fingers:
				if other != finger:
					var p: Vector2 = _fingers[other]
					var old_dist := old.distance_to(p)
					var new_dist := at.distance_to(p)
					if old_dist > 12.0 and new_dist > 12.0:
						kg.zoom_view(old_dist / new_dist)
						var old_ang := (old - p).angle()
						var new_ang := (at - p).angle()
						var da := wrapf(new_ang - old_ang, -PI, PI)
						kg.view_yaw = fposmod(float(kg.view_yaw) - da, TAU)
					break
	elif up and _fingers.has(finger):
		_fingers.erase(finger)
		var was_left := _pan_button == MOUSE_BUTTON_LEFT or _is_touch_drag
		_pan_button = 0
		if _travel < 12.0 and was_left and not _point_in_ui(_start):
			var screen_pt: Vector2 = get_global_transform() * _start
			if _is_touch_drag:
				# On touchscreens: tap aims the spot; tap again or press green Build button to confirm
				kg.tap_view(screen_pt)
			else:
				# On mouse: click on the ground aims and immediately places!
				if kg.aim_screen(screen_pt):
					kg.place_current_blueprint()

func _press_ui(at: Vector2) -> bool:
	var kg = main._kingdom
	if _build_btn_rect().has_point(at):
		kg.place_current_blueprint()
		return true
	var orbits := _orbit_rects()
	if (orbits[0] as Rect2).has_point(at):
		kg.view_yaw = fposmod(float(kg.view_yaw) - PI * 0.25, TAU)
		main._ambience.spyglass_click(true)
		return true
	if (orbits[1] as Rect2).has_point(at):
		kg.view_yaw = fposmod(float(kg.view_yaw) + PI * 0.25, TAU)
		main._ambience.spyglass_click(true)
		return true
	# Tap inside circular minimap to jump camera focus right to that part of the island
	var mid := _minimap_center()
	var mdist := at.distance_to(mid)
	if mdist <= 58.0:
		var isl: Dictionary = kg.active_build_island()
		if not isl.is_empty():
			var rad := maxf(float(isl.get("radius", 90.0)), 40.0)
			var sc := (56.0 * 0.78) / rad
			var rel := (at - mid) / sc
			var target := Vector3(float(isl.pos.x) + rel.x, 0.0, float(isl.pos.z) + rel.y)
			kg.move_view(target)
			kg._aim_world = kg.view_focus
			kg._has_aim = true
			main._ambience.spyglass_click(true)
		return true
	var dm := _dock_metrics()
	for i in kg.DOCK_ORDER.size():
		if _slot_rect(i, dm).has_point(at):
			kg.select_structure(String(kg.DOCK_ORDER[i]))
			return true
	for row in _control_rows():
		var rr: Rect2 = row.rect
		if rr.has_point(at):
			match String(row.id):
				"PLACE": kg.place_current_blueprint()
				"ROTATE": kg.rotate_blueprint()
				"FLIP": kg.flip_blueprint()
				"REMOVE": kg.demolish_nearest_structure()
				"CANCEL": kg.exit_build_mode()
			return true
	return _point_in_ui(at)

# ---------------- DRAWING PRIMITIVES ----------------

func _panel(r: Rect2, bg := NAVY, border := GOLD, radius := 8, border_w := 2) -> void:
	var box := StyleBoxFlat.new()
	box.bg_color = bg
	box.border_color = border
	box.set_border_width_all(border_w)
	box.set_corner_radius_all(radius)
	box.shadow_color = Color(0.0, 0.0, 0.0, 0.42)
	box.shadow_size = 6
	box.shadow_offset = Vector2(0, 3)
	draw_style_box(box, r)
	if r.size.x > 30.0 and r.size.y > 24.0:
		var inner := r.grow(-3.0)
		draw_rect(inner, Color(border.r, border.g, border.b, 0.18), false, 1.0)

func _text(at: Vector2, text: String, px: int, col := CREAM, centred := false) -> void:
	var font := ThemeDB.fallback_font
	if centred:
		at.x -= font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x * 0.5
	draw_string(font, at + Vector2(1.5, 1.5), text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, Color(0, 0, 0, 0.85))
	draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, px, col)

# ---------------- GLOWING SNAP GRID & FOOTPRINT PAD ----------------

func _draw_ground_grid(kg) -> void:
	var cam: Camera3D = main._camera._camera
	var center: Vector3 = kg.preview_world
	if center == Vector3.ZERO:
		center = kg.view_focus
	var step: float = float(kg.SNAP_GRID)
	var cells := 9
	var half_extent: float = float(cells) * step
	var ok: bool = bool(kg.preview_valid)
	var base_y: float = center.y + 0.14

	# Project soft fading glowing white/mint grid lines around the active placement area
	for i in range(-cells, cells + 1):
		var off: float = float(i) * step
		var fade := clampf(1.0 - absf(float(i)) / float(cells + 1), 0.12, 1.0)
		var col := Color(0.76, 1.0, 0.84, 0.34 * fade) if ok else Color(1.0, 0.58, 0.54, 0.28 * fade)
		var width := 1.4 if posmod(i, 3) == 0 else 1.0
		var a := Vector3(center.x - half_extent, base_y, center.z + off)
		var b := Vector3(center.x + half_extent, base_y, center.z + off)
		var c := Vector3(center.x + off, base_y, center.z - half_extent)
		var d := Vector3(center.x + off, base_y, center.z + half_extent)
		if not cam.is_position_behind(a) and not cam.is_position_behind(b):
			draw_line(cam.unproject_position(a), cam.unproject_position(b), col, width, true)
		if not cam.is_position_behind(c) and not cam.is_position_behind(d):
			draw_line(cam.unproject_position(c), cam.unproject_position(d), col, width, true)

	# Glowing footprint pad directly beneath the green/red holographic structure!
	var spec: Dictionary = kg.CATALOG[kg.selected_type]
	var fp: Vector2 = spec.get("footprint", Vector2(5.0, 5.0))
	var hx: float = fp.x * 0.5 + 0.45
	var hz: float = fp.y * 0.5 + 0.45
	var isl: Dictionary = kg.active_build_island()
	var lpos: Vector3 = center - Vector3(isl.pos) if not isl.is_empty() else Vector3.ZERO
	var yaw: float = float(kg._current_blueprint_yaw(isl, lpos))
	var corners_3d := [
		Vector3(-hx, 0.18, -hz),
		Vector3(hx, 0.18, -hz),
		Vector3(hx, 0.18, hz),
		Vector3(-hx, 0.18, hz),
	]
	var poly := PackedVector2Array()
	for v in corners_3d:
		var wp: Vector3 = center + (v as Vector3).rotated(Vector3.UP, yaw)
		if cam.is_position_behind(wp):
			return
		poly.append(cam.unproject_position(wp))
	if poly.size() == 4:
		var pad_fill := Color(0.16, 1.0, 0.46, 0.24) if ok else Color(1.0, 0.22, 0.20, 0.24)
		var pad_edge := Color(0.36, 1.0, 0.58, 0.96) if ok else Color(1.0, 0.36, 0.32, 0.96)
		draw_colored_polygon(poly, pad_fill)
		var closed := PackedVector2Array([poly[0], poly[1], poly[2], poly[3], poly[0]])
		draw_polyline(closed, Color(pad_edge.r, pad_edge.g, pad_edge.b, 0.35), 6.0, true)
		draw_polyline(closed, pad_edge, 2.4, true)

# ---------------- TOP-CENTER ORNATE BUILD MODE BANNER ----------------

func _draw_banner(kg) -> void:
	var r := _banner_rect()
	var mid_y := r.position.y + r.size.y * 0.5
	# Pointed ribbon endcaps
	var left_tip := PackedVector2Array([
		Vector2(r.position.x - 16.0, mid_y),
		Vector2(r.position.x + 6.0, r.position.y + 4.0),
		Vector2(r.position.x + 6.0, r.end.y - 4.0),
	])
	var right_tip := PackedVector2Array([
		Vector2(r.end.x + 16.0, mid_y),
		Vector2(r.end.x - 6.0, r.position.y + 4.0),
		Vector2(r.end.x - 6.0, r.end.y - 4.0),
	])
	draw_colored_polygon(left_tip, NAVY_DARK)
	draw_colored_polygon(right_tip, NAVY_DARK)
	draw_polyline(PackedVector2Array([left_tip[1], left_tip[0], left_tip[2]]), GOLD, 2.0, true)
	draw_polyline(PackedVector2Array([right_tip[1], right_tip[0], right_tip[2]]), GOLD, 2.0, true)

	_panel(r, NAVY_DARK, GOLD, 10, 2)
	# Crossed golden hammer & tool emblem on left side of banner
	var ic := Vector2(r.position.x + 36.0, mid_y)
	draw_line(ic + Vector2(-11, 11), ic + Vector2(10, -10), Color(0.58, 0.36, 0.16), 4.0, true)
	draw_line(ic + Vector2(11, 11), ic + Vector2(-10, -10), Color(0.58, 0.36, 0.16), 4.0, true)
	draw_line(ic + Vector2(4, -12), ic + Vector2(14, -2), GOLD_BRIGHT, 5.5, true)
	draw_line(ic + Vector2(-14, -2), ic + Vector2(-4, -12), GOLD_BRIGHT, 5.5, true)

	_text(Vector2(r.position.x + r.size.x * 0.5 + 14.0, mid_y + 7.0), "Build Mode", 21, GOLD_BRIGHT, true)

	# Island + Mode subtitle chip directly underneath
	var isl: Dictionary = kg.active_build_island()
	var is_creative: bool = Game.CREATIVE_MODE
	var mode_tag := "Creative Mode (Free)" if is_creative else "Survival Mode"
	var sub := "%s  ·  %s" % [String(isl.get("name", "Island")), mode_tag]
	var sw := ThemeDB.fallback_font.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x + 24.0
	var sr := Rect2(size.x * 0.5 - sw * 0.5, r.end.y + 5.0, sw, 22.0)
	_panel(sr, Color(0.04, 0.08, 0.12, 0.78), GOLD_DIM, 6, 1)
	var sub_col := Color(0.68, 0.96, 0.78) if is_creative else GOLD_BRIGHT
	_text(Vector2(size.x * 0.5, sr.position.y + 15.0), sub, 12, sub_col, true)

# ---------------- TOP-LEFT CIRCULAR COMPASS ISLAND MINIMAP ----------------

func _draw_minimap(kg) -> void:
	var mid := _minimap_center()
	var r := 56.0
	draw_circle(mid, r + 6.0, Color(0.03, 0.06, 0.09, 0.88))
	draw_circle(mid, r, Color(0.07, 0.28, 0.38, 0.96))
	var isl: Dictionary = kg.active_build_island()
	if not isl.is_empty():
		var rad := maxf(float(isl.get("radius", 90.0)), 40.0)
		var sc := (r * 0.78) / rad
		var shore := PackedVector2Array()
		var land := PackedVector2Array()
		for c in main._islands.outline(isl):
			shore.append(mid + (c as Vector2) * sc)
			land.append(mid + (c as Vector2) * sc * 0.72)
		if shore.size() >= 3:
			draw_colored_polygon(shore, Color(0.84, 0.75, 0.52))
			draw_colored_polygon(land, Color(0.26, 0.54, 0.24))
		# Placed structures as golden markers
		var kd: Dictionary = kg.kingdom_for(isl.key)
		for s in kd.get("structures", []):
			var pa: Array = s.get("pos", [0, 0, 0])
			var sp := mid + Vector2(float(pa[0]), float(pa[2])) * sc
			if sp.distance_to(mid) < r - 4.0:
				draw_circle(sp, 2.8, GOLD_BRIGHT)
		# Camera focus white arrow
		var frel := Vector2(kg.view_focus.x - float(isl.pos.x), kg.view_focus.z - float(isl.pos.z)) * sc
		var fp := mid + frel.limit_length(r - 10.0)
		var fwd := Vector2(0.0, -1.0).rotated(float(kg.view_yaw))
		draw_colored_polygon(PackedVector2Array([
			fp + fwd * 8.0,
			fp - fwd * 5.0 + fwd.orthogonal() * 5.0,
			fp - fwd * 5.0 - fwd.orthogonal() * 5.0,
		]), Color.WHITE)
	draw_arc(mid, r, 0.0, TAU, 64, GOLD, 3.5, true)
	draw_arc(mid, r + 4.5, 0.0, TAU, 64, Color(0.32, 0.24, 0.12, 0.85), 2.0, true)
	for pair in [["N", Vector2.UP], ["E", Vector2.RIGHT], ["S", Vector2.DOWN], ["W", Vector2.LEFT]]:
		var p: Vector2 = mid + (pair[1] as Vector2) * (r + 1.0)
		draw_circle(p, 9.5, NAVY_DARK)
		draw_arc(p, 9.5, 0.0, TAU, 18, GOLD_DIM, 1.2, true)
		_text(p + Vector2(0.0, 5.0), String(pair[0]), 13, GOLD_BRIGHT if pair[0] == "N" else CREAM, true)

# ---------------- TOP-RIGHT OBJECTIVE CARD ----------------

func _draw_objective_card(kg) -> void:
	var r := _objective_rect()
	_panel(r, NAVY, GOLD, 8, 2)
	var badge := Vector2(r.position.x + 22.0, r.position.y + 24.0)
	draw_circle(badge, 10.0, GOLD_BRIGHT)
	_text(badge + Vector2(0.0, 5.0), "!", 14, NAVY_DARK, true)
	_text(Vector2(r.position.x + 40.0, r.position.y + 29.0), "Build Your Pirate Base", 15, GOLD_BRIGHT)
	draw_line(Vector2(r.position.x + 12.0, r.position.y + 40.0), Vector2(r.end.x - 12.0, r.position.y + 40.0), GOLD_DIM, 1.0)

	var pop: Dictionary = kg.population_info()
	var houses := int(pop.get("houses", 0))
	var walls := int(pop.get("walls", 0))
	var dt := int(pop.get("docks_towers", 0))
	var total := int(pop.get("total", 0))

	var task := "Construct at least 1 house"
	var prog := "(%d / 1)" % mini(houses, 1)
	var done := false
	if houses >= 1 and walls < 2:
		task = "Build fortification walls"
		prog = "(%d / 2)" % mini(walls, 2)
	elif houses >= 1 and walls >= 2 and dt < 1:
		task = "Build a Dock or Watchtower"
		prog = "(%d / 1)" % mini(dt, 1)
	elif houses >= 1 and walls >= 2 and dt >= 1:
		task = "Pirate Base Thriving!"
		prog = "(%d built)" % total
		done = true

	var dia := Vector2(r.position.x + 20.0, r.position.y + 56.0)
	var dcol := Color(0.32, 0.96, 0.56) if done else GOLD
	draw_colored_polygon(PackedVector2Array([
		dia + Vector2(0, -5), dia + Vector2(5, 0), dia + Vector2(0, 5), dia + Vector2(-5, 0),
	]), dcol)
	_text(Vector2(r.position.x + 32.0, r.position.y + 61.0), task, 13, CREAM)
	var pw := ThemeDB.fallback_font.get_string_size(prog, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
	_text(Vector2(r.end.x - pw - 12.0, r.position.y + 61.0), prog, 13, dcol)

# ---------------- BOTTOM-LEFT CONTROLS LEGEND CARD ----------------

func _draw_controls_card() -> void:
	var r := _controls_card_rect()
	_panel(r, NAVY, GOLD_DIM, 8, 2)
	for row in _control_rows():
		var rr: Rect2 = row.rect
		var hovered := rr.has_point(_hover_pos)
		if hovered:
			draw_rect(rr, Color(0.86, 0.70, 0.36, 0.18))
		var ic := Vector2(rr.position.x + 13.0, rr.position.y + rr.size.y * 0.5)
		var rid := String(row.id)
		match rid:
			"PLACE":
				# Mini mouse icon
				draw_rect(Rect2(ic.x - 5.5, ic.y - 8.0, 11.0, 16.0), CREAM, false, 1.6)
				draw_line(Vector2(ic.x, ic.y - 8.0), Vector2(ic.x, ic.y - 1.0), CREAM, 1.4)
				draw_rect(Rect2(ic.x - 4.5, ic.y - 7.0, 4.0, 6.0), GOLD_BRIGHT)
			"ROTATE":
				draw_arc(ic, 6.5, -PI * 0.8, PI * 0.65, 16, GOLD_BRIGHT, 1.8, true)
				draw_colored_polygon(PackedVector2Array([ic + Vector2(6, -1), ic + Vector2(9, -6), ic + Vector2(2, -5)]), GOLD_BRIGHT)
			"FLIP":
				draw_line(ic + Vector2(-7, 0), ic + Vector2(7, 0), GOLD_BRIGHT, 1.8, true)
				draw_colored_polygon(PackedVector2Array([ic + Vector2(-8, 0), ic + Vector2(-3, -4), ic + Vector2(-3, 4)]), GOLD_BRIGHT)
				draw_colored_polygon(PackedVector2Array([ic + Vector2(8, 0), ic + Vector2(3, -4), ic + Vector2(3, 4)]), GOLD_BRIGHT)
			"REMOVE":
				draw_arc(ic, 6.5, 0.0, TAU, 16, Color(0.95, 0.56, 0.32), 1.6, true)
				draw_line(ic + Vector2(-4, 0), ic + Vector2(4, 0), Color(0.95, 0.56, 0.32), 2.0, true)
			"CANCEL":
				draw_circle(ic, 7.5, RED_SOFT)
				draw_line(ic + Vector2(-3.5, -3.5), ic + Vector2(3.5, 3.5), Color.WHITE, 2.0, true)
				draw_line(ic + Vector2(3.5, -3.5), ic + Vector2(-3.5, 3.5), Color.WHITE, 2.0, true)

		_text(Vector2(rr.position.x + 28.0, rr.position.y + rr.size.y * 0.5 + 5.0), String(row.label), 13, CREAM)
		var key_t := String(row.key)
		var kw := maxf(ThemeDB.fallback_font.get_string_size(key_t, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x + 12.0, 24.0)
		var kr := Rect2(rr.end.x - kw - 2.0, rr.position.y + 3.0, kw, rr.size.y - 6.0)
		_panel(kr, Color(0.11, 0.16, 0.21, 0.95), GOLD_DIM, 4, 1)
		_text(Vector2(kr.get_center().x, kr.get_center().y + 4.0), key_t, 11, CREAM, true)

# ---------------- BOTTOM-LEFT RESOURCE / CREATIVE STATUS BAR ----------------

func _draw_status_bar(kg) -> void:
	var r := _status_bar_rect()
	_panel(r, NAVY_DARK, GOLD_DIM, 8, 2)
	var cy := r.position.y + r.size.y * 0.5
	var pop: Dictionary = kg.population_info()
	var x := r.position.x + 18.0
	var is_creative: bool = Game.CREATIVE_MODE
	var res: Dictionary = kg.res_dict()
	var gold_amt := int(main._adventure.game.data.gold)

	# Gold coin -> FREE in Creative, live balance in Survival
	draw_circle(Vector2(x, cy), 8.5, GOLD_BRIGHT)
	draw_arc(Vector2(x, cy), 5.0, 0.0, TAU, 14, Color(0.55, 0.38, 0.10), 1.4, true)
	var g_txt := "FREE" if is_creative else str(gold_amt)
	_text(Vector2(x + 14.0, cy + 5.0), g_txt, 13, Color(0.45, 1.0, 0.65) if is_creative else GOLD_BRIGHT)
	x += 68.0

	# Wood logs
	draw_rect(Rect2(x - 7.0, cy - 5.0, 14.0, 4.5), Color(0.62, 0.38, 0.18))
	draw_rect(Rect2(x - 6.0, cy + 1.0, 14.0, 4.5), Color(0.50, 0.30, 0.14))
	_text(Vector2(x + 13.0, cy + 5.0), "INF" if is_creative else str(int(res.get("wood", 0))), 12, CREAM)
	x += 54.0

	# Stone
	draw_colored_polygon(PackedVector2Array([
		Vector2(x - 7, cy + 5), Vector2(x - 5, cy - 4), Vector2(x + 2, cy - 6), Vector2(x + 8, cy + 1), Vector2(x + 5, cy + 6),
	]), Color(0.68, 0.70, 0.72))
	_text(Vector2(x + 14.0, cy + 5.0), "INF" if is_creative else str(int(res.get("stone", 0))), 12, CREAM)
	x += 56.0

	# Crew / Population count
	draw_circle(Vector2(x - 3.0, cy - 3.5), 3.6, GOLD_BRIGHT)
	draw_arc(Vector2(x - 3.0, cy + 7.0), 5.5, PI, TAU, 10, GOLD_BRIGHT, 3.0, true)
	draw_circle(Vector2(x + 4.5, cy - 2.0), 3.0, GOLD)
	draw_arc(Vector2(x + 4.5, cy + 7.0), 4.5, PI, TAU, 10, GOLD, 2.5, true)
	_text(Vector2(x + 15.0, cy + 5.0), "%d / %d" % [int(pop.get("pop", 0)), int(pop.get("cap", 100))], 13, CREAM)

# ---------------- BOTTOM-CENTER 10-SLOT BUILDING DOCK ----------------

func _draw_building_icon(type_id: String, c: Vector2, s: float) -> void:
	var roof := Color(0.76, 0.30, 0.17)
	var roof_dark := Color(0.54, 0.19, 0.11)
	var plaster := Color(0.92, 0.86, 0.74)
	var wood := Color(0.54, 0.34, 0.17)
	var wood_dark := Color(0.34, 0.21, 0.10)
	var stone := Color(0.68, 0.66, 0.60)
	var stone_dark := Color(0.45, 0.44, 0.41)
	var grass := Color(0.28, 0.62, 0.24)
	var glow := Color(1.0, 0.82, 0.36)

	match type_id:
		"crew_house":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-14, 2) * s, c + Vector2(2, 11) * s, c + Vector2(15, 3) * s, c + Vector2(15, -5) * s, c + Vector2(-14, -5) * s]), plaster)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-17, -3) * s, c + Vector2(-2, -16) * s, c + Vector2(16, -6) * s, c + Vector2(2, 2) * s]), roof)
			draw_colored_polygon(PackedVector2Array([c + Vector2(2, 2) * s, c + Vector2(16, -6) * s, c + Vector2(16, -2) * s, c + Vector2(2, 5) * s]), roof_dark)
			draw_rect(Rect2(c + Vector2(-6, 1) * s, Vector2(5, 7) * s), wood_dark)
			draw_rect(Rect2(c + Vector2(5, -1) * s, Vector2(5, 5) * s), glow)
		"barracks":
			draw_rect(Rect2(c + Vector2(-16, -6) * s, Vector2(32, 16) * s), stone)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-18, -5) * s, c + Vector2(-9, -14) * s, c + Vector2(0, -5) * s]), roof)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-1, -7) * s, c + Vector2(8, -16) * s, c + Vector2(18, -7) * s]), roof)
			draw_rect(Rect2(c + Vector2(-3, 2) * s, Vector2(6, 8) * s), wood_dark)
			draw_rect(Rect2(c + Vector2(-12, -1) * s, Vector2(4, 4) * s), glow)
			draw_rect(Rect2(c + Vector2(8, -1) * s, Vector2(4, 4) * s), glow)
			draw_line(c + Vector2(8, -16) * s, c + Vector2(8, -21) * s, wood_dark, 2.0)
			draw_colored_polygon(PackedVector2Array([c + Vector2(8, -21) * s, c + Vector2(15, -19) * s, c + Vector2(8, -17) * s]), RED_SOFT)
		"cargo_vault":
			draw_rect(Rect2(c + Vector2(-14, -4) * s, Vector2(28, 15) * s), stone_dark)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-17, -4) * s, c + Vector2(0, -15) * s, c + Vector2(17, -4) * s]), stone)
			draw_rect(Rect2(c + Vector2(-8, 1) * s, Vector2(16, 10) * s), wood)
			draw_rect(Rect2(c + Vector2(-2, 3) * s, Vector2(4, 4) * s), GOLD_BRIGHT)
		"farm":
			# Crop rows + miniature stone windmill
			draw_colored_polygon(PackedVector2Array([c + Vector2(-16, 8) * s, c + Vector2(4, 15) * s, c + Vector2(17, 7) * s, c + Vector2(-2, 0) * s]), grass)
			for row_i in 3:
				var o := float(row_i) * 4.5 * s
				draw_line(c + Vector2(-10, 6) * s + Vector2(o, -o * 0.45), c + Vector2(4, 11) * s + Vector2(o, -o * 0.45), Color(0.18, 0.42, 0.14), 2.2)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-11, 4) * s, c + Vector2(-9, -11) * s, c + Vector2(-3, -11) * s, c + Vector2(-1, 4) * s]), stone)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-11, -11) * s, c + Vector2(-6, -17) * s, c + Vector2(-1, -11) * s]), roof)
			draw_line(c + Vector2(-15, -15) * s, c + Vector2(3, -3) * s, CREAM, 2.2)
			draw_line(c + Vector2(-15, -3) * s, c + Vector2(3, -15) * s, CREAM, 2.2)
		"market":
			# White canvas tent stall
			for px in [-12.0, 12.0]:
				draw_line(c + Vector2(px, -3) * s, c + Vector2(px, 11) * s, wood_dark, 2.5)
			draw_colored_polygon(PackedVector2Array([c + Vector2(-17, -2) * s, c + Vector2(0, -15) * s, c + Vector2(17, -2) * s, c + Vector2(0, 3) * s]), Color(0.95, 0.91, 0.80))
			draw_rect(Rect2(c + Vector2(-10, 4) * s, Vector2(20, 6) * s), wood)
			draw_rect(Rect2(c + Vector2(-6, 0) * s, Vector2(5, 4) * s), Color(0.84, 0.48, 0.22))
			draw_rect(Rect2(c + Vector2(2, 0) * s, Vector2(5, 4) * s), glow)
		"bastion_tower":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-9, 13) * s, c + Vector2(-7, -9) * s, c + Vector2(7, -9) * s, c + Vector2(9, 13) * s]), stone)
			draw_rect(Rect2(c + Vector2(-10, -12) * s, Vector2(20, 4) * s), stone_dark)
			for mx in [-9.0, -3.0, 3.0, 7.0]:
				draw_rect(Rect2(c + Vector2(mx, -16) * s, Vector2(3.5, 4.0) * s), stone)
			draw_circle(c + Vector2(0, -14) * s, 3.2 * s, glow)
		"palisade_wall":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-17, 10) * s, c + Vector2(-17, -6) * s, c + Vector2(17, -10) * s, c + Vector2(17, 6) * s]), stone)
			for i in 4:
				var wx := -15.0 + float(i) * 9.0
				var wy := -10.0 - float(i) * 1.0
				draw_rect(Rect2(c + Vector2(wx, wy) * s, Vector2(5.5, 4.5) * s), stone)
			draw_line(c + Vector2(-17, 2) * s, c + Vector2(17, -2) * s, stone_dark, 1.8)
		"fort_gate":
			draw_rect(Rect2(c + Vector2(-16, -12) * s, Vector2(10, 24) * s), stone)
			draw_rect(Rect2(c + Vector2(6, -12) * s, Vector2(10, 24) * s), stone)
			draw_rect(Rect2(c + Vector2(-16, -12) * s, Vector2(32, 8) * s), stone_dark)
			draw_rect(Rect2(c + Vector2(-6, -3) * s, Vector2(12, 15) * s), wood_dark)
			draw_line(c + Vector2(0, -3) * s, c + Vector2(0, 12) * s, Color(0.15, 0.14, 0.14), 1.6)
			draw_circle(c + Vector2(0, -8) * s, 2.8 * s, glow)
		"harbor_dock":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-17, 4) * s, c + Vector2(6, -10) * s, c + Vector2(17, -4) * s, c + Vector2(-6, 10) * s]), wood)
			for i in 4:
				var p := c + Vector2(-12 + i * 7, 7 - i * 4) * s
				draw_line(p, p + Vector2(0, 8) * s, wood_dark, 2.8)
			draw_line(c + Vector2(-10, 0) * s, c + Vector2(1, 6) * s, wood_dark, 1.5)
			draw_line(c + Vector2(-2, -5) * s, c + Vector2(9, 1) * s, wood_dark, 1.5)
			draw_circle(c + Vector2(12, -8) * s, 2.6 * s, glow)
		"decor":
			# Glowing brass lantern / campfire
			draw_rect(Rect2(c + Vector2(-8, -10) * s, Vector2(16, 20) * s), Color(0.24, 0.18, 0.10))
			draw_rect(Rect2(c + Vector2(-6, -7) * s, Vector2(12, 14) * s), Color(1.0, 0.72, 0.22))
			draw_circle(c + Vector2(0, 0) * s, 4.2 * s, Color(1.0, 0.95, 0.72))
			draw_rect(Rect2(c + Vector2(-9, -13) * s, Vector2(18, 4) * s), GOLD)
			draw_rect(Rect2(c + Vector2(-9, 9) * s, Vector2(18, 4) * s), GOLD)
			draw_arc(c + Vector2(0, -14) * s, 4.0 * s, PI, TAU, 12, GOLD, 2.0, true)

func _draw_dock(kg) -> void:
	var dm := _dock_metrics()
	var r: Rect2 = dm.rect
	_panel(r, NAVY_DARK, GOLD, 10, 2)

	for i in kg.DOCK_ORDER.size():
		var tid := String(kg.DOCK_ORDER[i])
		var sr := _slot_rect(i, dm)
		var active := tid == String(kg.selected_type)
		var hovered := sr.has_point(_hover_pos)
		var tile_bg := Color(0.24, 0.19, 0.08, 0.96) if active else (Color(0.11, 0.17, 0.23, 0.94) if hovered else Color(0.08, 0.13, 0.18, 0.92))
		var tile_border := GOLD_BRIGHT if active else (GOLD if hovered else Color(0.45, 0.38, 0.24, 0.55))
		_panel(sr, tile_bg, tile_border, 7, 3 if active else 1)
		if active:
			draw_rect(sr.grow(2.0), Color(1.0, 0.86, 0.36, 0.32), false, 3.0)
		var icon_center := Vector2(sr.get_center().x, sr.position.y + sr.size.y * 0.42)
		var icon_scale := clampf(sr.size.x / 62.0, 0.72, 1.15)
		_draw_building_icon(tid, icon_center, icon_scale)
		var lbl := String(LABELS.get(tid, tid))
		var font_px := 12 if sr.size.x >= 58.0 else 10
		_text(Vector2(sr.get_center().x, sr.end.y - 6.0), lbl, font_px, GOLD_BRIGHT if active else CREAM, true)

	# Show subtle invalid placement hint or Survival cost badge above dock
	var spec_sel: Dictionary = kg.CATALOG[kg.selected_type]
	var can_pay := bool(kg.can_afford(spec_sel.cost))
	if not bool(kg.preview_valid) and String(kg.preview_reason) != "":
		var msg := String(kg.preview_reason)
		var mw := ThemeDB.fallback_font.get_string_size(msg, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x + 28.0
		var mr := Rect2(r.get_center().x - mw * 0.5, r.position.y - 32.0, mw, 26.0)
		_panel(mr, Color(0.28, 0.07, 0.07, 0.92), RED_SOFT, 6, 1)
		_text(Vector2(mr.get_center().x, mr.position.y + 17.0), msg, 13, Color(1.0, 0.88, 0.84), true)
	elif not Game.CREATIVE_MODE:
		var cmsg := "%s: %s" % [String(spec_sel.name), String(kg.cost_text(spec_sel.cost))]
		var cw := ThemeDB.fallback_font.get_string_size(cmsg, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x + 24.0
		var cr := Rect2(r.get_center().x - cw * 0.5, r.position.y - 30.0, cw, 24.0)
		_panel(cr, NAVY_DARK if can_pay else Color(0.28, 0.09, 0.08, 0.92), GOLD_DIM if can_pay else RED_SOFT, 6, 1)
		_text(Vector2(cr.get_center().x, cr.position.y + 16.0), cmsg, 12, GOLD_BRIGHT if can_pay else Color(1.0, 0.78, 0.74), true)

# ---------------- BOTTOM-RIGHT CAMERA ORBIT & EMERALD BUILD BUTTON ----------------

func _draw_orbit_buttons() -> void:
	var orbits := _orbit_rects()
	var dirs := [-1.0, 1.0]
	var labels := ["Q", "E"]
	for i in 2:
		var r: Rect2 = orbits[i]
		var hovered := r.has_point(_hover_pos)
		_panel(r, Color(0.11, 0.17, 0.23, 0.94) if hovered else NAVY, GOLD_BRIGHT if hovered else GOLD_DIM, 7, 1)
		var c := r.get_center()
		var d: float = dirs[i]
		# Curved orbit arrow icon
		draw_arc(c + Vector2(-d * 4.0, 0.0), 6.5, -PI * 0.75 if d > 0 else -PI * 0.25, PI * 0.55 if d > 0 else PI * 1.15, 12, GOLD_BRIGHT, 1.8, true)
		var tip := c + Vector2(d * 6.0, 0.0)
		draw_colored_polygon(PackedVector2Array([
			tip,
			tip + Vector2(-d * 6.0, -4.5),
			tip + Vector2(-d * 6.0, 4.5),
		]), GOLD_BRIGHT)
		if not _is_touch_layout():
			_text(Vector2(r.end.x - 10.0 if d > 0 else r.position.x + 10.0, c.y + 4.0), labels[i], 10, Color(0.84, 0.80, 0.68, 0.85), true)

func _draw_build_button(kg) -> void:
	var r := _build_btn_rect()
	var can_pay := bool(kg.can_afford(kg.CATALOG[kg.selected_type].cost))
	var ok := bool(kg.preview_valid) and can_pay
	var hovered := r.has_point(_hover_pos)
	var bg := (EMERALD_HI if hovered else EMERALD) if ok else Color(0.26, 0.16, 0.16, 0.90)
	var border := GOLD_BRIGHT if ok else Color(0.75, 0.36, 0.32, 0.85)
	_panel(r, bg, border, 10, 2)
	# Subtle glossy top bar
	if ok:
		draw_rect(Rect2(r.position.x + 5.0, r.position.y + 4.0, r.size.x - 10.0, r.size.y * 0.36), Color(1.0, 1.0, 1.0, 0.09))
	# Crisp checkmark icon + "Build"
	var cy := r.position.y + r.size.y * 0.5
	var cx := r.position.x + 30.0
	var check_col := Color(0.76, 1.0, 0.62) if ok else Color(1.0, 0.65, 0.60)
	draw_polyline(PackedVector2Array([
		Vector2(cx - 8.0, cy),
		Vector2(cx - 2.0, cy + 7.0),
		Vector2(cx + 10.0, cy - 7.0),
	]), check_col, 3.6, true)
	var lbl := "Build" if can_pay else "Need Res"
	_text(Vector2(r.position.x + r.size.x * 0.5 + 14.0, cy + 7.0), lbl, 19 if can_pay else 15, CREAM if ok else Color(1.0, 0.82, 0.80), true)

func _draw() -> void:
	var kg = main._kingdom
	if kg == null or not bool(kg.build_mode):
		return
	_draw_ground_grid(kg)
	_draw_minimap(kg)
	_draw_banner(kg)
	_draw_objective_card(kg)
	_draw_controls_card()
	_draw_status_bar(kg)
	_draw_dock(kg)
	_draw_orbit_buttons()
	_draw_build_button(kg)
