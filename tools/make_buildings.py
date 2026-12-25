# Generates 10 mobile-optimized, detailed 3D Caribbean pirate base building GLBs
# for Color of the Sea (Godot 4.8 + Android GL Compatibility).
# Run from repo root:
#   .local_tools/bin/blender -b --factory-startup --python-exit-code 1 -P tools/make_buildings.py
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

assert bpy.app.version >= (5, 0, 0), f"Expected Blender 5.x, got {bpy.app.version_string}"

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "models", "buildings")
os.makedirs(OUT, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for item in list(col):
            if item.users == 0:
                col.remove(item)


def make_mat(name, rgba, rough=0.84, metal=0.0, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return m


def palette():
    return {
        "stone":      make_mat("StoneMasonry",   (0.54, 0.52, 0.48), rough=0.90),
        "stone_dark": make_mat("StoneDark",      (0.38, 0.37, 0.34), rough=0.92),
        "cobble":     make_mat("CobbleApron",    (0.47, 0.44, 0.39), rough=0.94),
        "stucco":     make_mat("ColonialStucco", (0.86, 0.79, 0.66), rough=0.88),
        "wood":       make_mat("WeatheredWood",  (0.40, 0.25, 0.13), rough=0.86),
        "wood_dark":  make_mat("DarkTimber",     (0.24, 0.14, 0.08), rough=0.88),
        "wood_light": make_mat("PlankWood",      (0.55, 0.37, 0.20), rough=0.84),
        "roof":       make_mat("TerracottaRoof", (0.64, 0.24, 0.14), rough=0.82),
        "roof_dark":  make_mat("RoofRidge",      (0.46, 0.16, 0.09), rough=0.86),
        "slate":      make_mat("FortSlate",      (0.26, 0.30, 0.34), rough=0.84),
        "iron":       make_mat("WroughtIron",    (0.17, 0.18, 0.20), rough=0.48, metal=0.72),
        "brass":      make_mat("BrassTrim",      (0.84, 0.64, 0.24), rough=0.35, metal=0.82),
        "canvas":     make_mat("SailCanvas",     (0.92, 0.87, 0.76), rough=0.92),
        "crimson":    make_mat("PirateCrimson",  (0.72, 0.13, 0.11), rough=0.82),
        "teal":       make_mat("BannerTeal",     (0.12, 0.44, 0.48), rough=0.82),
        "soil":       make_mat("RichSoil",       (0.30, 0.20, 0.12), rough=0.96),
        "crop":       make_mat("LushCrop",       (0.24, 0.56, 0.18), rough=0.85),
        "crop_gold":  make_mat("GoldenCrop",     (0.78, 0.64, 0.22), rough=0.85),
        "glow":       make_mat("WarmWindow",     (1.00, 0.80, 0.40), rough=0.35, emission=(1.00, 0.72, 0.26), emission_strength=2.2),
        "ember":      make_mat("FireEmber",      (1.00, 0.46, 0.12), rough=0.30, emission=(1.00, 0.42, 0.08), emission_strength=3.2),
        "flame":      make_mat("TorchFlame",     (1.00, 0.78, 0.24), rough=0.20, emission=(1.00, 0.65, 0.16), emission_strength=3.8),
    }


def add_box(bm, size, center=(0, 0, 0), rot=(0, 0, 0), bevel=0.0):
    mat = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*size, 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
    verts = ret["verts"]
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", clamp_overlap=True)
    return verts


def add_cyl(bm, r1, r2, h, segs=10, center=(0, 0, 0), rot=(0, 0, 0), cap=True):
    mat = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs,
        radius1=r1, radius2=r2, depth=h, matrix=mat,
    )
    return ret["verts"]


def add_pitched_roof(bm, width, depth, ridge_h, center_z, overhang=0.45):
    """Creates a clean gabled roof prism along X (ridge parallel to X)."""
    hw = width * 0.5 + overhang
    hd = depth * 0.5 + overhang
    v0 = bm.verts.new((-hw, -hd, center_z))
    v1 = bm.verts.new((hw, -hd, center_z))
    v2 = bm.verts.new((hw, hd, center_z))
    v3 = bm.verts.new((-hw, hd, center_z))
    r0 = bm.verts.new((-hw, 0.0, center_z + ridge_h))
    r1 = bm.verts.new((hw, 0.0, center_z + ridge_h))
    bm.faces.new((v0, v1, r1, r0))
    bm.faces.new((v2, v3, r0, r1))
    bm.faces.new((v0, r0, v3))
    bm.faces.new((v1, v2, r1))
    bm.faces.new((v3, v2, v1, v0))


def add_hip_roof(bm, width, depth, top_w, top_d, h, center_z):
    hw = width * 0.5
    hd = depth * 0.5
    tw = max(top_w * 0.5, 0.02)
    td = max(top_d * 0.5, 0.02)
    b0 = bm.verts.new((-hw, -hd, center_z))
    b1 = bm.verts.new((hw, -hd, center_z))
    b2 = bm.verts.new((hw, hd, center_z))
    b3 = bm.verts.new((-hw, hd, center_z))
    t0 = bm.verts.new((-tw, -td, center_z + h))
    t1 = bm.verts.new((tw, -td, center_z + h))
    t2 = bm.verts.new((tw, td, center_z + h))
    t3 = bm.verts.new((-tw, td, center_z + h))
    bm.faces.new((b0, b1, t1, t0))
    bm.faces.new((b1, b2, t2, t1))
    bm.faces.new((b2, b3, t3, t2))
    bm.faces.new((b3, b0, t0, t3))
    bm.faces.new((t0, t1, t2, t3))
    bm.faces.new((b3, b2, b1, b0))


class MultiMatBuilder:
    """Packs multiple PBR materials into ONE clean single-draw-call-friendly Mesh object."""
    def __init__(self, name, mats):
        self.name = name
        self.mats = mats
        self.bms = {}

    def bm(self, mat_key):
        if mat_key not in self.bms:
            self.bms[mat_key] = bmesh.new()
        return self.bms[mat_key]

    def build(self, parent=None, location=(0, 0, 0), rotation=(0, 0, 0)):
        merged = bmesh.new()
        mat_list = []
        for idx, (mkey, src) in enumerate(self.bms.items()):
            bmesh.ops.recalc_face_normals(src, faces=src.faces)
            mat_list.append(self.mats[mkey])
            vmap = {}
            for v in src.verts:
                vmap[v.index] = merged.verts.new(v.co)
            for f in src.faces:
                try:
                    nf = merged.faces.new([vmap[v.index] for v in f.verts])
                    nf.material_index = idx
                except ValueError:
                    pass
            src.free()
        me = bpy.data.meshes.new(self.name)
        merged.to_mesh(me)
        merged.free()
        for m in mat_list:
            me.materials.append(m)
        ob = bpy.data.objects.new(self.name, me)
        ob.location = location
        ob.rotation_euler = rotation
        bpy.context.scene.collection.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        return ob


def add_empty(name, parent, location=(0, 0, 0), rotation=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    ob.location = location
    ob.rotation_euler = rotation
    bpy.context.scene.collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def add_window(mb, center, size=(0.78, 0.14, 0.92), rot=(0, 0, 0)):
    add_box(mb.bm("glow"), size, center, rot)
    # Mullion frame
    w, d, h = size
    add_box(mb.bm("wood_dark"), (w + 0.14, d + 0.06, 0.10), (center[0], center[1], center[2] + h * 0.5), rot)
    add_box(mb.bm("wood_dark"), (w + 0.16, d + 0.08, 0.12), (center[0], center[1], center[2] - h * 0.5), rot)
    add_box(mb.bm("wood_dark"), (0.09, d + 0.05, h), center, rot)
    add_box(mb.bm("wood_dark"), (w, d + 0.05, 0.08), center, rot)


def add_barrel(mb, center, scale=1.0):
    add_cyl(mb.bm("wood"), 0.28 * scale, 0.28 * scale, 0.72 * scale, 8, (center[0], center[1], center[2] + 0.36 * scale))
    for dz in (0.18, 0.54):
        add_cyl(mb.bm("iron"), 0.295 * scale, 0.295 * scale, 0.06 * scale, 8, (center[0], center[1], center[2] + dz * scale))


def add_crate(mb, center, size=0.68, yaw=0.0):
    add_box(mb.bm("wood_light"), (size, size, size), (center[0], center[1], center[2] + size * 0.5), (0, 0, yaw), bevel=0.03)
    add_box(mb.bm("wood_dark"), (size + 0.04, 0.08, size + 0.02), (center[0], center[1], center[2] + size * 0.5), (0, 0, yaw))


def add_brazier_flame(name, mats, parent, location):
    mb = MultiMatBuilder(name, mats)
    add_cyl(mb.bm("flame"), 0.20, 0.02, 0.52, 6, (0, 0, 0.26))
    add_cyl(mb.bm("ember"), 0.24, 0.08, 0.28, 6, (0.05, -0.04, 0.14), (0.15, 0.1, 0))
    return mb.build(parent=parent, location=location)


def export_glb(filename):
    path = os.path.join(OUT, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    kb = os.path.getsize(path) / 1024.0
    print(f"Exported {filename} ({kb:.1f} KB)")


# ---------------- 1. HOUSE (crew_house) ----------------
def build_crew_house():
    clear_scene()
    mats = palette()
    root = add_empty("CrewHouse", None)
    mb = MultiMatBuilder("HouseMesh", mats)

    # Leveled stone plinth + deep foundation skirt
    add_box(mb.bm("stone_dark"), (5.8, 4.9, 1.35), (0, 0, -0.45), bevel=0.06)
    add_box(mb.bm("cobble"), (6.3, 5.4, 0.22), (0, 0, 0.08), bevel=0.04)

    # Lower stone masonry & upper stucco walls
    add_box(mb.bm("stone"), (5.2, 4.0, 1.15), (0, 0.25, 0.72))
    add_box(mb.bm("stucco"), (5.05, 3.88, 1.75), (0, 0.25, 2.10))

    # Half-timber framing beams
    for sx in (-2.55, 0.0, 2.55):
        for sy in (-1.68, 2.18):
            add_box(mb.bm("wood_dark"), (0.20, 0.20, 2.82), (sx, sy, 1.56))
    for sy in (-1.68, 2.18):
        add_box(mb.bm("wood_dark"), (5.28, 0.22, 0.18), (0, sy, 1.28))
        add_box(mb.bm("wood_dark"), (5.28, 0.22, 0.18), (0, sy, 2.94))

    # Terracotta pitched roof + ridge cap + dormer
    add_pitched_roof(mb.bm("roof"), 5.2, 4.0, 1.75, 2.95, overhang=0.52)
    add_box(mb.bm("roof_dark"), (6.35, 0.30, 0.24), (0, 0.25, 4.72))
    # Front timber dormer
    add_box(mb.bm("stucco"), (1.35, 1.0, 0.95), (0, -1.25, 3.62))
    add_pitched_roof(mb.bm("roof_dark"), 1.45, 1.1, 0.55, 4.08, overhang=0.18)
    add_window(mb, (0, -1.78, 3.60), (0.62, 0.10, 0.58))

    # Stone chimney on right side
    add_box(mb.bm("stone"), (0.85, 0.85, 4.35), (1.85, 1.15, 2.95), bevel=0.04)
    add_box(mb.bm("stone_dark"), (1.02, 1.02, 0.22), (1.85, 1.15, 5.18))

    # Front porch deck, overhang & oak door
    add_box(mb.bm("wood"), (3.6, 1.15, 0.22), (0, -2.12, 0.26))
    add_box(mb.bm("wood_dark"), (0.95, 0.16, 1.85), (0, -1.72, 1.22))
    add_box(mb.bm("brass"), (0.14, 0.08, 0.14), (0.30, -1.80, 1.12))
    for px in (-1.55, 1.55):
        add_box(mb.bm("wood_dark"), (0.18, 0.18, 2.15), (px, -2.55, 1.35))
    add_box(mb.bm("roof"), (3.9, 1.35, 0.16), (0, -2.18, 2.48), (-0.28, 0, 0))

    # Glowing mullioned windows
    for wx in (-1.45, 1.45):
        add_window(mb, (wx, -1.73, 1.98), (0.76, 0.12, 0.86))
        add_window(mb, (wx, 2.22, 1.98), (0.76, 0.12, 0.86))
    add_window(mb, (-2.56, 0.25, 1.98), (0.12, 0.82, 0.86))

    # Porch props: barrel & crate
    add_barrel(mb, (-2.05, -2.05, 0.20), 0.95)
    add_crate(mb, (2.05, -2.05, 0.20), 0.62, 0.22)

    mb.build(parent=root)
    add_empty("ChimneyTop", root, (1.85, 1.15, 5.35))
    export_glb("crew_house.glb")


# ---------------- 2. BARRACKS (barracks) ----------------
def build_barracks():
    clear_scene()
    mats = palette()
    root = add_empty("Barracks", None)
    mb = MultiMatBuilder("BarracksMesh", mats)

    # Grand stone plinth + courtyard steps
    add_box(mb.bm("stone_dark"), (7.8, 5.8, 1.45), (0, 0, -0.45), bevel=0.06)
    add_box(mb.bm("cobble"), (8.3, 6.3, 0.24), (0, 0, 0.10), bevel=0.04)

    # Ground-floor fortified stone hall + upper timbered story
    add_box(mb.bm("stone"), (7.2, 4.8, 2.35), (0, 0.15, 1.35), bevel=0.04)
    add_box(mb.bm("stucco"), (7.45, 5.05, 1.95), (0, 0.15, 3.45))

    # Timber trusses & corner pilasters
    for sx in (-3.72, -1.85, 0.0, 1.85, 3.72):
        for sy in (-2.38, 2.68):
            add_box(mb.bm("wood_dark"), (0.22, 0.22, 2.02), (sx, sy, 3.45))
    add_box(mb.bm("wood_dark"), (7.65, 5.25, 0.22), (0, 0.15, 2.50))
    add_box(mb.bm("wood_dark"), (7.65, 5.25, 0.22), (0, 0.15, 4.44))

    # Main terracotta hip roof + center watch cupola
    add_hip_roof(mb.bm("roof"), 8.25, 5.75, 4.2, 0.35, 1.95, 4.45)
    add_box(mb.bm("roof_dark"), (4.5, 0.34, 0.24), (0, 0.15, 6.42))

    # Front stone arched portico & double garrison doors
    add_box(mb.bm("stone_dark"), (2.6, 1.15, 2.55), (0, -2.55, 1.45), bevel=0.04)
    add_box(mb.bm("wood_dark"), (1.65, 0.20, 2.05), (0, -2.92, 1.25))
    add_box(mb.bm("iron"), (1.68, 0.24, 0.12), (0, -2.94, 0.85))
    add_box(mb.bm("iron"), (1.68, 0.24, 0.12), (0, -2.94, 1.70))

    # Windows on both floors
    for wx in (-2.45, 2.45):
        add_window(mb, (wx, -2.28, 1.50), (0.82, 0.14, 0.92))
        add_window(mb, (wx, -2.42, 3.45), (0.86, 0.14, 0.92))
        add_window(mb, (wx, 2.70, 3.45), (0.86, 0.14, 0.92))
    add_window(mb, (0, -2.42, 3.45), (0.95, 0.14, 0.92))

    # Twin banner poles on roof crest
    for bx in (-2.2, 2.2):
        add_cyl(mb.bm("wood_dark"), 0.08, 0.06, 2.6, 8, (bx, 0.15, 7.5))
        add_cyl(mb.bm("brass"), 0.13, 0.04, 0.22, 8, (bx, 0.15, 8.85))

    # Braziers flanking front gate + crates
    for bx in (-1.65, 1.65):
        add_cyl(mb.bm("iron"), 0.22, 0.30, 0.88, 8, (bx, -3.0, 0.62))
    add_barrel(mb, (-3.1, -2.7, 0.22), 1.0)
    add_crate(mb, (3.1, -2.7, 0.22), 0.72, -0.25)

    mb.build(parent=root)
    # Animated pennant pivots & torch flames
    for idx, bx in enumerate((-2.2, 2.2)):
        piv = add_empty(f"FlagPivot_{idx}", root, (bx + 0.06, 0.15, 8.25))
        fb = MultiMatBuilder(f"FlagMesh_{idx}", mats)
        add_box(fb.bm("crimson"), (1.25, 0.06, 0.72), (0.62, 0, 0))
        add_box(fb.bm("brass"), (0.28, 0.08, 0.28), (0.58, 0, 0))
        fb.build(parent=piv)
    for idx, bx in enumerate((-1.65, 1.65)):
        add_brazier_flame(f"Flame_{idx}", mats, root, (bx, -3.0, 1.06))
    add_empty("ChimneyTop", root, (2.6, 1.8, 5.8))
    export_glb("barracks.glb")


# ---------------- 3. STORAGE (cargo_vault) ----------------
def build_cargo_vault():
    clear_scene()
    mats = palette()
    root = add_empty("CargoVault", None)
    mb = MultiMatBuilder("StorageMesh", mats)

    # Plinth
    add_box(mb.bm("stone_dark"), (4.9, 4.1, 1.35), (0, 0, -0.45), bevel=0.05)
    add_box(mb.bm("cobble"), (5.4, 4.6, 0.22), (0, 0, 0.08), bevel=0.04)

    # Sturdy stone warehouse walls & heavy timber braces
    add_box(mb.bm("stone"), (4.5, 3.6, 2.65), (0, 0.15, 1.50), bevel=0.04)
    for sx in (-2.28, 2.28):
        for sy in (-1.68, 1.98):
            add_box(mb.bm("stone_dark"), (0.36, 0.36, 2.75), (sx, sy, 1.52))

    # Slate gable roof + loading crane beam
    add_pitched_roof(mb.bm("slate"), 4.6, 3.7, 1.55, 2.82, overhang=0.45)
    add_box(mb.bm("wood_dark"), (5.6, 0.26, 0.22), (0, 0.15, 4.38))
    # Crane hoist jib sticking out over front doors
    add_box(mb.bm("wood_dark"), (0.20, 1.45, 0.20), (0, -2.15, 3.55))
    add_cyl(mb.bm("iron"), 0.04, 0.04, 0.85, 6, (0, -2.65, 3.08))
    add_crate(mb, (0, -2.65, 2.08), 0.56, 0.12)

    # Wide iron-strapped double cargo doors
    add_box(mb.bm("wood"), (2.10, 0.18, 2.15), (0, -1.68, 1.28))
    for hz in (0.75, 1.32, 1.88):
        add_box(mb.bm("iron"), (2.14, 0.22, 0.10), (0, -1.70, hz))
    add_box(mb.bm("brass"), (0.26, 0.12, 0.30), (0, -1.78, 1.30))

    # Side ventilation shutters + stacked cargo crates & barrels outside
    add_window(mb, (-2.28, 0.15, 2.10), (0.12, 0.72, 0.55))
    add_window(mb, (2.28, 0.15, 2.10), (0.12, 0.72, 0.55))
    add_crate(mb, (-1.85, -2.15, 0.20), 0.74, 0.15)
    add_crate(mb, (-1.75, -2.12, 0.94), 0.52, -0.35)
    add_barrel(mb, (1.75, -2.05, 0.20), 1.0)
    add_barrel(mb, (2.28, -1.85, 0.20), 0.92)

    mb.build(parent=root)
    export_glb("cargo_vault.glb")


# ---------------- 4. FARM (farm — windmill + crop beds!) ----------------
def build_farm():
    clear_scene()
    mats = palette()
    root = add_empty("IslandFarm", None)
    mb = MultiMatBuilder("FarmMesh", mats)

    # Wide leveled farm pad
    add_box(mb.bm("stone_dark"), (6.8, 5.8, 1.35), (0, 0, -0.45), bevel=0.05)
    add_box(mb.bm("cobble"), (7.1, 6.1, 0.20), (0, 0, 0.08), bevel=0.04)

    # Octagonal tapered stone-and-timber Windmill Tower (left side)
    mx, my = -1.75, 0.45
    add_cyl(mb.bm("stone"), 1.55, 1.25, 2.25, 8, (mx, my, 1.28))
    add_cyl(mb.bm("wood"), 1.26, 0.96, 2.65, 8, (mx, my, 3.68))
    add_cyl(mb.bm("roof"), 1.18, 0.08, 1.45, 8, (mx, my, 5.70))
    add_box(mb.bm("wood_dark"), (0.78, 0.18, 1.45), (mx, my - 1.38, 0.92))
    add_window(mb, (mx, my - 1.08, 3.20), (0.56, 0.14, 0.66))
    # Horizontal axle hub protruding forward (-Y)
    add_cyl(mb.bm("wood_dark"), 0.20, 0.18, 0.85, 8, (mx, my - 1.18, 4.55), (math.pi * 0.5, 0, 0))

    # Two raised timber-framed tropical crop beds (right side)
    for idx, cy in enumerate((-1.25, 1.15)):
        cx = 1.55
        add_box(mb.bm("wood"), (3.15, 2.05, 0.36), (cx, cy, 0.34))
        add_box(mb.bm("soil"), (2.88, 1.78, 0.32), (cx, cy, 0.39))
        # Rows of lush crops & golden grain tufts
        crop_key = "crop" if idx == 0 else "crop_gold"
        for rx in (-1.05, -0.35, 0.35, 1.05):
            for ry in (-0.52, 0.0, 0.52):
                add_cyl(mb.bm(crop_key), 0.24, 0.08, 0.46, 6, (cx + rx, cy + ry, 0.72))

    # Timber garden fence posts along right & back edges
    for fx in (-0.2, 1.55, 3.25):
        add_box(mb.bm("wood_dark"), (0.14, 0.14, 0.95), (fx, 2.65, 0.62))
    add_box(mb.bm("wood_light"), (3.55, 0.08, 0.10), (1.52, 2.65, 0.85))
    add_box(mb.bm("wood_light"), (3.55, 0.08, 0.10), (1.52, 2.65, 0.50))
    add_barrel(mb, (-0.15, -1.95, 0.20), 0.95)
    mb.build(parent=root)

    # Dedicated rotating WindmillBlades pivot (rotates around local Y in Blender -> Z in Godot)
    blades = add_empty("WindmillBlades", root, (mx, my - 1.52, 4.55))
    wb = MultiMatBuilder("WindmillBladesMesh", mats)
    add_cyl(wb.bm("iron"), 0.24, 0.22, 0.28, 8, (0, 0, 0), (math.pi * 0.5, 0, 0))
    for i in range(4):
        ang = i * (math.pi * 0.5)
        ca, sa = math.cos(ang), math.sin(ang)
        # Main spar
        add_box(wb.bm("wood_dark"), (0.12, 0.10, 2.55), (sa * 1.28, 0.0, ca * 1.28), (0, ang, 0))
        # Canvas sail panel offset to one side of spar
        ox = sa * 1.45 + ca * 0.34
        oz = ca * 1.45 - sa * 0.34
        add_box(wb.bm("canvas"), (0.58, 0.05, 1.92), (ox, -0.05, oz), (0, ang, 0))
    wb.build(parent=blades)
    export_glb("farm.glb")


# ---------------- 5. MARKET (market) ----------------
def build_market():
    clear_scene()
    mats = palette()
    root = add_empty("PirateMarket", None)
    mb = MultiMatBuilder("MarketMesh", mats)

    # Cobblestone bazaar pad
    add_box(mb.bm("stone_dark"), (5.3, 5.3, 1.30), (0, 0, -0.45), bevel=0.05)
    add_box(mb.bm("cobble"), (5.6, 5.6, 0.22), (0, 0, 0.08), bevel=0.04)

    # 4 corner timber posts + crossbeams
    for sx in (-2.05, 2.05):
        for sy in (-1.95, 1.95):
            add_box(mb.bm("wood_dark"), (0.20, 0.20, 2.95), (sx, sy, 1.62))
    add_box(mb.bm("wood"), (4.35, 0.16, 0.16), (0, -1.95, 3.00))
    add_box(mb.bm("wood"), (4.35, 0.16, 0.16), (0, 1.95, 3.00))

    # Striped peaked canvas bazaar canopy (alternating cream & crimson panels!)
    add_hip_roof(mb.bm("canvas"), 4.95, 4.75, 0.22, 0.22, 1.45, 3.02)
    for stripe_x in (-1.35, 0.0, 1.35):
        add_box(mb.bm("crimson"), (0.62, 4.82, 0.08), (stripe_x, 0.0, 3.72))
    add_cyl(mb.bm("brass"), 0.14, 0.03, 0.45, 8, (0, 0, 4.68))

    # Merchant trading counters (L-shaped stall) + cloth runner
    add_box(mb.bm("wood_light"), (3.5, 0.88, 0.96), (0, -1.25, 0.68), bevel=0.03)
    add_box(mb.bm("teal"), (1.8, 0.94, 0.08), (-0.4, -1.25, 1.18))
    # Display goods: gold chest, spice bowls, barrels & crates
    add_box(mb.bm("brass"), (0.58, 0.38, 0.36), (-0.55, -1.25, 1.38), bevel=0.03)
    add_cyl(mb.bm("crimson"), 0.20, 0.24, 0.22, 8, (0.45, -1.22, 1.28))
    add_cyl(mb.bm("crop_gold"), 0.20, 0.24, 0.22, 8, (0.98, -1.22, 1.28))
    add_barrel(mb, (-1.65, 1.25, 0.20), 1.0)
    add_barrel(mb, (-1.05, 1.42, 0.20), 0.90)
    add_crate(mb, (1.45, 1.15, 0.20), 0.78, 0.18)
    add_crate(mb, (1.50, 1.12, 0.98), 0.54, -0.22)

    # Hanging lantern under front beam
    add_cyl(mb.bm("iron"), 0.03, 0.03, 0.42, 6, (1.75, -1.95, 2.75))
    add_cyl(mb.bm("glow"), 0.14, 0.14, 0.28, 6, (1.75, -1.95, 2.40))
    mb.build(parent=root)

    # Animated bunting pennant strip along front eave
    bunt = add_empty("AwningBunting", root, (0, -2.38, 2.98))
    bb = MultiMatBuilder("BuntingMesh", mats)
    for i, bx in enumerate((-1.8, -1.2, -0.6, 0.0, 0.6, 1.2, 1.8)):
        col = "crimson" if i % 2 == 0 else ("brass" if i % 3 == 0 else "teal")
        add_cyl(bb.bm(col), 0.20, 0.02, 0.36, 3, (bx, 0, -0.18), (math.pi, 0, 0))
    bb.build(parent=bunt)
    export_glb("market.glb")


# ---------------- 6. WATCHTOWER (bastion_tower) ----------------
def build_bastion_tower():
    clear_scene()
    mats = palette()
    root = add_empty("Watchtower", None)
    mb = MultiMatBuilder("TowerMesh", mats)

    # Buttressed stone foundation
    add_box(mb.bm("stone_dark"), (4.7, 4.7, 1.50), (0, 0, -0.45), bevel=0.06)
    add_box(mb.bm("cobble"), (5.0, 5.0, 0.22), (0, 0, 0.08), bevel=0.04)

    # Tapered ashlar stone shaft (6.2m tall)
    add_cyl(mb.bm("stone"), 2.35, 1.88, 6.20, 4, (0, 0, 3.25), (0, 0, math.pi * 0.25))
    # Stone quoins / corner buttresses
    for sx in (-1.45, 1.45):
        for sy in (-1.45, 1.45):
            add_box(mb.bm("stone_dark"), (0.55, 0.55, 2.40), (sx, sy, 1.35))

    # Arched oak door + arrow slits
    add_box(mb.bm("wood_dark"), (1.05, 0.20, 1.90), (0, -1.58, 1.12))
    add_window(mb, (0, -1.42, 4.35), (0.58, 0.14, 0.85))
    add_window(mb, (0, 1.42, 4.35), (0.58, 0.14, 0.85))

    # Corbeled stone lookout gallery & timber belfry crown
    add_box(mb.bm("stone_dark"), (4.15, 4.15, 0.45), (0, 0, 6.45), bevel=0.05)
    add_box(mb.bm("wood"), (3.95, 3.95, 0.16), (0, 0, 6.72))
    # Crenellated stone merlons around parapet
    for s in (-1.82, 1.82):
        for off in (-1.35, 0.0, 1.35):
            add_box(mb.bm("stone"), (0.72, 0.36, 0.92), (off, s, 7.12))
            add_box(mb.bm("stone"), (0.36, 0.72, 0.92), (s, off, 7.12))
    # Timber corner posts supporting watch roof
    for sx in (-1.35, 1.35):
        for sy in (-1.35, 1.35):
            add_box(mb.bm("wood_dark"), (0.20, 0.20, 2.35), (sx, sy, 7.90))
    add_hip_roof(mb.bm("slate"), 4.25, 4.25, 0.25, 0.25, 1.65, 9.05)
    # Central beacon brazier & flagpole
    add_cyl(mb.bm("iron"), 0.48, 0.62, 0.52, 8, (0, 0, 7.05))
    add_cyl(mb.bm("wood_dark"), 0.07, 0.05, 2.1, 8, (0, 0, 11.4))

    mb.build(parent=root)
    add_brazier_flame("Flame_0", mats, root, (0, 0, 7.32))
    piv = add_empty("FlagPivot_0", root, (0.05, 0, 12.0))
    fb = MultiMatBuilder("TowerFlag", mats)
    add_box(fb.bm("crimson"), (1.15, 0.05, 0.64), (0.58, 0, 0))
    fb.build(parent=piv)
    export_glb("bastion_tower.glb")


# ---------------- 7. WALL (palisade_wall) ----------------
def build_palisade_wall():
    clear_scene()
    mats = palette()
    root = add_empty("FortWall", None)
    mb = MultiMatBuilder("WallMesh", mats)

    # Flush 6.0m wide x 2.0m thick stone fortress rampart (snaps seamlessly!)
    add_box(mb.bm("stone_dark"), (6.02, 2.18, 1.35), (0, 0, -0.45))
    add_box(mb.bm("stone"), (6.00, 1.85, 3.65), (0, 0, 1.88), bevel=0.04)
    # Heavy stone trim bands
    add_box(mb.bm("stone_dark"), (6.04, 2.04, 0.28), (0, 0, 0.30))
    add_box(mb.bm("stone_dark"), (6.04, 2.08, 0.26), (0, 0, 3.66))
    # Rear timber parapet walkway
    add_box(mb.bm("wood"), (6.00, 1.25, 0.16), (0, 0.18, 3.80))
    # Crenellated stone merlons along front edge (-Y)
    for mx in (-2.25, -0.75, 0.75, 2.25):
        add_box(mb.bm("stone"), (0.96, 0.48, 0.92), (mx, -0.74, 4.24), bevel=0.03)
    # Rear low guardrail
    add_box(mb.bm("wood_dark"), (6.00, 0.14, 0.12), (0, 0.78, 4.42))
    for px in (-2.6, 0.0, 2.6):
        add_box(mb.bm("wood_dark"), (0.14, 0.14, 0.72), (px, 0.78, 4.12))

    mb.build(parent=root)
    export_glb("palisade_wall.glb")


# ---------------- 8. GATE (fort_gate) ----------------
def build_fort_gate():
    clear_scene()
    mats = palette()
    root = add_empty("FortGate", None)
    mb = MultiMatBuilder("GateMesh", mats)

    # Twin gatehouse flanking piers + ground sill
    add_box(mb.bm("cobble"), (6.5, 2.8, 0.24), (0, 0, 0.08), bevel=0.04)
    for sx in (-2.35, 2.35):
        add_box(mb.bm("stone_dark"), (1.85, 2.55, 1.35), (sx, 0, -0.45))
        add_box(mb.bm("stone"), (1.75, 2.35, 5.15), (sx, 0, 2.65), bevel=0.05)
        add_box(mb.bm("stone_dark"), (1.95, 2.55, 0.30), (sx, 0, 5.20))
        for ox in (-0.55, 0.55):
            add_box(mb.bm("stone"), (0.58, 0.44, 0.82), (sx + ox, -1.02, 5.72))
            add_box(mb.bm("stone"), (0.58, 0.44, 0.82), (sx + ox, 1.02, 5.72))
        # Wall torch sconces
        add_cyl(mb.bm("iron"), 0.14, 0.20, 0.42, 6, (sx * 0.68, -1.25, 2.65))

    # Overhead stone bridge & crenellations spanning the 3.0m gate archway
    add_box(mb.bm("stone"), (3.10, 2.15, 1.55), (0, 0, 4.25), bevel=0.04)
    add_box(mb.bm("stone_dark"), (3.20, 2.35, 0.26), (0, 0, 5.02))
    for mx in (-1.0, 0.0, 1.0):
        add_box(mb.bm("stone"), (0.62, 0.44, 0.78), (mx, -0.92, 5.52))
    # Brass pirate crest medallion above arch
    add_cyl(mb.bm("brass"), 0.42, 0.42, 0.14, 12, (0, -1.12, 4.28), (math.pi * 0.5, 0, 0))
    mb.build(parent=root)

    # Separate hinged left & right oak gate doors (auto-animated by kingdom.gd!)
    for name, hx, dx in (("DoorL", -1.42, 0.70), ("DoorR", 1.42, -0.70)):
        piv = add_empty(name, root, (hx, 0.0, 0.20))
        db = MultiMatBuilder(name + "Mesh", mats)
        add_box(db.bm("wood_dark"), (1.38, 0.24, 3.15), (dx, 0, 1.58), bevel=0.02)
        for hz in (0.65, 1.58, 2.55):
            add_box(db.bm("iron"), (1.34, 0.30, 0.14), (dx, 0, hz))
        add_cyl(db.bm("brass"), 0.12, 0.12, 0.10, 8, (dx * 1.45, -0.16, 1.42), (math.pi * 0.5, 0, 0))
        db.build(parent=piv)

    for idx, sx in enumerate((-2.35, 2.35)):
        add_brazier_flame(f"Flame_{idx}", mats, root, (sx * 0.68, -1.25, 2.90))
    export_glb("fort_gate.glb")


# ---------------- 9. DOCK (harbor_dock) ----------------
def build_harbor_dock():
    clear_scene()
    mats = palette()
    root = add_empty("HarborDock", None)
    mb = MultiMatBuilder("DockMesh", mats)

    # 16m long weathered timber pier extending along -Y (outward to sea in Godot +Z/-Z)
    # Center along Y so footprint (4.4, 16.0) fits cleanly!
    add_box(mb.bm("wood_dark"), (4.0, 15.8, 0.24), (0, 0, 0.78))
    # Crosswise weathered deck planks
    for i in range(24):
        py = -7.45 + i * 0.648
        mat_k = "wood_light" if i % 3 != 0 else "wood"
        add_box(mb.bm(mat_k), (4.32, 0.54, 0.12), (0, py, 0.96), bevel=0.015)

    # Stout pilings extending deep below water (-3.6m)
    for py in (-7.2, -4.3, -1.4, 1.5, 4.4, 7.2):
        for px in (-1.92, 1.92):
            add_cyl(mb.bm("wood_dark"), 0.24, 0.22, 5.2, 8, (px, py, -1.15))
            # Rope mooring cap
            add_cyl(mb.bm("wood"), 0.27, 0.25, 0.22, 8, (px, py, 1.48))

    # Side stringer rails & bollard cleats
    for px in (-1.98, 1.98):
        add_box(mb.bm("wood"), (0.16, 15.6, 0.18), (px, 0, 1.12))

    # Pier cargo props: crates, barrels & pier-head brass lantern post
    add_crate(mb, (-1.25, 5.4, 1.02), 0.72, 0.20)
    add_barrel(mb, (1.28, 4.8, 1.02), 0.95)
    add_barrel(mb, (-1.32, -5.8, 1.02), 0.92)
    # Lantern post at seaward end (-Y)
    add_box(mb.bm("wood_dark"), (0.20, 0.20, 3.10), (1.72, -7.20, 2.55))
    add_box(mb.bm("wood_dark"), (0.92, 0.16, 0.16), (1.30, -7.20, 3.92))
    mb.build(parent=root)

    # Swinging pier lantern pivot
    lp = add_empty("LanternPivot_0", root, (0.95, -7.20, 3.82))
    lb = MultiMatBuilder("PierLantern", mats)
    add_cyl(lb.bm("iron"), 0.03, 0.03, 0.35, 6, (0, 0, -0.18))
    add_cyl(lb.bm("brass"), 0.22, 0.14, 0.12, 6, (0, 0, -0.36))
    add_cyl(lb.bm("glow"), 0.16, 0.16, 0.30, 6, (0, 0, -0.54))
    add_cyl(lb.bm("iron"), 0.20, 0.20, 0.08, 6, (0, 0, -0.72))
    lb.build(parent=lp)
    export_glb("harbor_dock.glb")


# ---------------- 10. DECOR (decor — campfire ring + harbor lantern) ----------------
def build_decor():
    clear_scene()
    mats = palette()
    root = add_empty("PirateDecor", None)
    mb = MultiMatBuilder("DecorMesh", mats)

    # Low stone courtyard pad
    add_cyl(mb.bm("stone_dark"), 1.85, 1.75, 1.05, 10, (0, 0, -0.42))
    add_cyl(mb.bm("cobble"), 1.88, 1.82, 0.16, 10, (0, 0, 0.06))

    # Campfire stone ring
    for i in range(10):
        ang = i * (math.tau / 10.0)
        add_box(mb.bm("stone"), (0.36, 0.30, 0.28), (math.cos(ang) * 0.72, math.sin(ang) * 0.72, 0.24), (0, 0, ang), bevel=0.05)
    # Crossed campfire logs & glowing ember coals
    for ang in (0.3, 1.4, 2.5):
        add_cyl(mb.bm("wood_dark"), 0.11, 0.09, 1.05, 6, (0, 0, 0.28), (0.32, math.pi * 0.42, ang))
    add_cyl(mb.bm("ember"), 0.48, 0.36, 0.18, 8, (0, 0, 0.20))

    # Two rustic timber sitting benches
    for ang in (0.0, math.pi):
        bx = math.cos(ang) * 1.42
        by = math.sin(ang) * 1.42
        add_box(mb.bm("wood"), (0.42, 1.25, 0.14), (bx, by, 0.56), (0, 0, ang))
        add_box(mb.bm("wood_dark"), (0.34, 0.16, 0.42), (bx, by - 0.42, 0.32), (0, 0, ang))
        add_box(mb.bm("wood_dark"), (0.34, 0.16, 0.42), (bx, by + 0.42, 0.32), (0, 0, ang))

    # Tall carved stone & brass harbor lantern post on back side
    add_box(mb.bm("stone"), (0.55, 0.55, 0.75), (0, 1.38, 0.50), bevel=0.04)
    add_box(mb.bm("wood_dark"), (0.20, 0.20, 2.75), (0, 1.38, 2.18))
    add_box(mb.bm("iron"), (0.12, 0.85, 0.12), (0, 1.02, 3.45))
    mb.build(parent=root)

    # Animated campfire flame + swinging lantern
    add_brazier_flame("Flame_0", mats, root, (0, 0, 0.32))
    lp = add_empty("LanternPivot_0", root, (0, 0.68, 3.38))
    lb = MultiMatBuilder("DecorLantern", mats)
    add_cyl(lb.bm("iron"), 0.03, 0.03, 0.32, 6, (0, 0, -0.16))
    add_cyl(lb.bm("brass"), 0.22, 0.12, 0.14, 6, (0, 0, -0.34))
    add_cyl(lb.bm("glow"), 0.17, 0.17, 0.32, 6, (0, 0, -0.54))
    add_cyl(lb.bm("iron"), 0.22, 0.22, 0.08, 6, (0, 0, -0.72))
    lb.build(parent=lp)
    export_glb("decor.glb")


if __name__ == "__main__":
    build_crew_house()
    build_barracks()
    build_cargo_vault()
    build_farm()
    build_market()
    build_bastion_tower()
    build_palisade_wall()
    build_fort_gate()
    build_harbor_dock()
    build_decor()
    print("All 10 Caribbean Pirate Building GLBs generated cleanly!")
