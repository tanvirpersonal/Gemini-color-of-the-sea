# Standalone zero-dependency glTF 2.0 (.glb) generator for all 10 Color of the Sea
# Caribbean Pirate Base buildings (mobile-optimized low-poly PBR + named animation pivots).
# Run from repo root: python3 tools/build_glbs.py
import json
import math
import os
import struct

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(PROJECT, "models", "buildings")
os.makedirs(OUT, exist_ok=True)


def _v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-8:
        return (0.0, 1.0, 0.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def _rot_xyz(v, rx, ry, rz):
    x, y, z = v
    if rx:
        c, s = math.cos(rx), math.sin(rx)
        y, z = y * c - z * s, y * s + z * c
    if ry:
        c, s = math.cos(ry), math.sin(ry)
        x, z = x * c + z * s, -x * s + z * c
    if rz:
        c, s = math.cos(rz), math.sin(rz)
        x, y = x * c - y * s, x * s + y * c
    return (x, y, z)


def _xform(v, pos, rot):
    rv = _rot_xyz(v, rot[0], rot[1], rot[2])
    return (rv[0] + pos[0], rv[1] + pos[1], rv[2] + pos[2])


PALETTE = {
    "stone":      {"color": (0.54, 0.52, 0.48), "rough": 0.90, "metal": 0.0},
    "stone_dark": {"color": (0.37, 0.36, 0.33), "rough": 0.92, "metal": 0.0},
    "cobble":     {"color": (0.48, 0.45, 0.39), "rough": 0.94, "metal": 0.0},
    "stucco":     {"color": (0.88, 0.81, 0.68), "rough": 0.88, "metal": 0.0},
    "wood":       {"color": (0.42, 0.26, 0.14), "rough": 0.86, "metal": 0.0},
    "wood_dark":  {"color": (0.24, 0.14, 0.08), "rough": 0.88, "metal": 0.0},
    "wood_light": {"color": (0.58, 0.39, 0.21), "rough": 0.84, "metal": 0.0},
    "roof":       {"color": (0.68, 0.25, 0.14), "rough": 0.82, "metal": 0.0},
    "roof_dark":  {"color": (0.48, 0.16, 0.09), "rough": 0.86, "metal": 0.0},
    "slate":      {"color": (0.26, 0.31, 0.36), "rough": 0.84, "metal": 0.0},
    "iron":       {"color": (0.18, 0.19, 0.22), "rough": 0.48, "metal": 0.72},
    "brass":      {"color": (0.88, 0.68, 0.24), "rough": 0.35, "metal": 0.82},
    "canvas":     {"color": (0.94, 0.89, 0.78), "rough": 0.92, "metal": 0.0},
    "crimson":    {"color": (0.76, 0.14, 0.12), "rough": 0.82, "metal": 0.0},
    "teal":       {"color": (0.12, 0.46, 0.50), "rough": 0.82, "metal": 0.0},
    "soil":       {"color": (0.31, 0.21, 0.12), "rough": 0.96, "metal": 0.0},
    "crop":       {"color": (0.24, 0.60, 0.18), "rough": 0.85, "metal": 0.0},
    "crop_gold":  {"color": (0.82, 0.68, 0.22), "rough": 0.85, "metal": 0.0},
    "glow":       {"color": (1.00, 0.84, 0.46), "rough": 0.35, "metal": 0.0, "emit": (1.00, 0.76, 0.30)},
    "ember":      {"color": (1.00, 0.48, 0.12), "rough": 0.30, "metal": 0.0, "emit": (1.00, 0.45, 0.10)},
    "flame":      {"color": (1.00, 0.82, 0.28), "rough": 0.20, "metal": 0.0, "emit": (1.00, 0.72, 0.20)},
}


class MeshBuilder:
    """Collects Y-up Godot-space triangles grouped by material key."""
    def __init__(self):
        self.buckets = {}  # mat_key -> (positions[], normals[], indices[])

    def _bucket(self, mat):
        if mat not in self.buckets:
            self.buckets[mat] = ([], [], [])
        return self.buckets[mat]

    def add_tri(self, mat, a, b, c):
        pos, nrm, idx = self._bucket(mat)
        n = _v_norm(_v_cross(_v_sub(b, a), _v_sub(c, a)))
        base = len(pos)
        pos.extend((a, b, c))
        nrm.extend((n, n, n))
        idx.extend((base, base + 1, base + 2))

    def add_quad(self, mat, a, b, c, d):
        self.add_tri(mat, a, b, c)
        self.add_tri(mat, a, c, d)

    def add_box(self, mat, size, center=(0, 0, 0), rot=(0, 0, 0)):
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        c = [
            _xform((-hx, -hy, -hz), center, rot),
            _xform(( hx, -hy, -hz), center, rot),
            _xform(( hx,  hy, -hz), center, rot),
            _xform((-hx,  hy, -hz), center, rot),
            _xform((-hx, -hy,  hz), center, rot),
            _xform(( hx, -hy,  hz), center, rot),
            _xform(( hx,  hy,  hz), center, rot),
            _xform((-hx,  hy,  hz), center, rot),
        ]
        # Outward CCW faces
        self.add_quad(mat, c[4], c[5], c[6], c[7])  # +Z
        self.add_quad(mat, c[1], c[0], c[3], c[2])  # -Z
        self.add_quad(mat, c[5], c[1], c[2], c[6])  # +X
        self.add_quad(mat, c[0], c[4], c[7], c[3])  # -X
        self.add_quad(mat, c[7], c[6], c[2], c[3])  # +Y
        self.add_quad(mat, c[0], c[1], c[5], c[4])  # -Y

    def add_cyl(self, mat, r_bot, r_top, h, segs=10, center=(0, 0, 0), rot=(0, 0, 0)):
        hy = h * 0.5
        bot = []
        top = []
        for i in range(segs):
            a = (i / segs) * math.tau
            ca, sa = math.cos(a), math.sin(a)
            bot.append(_xform((ca * r_bot, -hy, sa * r_bot), center, rot))
            top.append(_xform((ca * r_top,  hy, sa * r_top), center, rot))
        cb = _xform((0, -hy, 0), center, rot)
        ct = _xform((0,  hy, 0), center, rot)
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(mat, bot[j], bot[i], top[i], top[j])
            if r_top > 1e-4:
                self.add_tri(mat, ct, top[j], top[i])
            if r_bot > 1e-4:
                self.add_tri(mat, cb, bot[i], bot[j])

    def add_pitched_roof(self, mat, w, d, ridge_h, base_y, center=(0, 0, 0), overhang=0.45):
        """Gabled roof prism along X."""
        hw = w * 0.5 + overhang
        hd = d * 0.5 + overhang
        cx, cy, cz = center
        y0 = cy + base_y
        y1 = y0 + ridge_h
        p0 = (cx - hw, y0, cz + hd)
        p1 = (cx + hw, y0, cz + hd)
        p2 = (cx + hw, y0, cz - hd)
        p3 = (cx - hw, y0, cz - hd)
        r0 = (cx - hw, y1, cz)
        r1 = (cx + hw, y1, cz)
        self.add_quad(mat, p0, p1, r1, r0)  # +Z slope
        self.add_quad(mat, p2, p3, r0, r1)  # -Z slope
        self.add_tri(mat, p3, p0, r0)       # -X gable
        self.add_tri(mat, p1, p2, r1)       # +X gable
        self.add_quad(mat, p3, p2, p1, p0)  # underside

    def add_hip_roof(self, mat, w, d, top_w, top_d, h, base_y, center=(0, 0, 0)):
        hw, hd = w * 0.5, d * 0.5
        tw, td = max(top_w * 0.5, 0.02), max(top_d * 0.5, 0.02)
        cx, cy, cz = center
        y0 = cy + base_y
        y1 = y0 + h
        b0 = (cx - hw, y0, cz + hd)
        b1 = (cx + hw, y0, cz + hd)
        b2 = (cx + hw, y0, cz - hd)
        b3 = (cx - hw, y0, cz - hd)
        t0 = (cx - tw, y1, cz + td)
        t1 = (cx + tw, y1, cz + td)
        t2 = (cx + tw, y1, cz - td)
        t3 = (cx - tw, y1, cz - td)
        self.add_quad(mat, b0, b1, t1, t0)
        self.add_quad(mat, b1, b2, t2, t1)
        self.add_quad(mat, b2, b3, t3, t2)
        self.add_quad(mat, b3, b0, t0, t3)
        self.add_quad(mat, t0, t1, t2, t3)
        self.add_quad(mat, b3, b2, b1, b0)

    def add_window(self, center, size=(0.78, 0.92, 0.14)):
        w, h, d = size
        self.add_box("glow", (w, h, d), center)
        self.add_box("wood_dark", (w + 0.14, 0.10, d + 0.06), (center[0], center[1] + h * 0.5, center[2]))
        self.add_box("wood_dark", (w + 0.18, 0.12, d + 0.08), (center[0], center[1] - h * 0.5, center[2]))
        self.add_box("wood_dark", (0.09, h, d + 0.05), center)
        self.add_box("wood_dark", (w, 0.08, d + 0.05), center)

    def add_barrel(self, center, scale=1.0):
        self.add_cyl("wood", 0.28 * scale, 0.28 * scale, 0.72 * scale, 8, (center[0], center[1] + 0.36 * scale, center[2]))
        for dy in (0.18, 0.54):
            self.add_cyl("iron", 0.295 * scale, 0.295 * scale, 0.06 * scale, 8, (center[0], center[1] + dy * scale, center[2]))

    def add_crate(self, center, sz=0.68, yaw=0.0):
        c = (center[0], center[1] + sz * 0.5, center[2])
        self.add_box("wood_light", (sz, sz, sz), c, (0, yaw, 0))
        self.add_box("wood_dark", (sz + 0.04, sz + 0.02, 0.08), c, (0, yaw, 0))
        self.add_box("wood_dark", (0.08, sz + 0.02, sz + 0.04), c, (0, yaw, 0))


def make_flame_mesh():
    mb = MeshBuilder()
    mb.add_cyl("flame", 0.22, 0.01, 0.56, 6, (0, 0.28, 0))
    mb.add_cyl("ember", 0.26, 0.06, 0.28, 6, (0.05, 0.14, 0.04), (0.14, 0.0, 0.12))
    return mb


def write_glb(filename, root_name, children):
    """
    children: list of dicts {name, translation=(0,0,0), mesh=MeshBuilder|None}
    Writes a valid binary glTF 2.0 (.glb) directly to models/buildings/<filename>.
    """
    bin_buf = bytearray()
    buffer_views = []
    accessors = []
    materials = []
    mat_index = {}
    meshes = []
    nodes = [{"name": root_name, "children": []}]

    def get_mat_idx(key):
        if key in mat_index:
            return mat_index[key]
        spec = PALETTE[key]
        m = {
            "name": key,
            "doubleSided": True,
            "pbrMetallicRoughness": {
                "baseColorFactor": [spec["color"][0], spec["color"][1], spec["color"][2], 1.0],
                "metallicFactor": spec["metal"],
                "roughnessFactor": spec["rough"],
            },
        }
        if "emit" in spec:
            m["emissiveFactor"] = [spec["emit"][0], spec["emit"][1], spec["emit"][2]]
        idx = len(materials)
        materials.append(m)
        mat_index[key] = idx
        return idx

    def append_bytes(data, target):
        while len(bin_buf) % 4 != 0:
            bin_buf.append(0)
        offset = len(bin_buf)
        bin_buf.extend(data)
        bv_idx = len(buffer_views)
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), "target": target})
        return bv_idx

    for ch in children:
        node = {"name": ch["name"]}
        t = ch.get("translation", (0.0, 0.0, 0.0))
        if any(abs(v) > 1e-6 for v in t):
            node["translation"] = [float(t[0]), float(t[1]), float(t[2])]
        mb = ch.get("mesh")
        if mb is not None and mb.buckets:
            prims = []
            for mkey, (pos_list, nrm_list, idx_list) in mb.buckets.items():
                if not idx_list:
                    continue
                pos_bytes = bytearray()
                nrm_bytes = bytearray()
                min_p = [1e9, 1e9, 1e9]
                max_p = [-1e9, -1e9, -1e9]
                for p in pos_list:
                    pos_bytes.extend(struct.pack("<3f", p[0], p[1], p[2]))
                    for k in range(3):
                        if p[k] < min_p[k]: min_p[k] = p[k]
                        if p[k] > max_p[k]: max_p[k] = p[k]
                for n in nrm_list:
                    nrm_bytes.extend(struct.pack("<3f", n[0], n[1], n[2]))
                idx_bytes = bytearray()
                use_u32 = len(pos_list) > 65535
                fmt = "<I" if use_u32 else "<H"
                for ii in idx_list:
                    idx_bytes.extend(struct.pack(fmt, ii))

                bv_pos = append_bytes(pos_bytes, 34962)
                bv_nrm = append_bytes(nrm_bytes, 34962)
                bv_idx = append_bytes(idx_bytes, 34963)

                acc_pos = len(accessors)
                accessors.append({
                    "bufferView": bv_pos, "componentType": 5126, "count": len(pos_list),
                    "type": "VEC3", "min": min_p, "max": max_p,
                })
                acc_nrm = len(accessors)
                accessors.append({
                    "bufferView": bv_nrm, "componentType": 5126, "count": len(nrm_list),
                    "type": "VEC3",
                })
                acc_idx = len(accessors)
                accessors.append({
                    "bufferView": bv_idx, "componentType": 5125 if use_u32 else 5123,
                    "count": len(idx_list), "type": "SCALAR",
                })
                prims.append({
                    "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm},
                    "indices": acc_idx,
                    "material": get_mat_idx(mkey),
                })
            mesh_idx = len(meshes)
            meshes.append({"name": ch["name"] + "_Mesh", "primitives": prims})
            node["mesh"] = mesh_idx
        n_idx = len(nodes)
        nodes.append(node)
        nodes[0]["children"].append(n_idx)

    while len(bin_buf) % 4 != 0:
        bin_buf.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "ColorOfTheSea-GLB"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_buf)}],
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_buf)
    path = os.path.join(OUT, filename)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total_len))
        f.write(struct.pack("<II", len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack("<II", len(bin_buf), 0x004E4942))
        f.write(bin_buf)
    print(f"Built {filename} ({total_len / 1024.0:.1f} KB)")


# ---------------- 1. HOUSE (crew_house) ----------------
def build_crew_house():
    mb = MeshBuilder()
    # Foundation skirt + cobblestone terrace
    mb.add_box("stone_dark", (5.8, 1.5, 4.9), (0, -0.55, 0))
    mb.add_box("cobble", (6.3, 0.24, 5.4), (0, 0.08, 0))
    # Lower stone base & upper stucco walls
    mb.add_box("stone", (5.2, 1.15, 4.0), (0, 0.72, -0.25))
    mb.add_box("stucco", (5.05, 1.75, 3.88), (0, 2.10, -0.25))
    # Half-timber framing posts & crossbeams
    for sx in (-2.54, 0.0, 2.54):
        for sz in (1.68, -2.18):
            mb.add_box("wood_dark", (0.20, 2.82, 0.20), (sx, 1.56, sz))
    for sz in (1.68, -2.18):
        mb.add_box("wood_dark", (5.28, 0.18, 0.22), (0, 1.28, sz))
        mb.add_box("wood_dark", (5.28, 0.18, 0.22), (0, 2.94, sz))
    # Terracotta gable roof + ridge beam + front dormer
    mb.add_pitched_roof("roof", 5.2, 4.0, 1.78, 2.95, (0, 0, -0.25), overhang=0.52)
    mb.add_box("roof_dark", (6.34, 0.24, 0.30), (0, 4.74, -0.25))
    mb.add_box("stucco", (1.35, 0.95, 1.0), (0, 3.62, 1.25))
    mb.add_pitched_roof("roof_dark", 1.45, 1.1, 0.56, 4.08, (0, 0, 1.25), overhang=0.18)
    mb.add_window((0, 3.60, 1.76), (0.62, 0.58, 0.10))
    # Stone chimney
    mb.add_box("stone", (0.85, 4.35, 0.85), (1.85, 2.95, -1.15))
    mb.add_box("stone_dark", (1.04, 0.24, 1.04), (1.85, 5.18, -1.15))
    # Front timber porch, roof overhang & oak door
    mb.add_box("wood", (3.6, 0.22, 1.15), (0, 0.26, 2.12))
    mb.add_box("wood_dark", (0.95, 1.85, 0.16), (0, 1.22, 1.72))
    mb.add_box("brass", (0.14, 0.14, 0.08), (0.30, 1.12, 1.80))
    for px in (-1.55, 1.55):
        mb.add_box("wood_dark", (0.18, 2.15, 0.18), (px, 1.35, 2.55))
    mb.add_box("roof", (3.9, 0.16, 1.35), (0, 2.48, 2.18), (0.28, 0, 0))
    # Warm glowing windows
    for wx in (-1.45, 1.45):
        mb.add_window((wx, 1.98, 1.72), (0.76, 0.86, 0.12))
        mb.add_window((wx, 1.98, -2.22), (0.76, 0.86, 0.12))
    mb.add_window((-2.56, 1.98, -0.25), (0.12, 0.86, 0.82))
    # Porch props
    mb.add_barrel((-2.05, 0.20, 2.05), 0.95)
    mb.add_crate((2.05, 0.20, 2.05), 0.62, 0.22)
    write_glb("crew_house.glb", "CrewHouse", [
        {"name": "HouseMesh", "mesh": mb},
        {"name": "ChimneyTop", "translation": (1.85, 5.38, -1.15)},
    ])


# ---------------- 2. BARRACKS (barracks) ----------------
def build_barracks():
    mb = MeshBuilder()
    mb.add_box("stone_dark", (7.8, 1.5, 5.8), (0, -0.55, 0))
    mb.add_box("cobble", (8.3, 0.24, 6.3), (0, 0.10, 0))
    mb.add_box("stone", (7.2, 2.35, 4.8), (0, 1.35, -0.15))
    mb.add_box("stucco", (7.45, 1.95, 5.05), (0, 3.45, -0.15))
    for sx in (-3.72, -1.85, 0.0, 1.85, 3.72):
        for sz in (2.38, -2.68):
            mb.add_box("wood_dark", (0.22, 2.02, 0.22), (sx, 3.45, sz))
    mb.add_box("wood_dark", (7.65, 0.22, 5.25), (0, 2.50, -0.15))
    mb.add_box("wood_dark", (7.65, 0.22, 5.25), (0, 4.44, -0.15))
    mb.add_hip_roof("roof", 8.25, 5.75, 4.2, 0.35, 1.98, 4.45, (0, 0, -0.15))
    mb.add_box("roof_dark", (4.5, 0.24, 0.34), (0, 6.44, -0.15))
    # Front stone gate portico
    mb.add_box("stone_dark", (2.6, 2.55, 1.15), (0, 1.45, 2.55))
    mb.add_box("wood_dark", (1.65, 2.05, 0.20), (0, 1.25, 2.92))
    mb.add_box("iron", (1.68, 0.12, 0.24), (0, 0.85, 2.94))
    mb.add_box("iron", (1.68, 0.12, 0.24), (0, 1.70, 2.94))
    for wx in (-2.45, 2.45):
        mb.add_window((wx, 1.50, 2.28), (0.82, 0.92, 0.14))
        mb.add_window((wx, 3.45, 2.42), (0.86, 0.92, 0.14))
        mb.add_window((wx, 3.45, -2.70), (0.86, 0.92, 0.14))
    mb.add_window((0, 3.45, 2.42), (0.95, 0.92, 0.14))
    # Twin roof flagpoles & front braziers
    for bx in (-2.2, 2.2):
        mb.add_cyl("wood_dark", 0.08, 0.06, 2.6, 8, (bx, 7.55, -0.15))
        mb.add_cyl("brass", 0.14, 0.04, 0.22, 8, (bx, 8.92, -0.15))
    for bx in (-1.65, 1.65):
        mb.add_cyl("iron", 0.22, 0.30, 0.88, 8, (bx, 0.62, 3.0))
    mb.add_barrel((-3.1, 0.22, 2.7), 1.0)
    mb.add_crate((3.1, 0.22, 2.7), 0.72, -0.25)

    children = [
        {"name": "BarracksMesh", "mesh": mb},
        {"name": "ChimneyTop", "translation": (2.6, 5.8, -1.8)},
    ]
    for idx, bx in enumerate((-2.2, 2.2)):
        fb = MeshBuilder()
        fb.add_box("crimson", (1.35, 0.72, 0.06), (0.68, 0, 0))
        fb.add_box("brass", (0.28, 0.28, 0.08), (0.62, 0, 0))
        children.append({"name": f"FlagPivot_{idx}", "translation": (bx + 0.06, 8.32, -0.15), "mesh": fb})
    for idx, bx in enumerate((-1.65, 1.65)):
        children.append({"name": f"Flame_{idx}", "translation": (bx, 1.08, 3.0), "mesh": make_flame_mesh()})
    write_glb("barracks.glb", "Barracks", children)


# ---------------- 3. STORAGE (cargo_vault) ----------------
def build_cargo_vault():
    mb = MeshBuilder()
    mb.add_box("stone_dark", (4.9, 1.4, 4.1), (0, -0.52, 0))
    mb.add_box("cobble", (5.4, 0.22, 4.6), (0, 0.08, 0))
    mb.add_box("stone", (4.5, 2.65, 3.6), (0, 1.50, -0.15))
    for sx in (-2.28, 2.28):
        for sz in (1.68, -1.98):
            mb.add_box("stone_dark", (0.36, 2.75, 0.36), (sx, 1.52, sz))
    mb.add_pitched_roof("slate", 4.6, 3.7, 1.55, 2.82, (0, 0, -0.15), overhang=0.45)
    mb.add_box("wood_dark", (5.6, 0.22, 0.26), (0, 4.38, -0.15))
    # Front crane jib & hanging crate
    mb.add_box("wood_dark", (0.20, 0.20, 1.45), (0, 3.55, 2.15))
    mb.add_cyl("iron", 0.04, 0.04, 0.85, 6, (0, 3.08, 2.65))
    mb.add_crate((0, 2.08, 2.65), 0.56, 0.12)
    # Reinforced double cargo doors
    mb.add_box("wood", (2.10, 2.15, 0.18), (0, 1.28, 1.68))
    for hy in (0.75, 1.32, 1.88):
        mb.add_box("iron", (2.14, 0.10, 0.22), (0, hy, 1.70))
    mb.add_box("brass", (0.26, 0.30, 0.12), (0, 1.30, 1.78))
    mb.add_window((-2.28, 2.10, -0.15), (0.12, 0.55, 0.72))
    mb.add_window((2.28, 2.10, -0.15), (0.12, 0.55, 0.72))
    mb.add_crate((-1.85, 0.20, 2.15), 0.74, 0.15)
    mb.add_crate((-1.75, 0.94, 2.12), 0.52, -0.35)
    mb.add_barrel((1.75, 0.20, 2.05), 1.0)
    mb.add_barrel((2.28, 0.20, 1.85), 0.92)
    write_glb("cargo_vault.glb", "CargoVault", [{"name": "StorageMesh", "mesh": mb}])


# ---------------- 4. FARM (farm — spinning windmill + crops!) ----------------
def build_farm():
    mb = MeshBuilder()
    mb.add_box("stone_dark", (6.8, 1.4, 5.8), (0, -0.52, 0))
    mb.add_box("cobble", (7.1, 0.20, 6.1), (0, 0.08, 0))
    # Octagonal Windmill Tower (left)
    mx, mz = -1.75, -0.45
    mb.add_cyl("stone", 1.55, 1.25, 2.25, 8, (mx, 1.28, mz))
    mb.add_cyl("wood", 1.26, 0.96, 2.65, 8, (mx, 3.68, mz))
    mb.add_cyl("roof", 1.18, 0.06, 1.48, 8, (mx, 5.72, mz))
    mb.add_box("wood_dark", (0.78, 1.45, 0.18), (mx, 0.92, mz + 1.38))
    mb.add_window((mx, 3.20, mz + 1.08), (0.56, 0.66, 0.14))
    # Horizontal windmill hub axle along +Z
    mb.add_cyl("wood_dark", 0.20, 0.18, 0.85, 8, (mx, 4.55, mz + 1.18), (math.pi * 0.5, 0, 0))
    # Two raised timber crop beds (right)
    for idx, cz in enumerate((1.25, -1.15)):
        cx = 1.55
        mb.add_box("wood", (3.15, 0.36, 2.05), (cx, 0.34, cz))
        mb.add_box("soil", (2.88, 0.32, 1.78), (cx, 0.39, cz))
        crop_k = "crop" if idx == 0 else "crop_gold"
        for rx in (-1.05, -0.35, 0.35, 1.05):
            for rz in (-0.52, 0.0, 0.52):
                mb.add_cyl(crop_k, 0.24, 0.06, 0.48, 6, (cx + rx, 0.72, cz + rz))
    # Garden fence & water barrel
    for fx in (-0.2, 1.55, 3.25):
        mb.add_box("wood_dark", (0.14, 0.95, 0.14), (fx, 0.62, -2.65))
    mb.add_box("wood_light", (3.55, 0.10, 0.08), (1.52, 0.85, -2.65))
    mb.add_box("wood_light", (3.55, 0.10, 0.08), (1.52, 0.50, -2.65))
    mb.add_barrel((-0.15, 0.20, 1.95), 0.95)

    # Rotating WindmillBlades child node (rotates around local Z!)
    wb = MeshBuilder()
    wb.add_cyl("iron", 0.24, 0.22, 0.28, 8, (0, 0, 0), (math.pi * 0.5, 0, 0))
    for i in range(4):
        ang = i * (math.pi * 0.5)
        ca, sa = math.cos(ang), math.sin(ang)
        wb.add_box("wood_dark", (0.12, 2.58, 0.10), (-sa * 1.28, ca * 1.28, 0.0), (0, 0, ang))
        ox = -sa * 1.45 + ca * 0.34
        oy = ca * 1.45 + sa * 0.34
        wb.add_box("canvas", (0.60, 1.94, 0.05), (ox, oy, 0.05), (0, 0, ang))
    write_glb("farm.glb", "IslandFarm", [
        {"name": "FarmMesh", "mesh": mb},
        {"name": "WindmillBlades", "translation": (mx, 4.55, mz + 1.52), "mesh": wb},
    ])


# ---------------- 5. MARKET (market) ----------------
def build_market():
    mb = MeshBuilder()
    mb.add_box("stone_dark", (5.3, 1.4, 5.3), (0, -0.52, 0))
    mb.add_box("cobble", (5.6, 0.22, 5.6), (0, 0.08, 0))
    for sx in (-2.05, 2.05):
        for sz in (-1.95, 1.95):
            mb.add_box("wood_dark", (0.20, 2.95, 0.20), (sx, 1.62, sz))
    mb.add_box("wood", (4.35, 0.16, 0.16), (0, 3.00, 1.95))
    mb.add_box("wood", (4.35, 0.16, 0.16), (0, 3.00, -1.95))
    # Striped canvas canopy
    mb.add_hip_roof("canvas", 4.95, 4.75, 0.24, 0.24, 1.45, 3.02)
    for sx in (-1.35, 0.0, 1.35):
        mb.add_box("crimson", (0.62, 0.08, 4.82), (sx, 3.72, 0.0))
    mb.add_cyl("brass", 0.14, 0.03, 0.45, 8, (0, 4.68, 0))
    # Merchant stall & goods
    mb.add_box("wood_light", (3.5, 0.96, 0.88), (0, 0.68, 1.25))
    mb.add_box("teal", (1.8, 0.08, 0.94), (-0.4, 1.18, 1.25))
    mb.add_box("brass", (0.58, 0.36, 0.38), (-0.55, 1.38, 1.25))
    mb.add_cyl("crimson", 0.20, 0.24, 0.22, 8, (0.45, 1.28, 1.22))
    mb.add_cyl("crop_gold", 0.20, 0.24, 0.22, 8, (0.98, 1.28, 1.22))
    mb.add_barrel((-1.65, 0.20, -1.25), 1.0)
    mb.add_barrel((-1.05, 0.20, -1.42), 0.90)
    mb.add_crate((1.45, 0.20, -1.15), 0.78, 0.18)
    mb.add_crate((1.50, 0.98, -1.12), 0.54, -0.22)
    mb.add_cyl("iron", 0.03, 0.03, 0.42, 6, (1.75, 2.75, 1.95))
    mb.add_cyl("glow", 0.14, 0.14, 0.28, 6, (1.75, 2.40, 1.95))

    bb = MeshBuilder()
    for i, bx in enumerate((-1.8, -1.2, -0.6, 0.0, 0.6, 1.2, 1.8)):
        col = "crimson" if i % 2 == 0 else ("brass" if i % 3 == 0 else "teal")
        bb.add_cyl(col, 0.02, 0.20, 0.36, 3, (bx, -0.18, 0))
    write_glb("market.glb", "PirateMarket", [
        {"name": "MarketMesh", "mesh": mb},
        {"name": "AwningBunting", "translation": (0, 2.98, 2.38), "mesh": bb},
    ])


# ---------------- 6. WATCHTOWER (bastion_tower) ----------------
def build_bastion_tower():
    mb = MeshBuilder()
    mb.add_box("stone_dark", (4.7, 1.5, 4.7), (0, -0.55, 0))
    mb.add_box("cobble", (5.0, 0.22, 5.0), (0, 0.08, 0))
    # Tapered stone tower shaft
    mb.add_cyl("stone", 2.35, 1.88, 6.20, 4, (0, 3.25, 0), (0, math.pi * 0.25, 0))
    for sx in (-1.45, 1.45):
        for sz in (-1.45, 1.45):
            mb.add_box("stone_dark", (0.55, 2.40, 0.55), (sx, 1.35, sz))
    mb.add_box("wood_dark", (1.05, 1.90, 0.20), (0, 1.12, 1.58))
    mb.add_window((0, 4.35, 1.42), (0.58, 0.85, 0.14))
    mb.add_window((0, 4.35, -1.42), (0.58, 0.85, 0.14))
    # Corbeled lookout crown & belfry roof
    mb.add_box("stone_dark", (4.15, 0.45, 4.15), (0, 6.45, 0))
    mb.add_box("wood", (3.95, 0.16, 3.95), (0, 6.72, 0))
    for s in (-1.82, 1.82):
        for off in (-1.35, 0.0, 1.35):
            mb.add_box("stone", (0.72, 0.92, 0.36), (off, 7.12, s))
            mb.add_box("stone", (0.36, 0.92, 0.72), (s, 7.12, off))
    for sx in (-1.35, 1.35):
        for sz in (-1.35, 1.35):
            mb.add_box("wood_dark", (0.20, 2.35, 0.20), (sx, 7.90, sz))
    mb.add_hip_roof("slate", 4.25, 4.25, 0.25, 0.25, 1.65, 9.05)
    mb.add_cyl("iron", 0.48, 0.62, 0.52, 8, (0, 7.05, 0))
    mb.add_cyl("wood_dark", 0.07, 0.05, 2.1, 8, (0, 11.4, 0))

    fb = MeshBuilder()
    fb.add_box("crimson", (1.20, 0.64, 0.05), (0.60, 0, 0))
    fb.add_box("brass", (0.24, 0.24, 0.07), (0.55, 0, 0))
    write_glb("bastion_tower.glb", "Watchtower", [
        {"name": "TowerMesh", "mesh": mb},
        {"name": "Flame_0", "translation": (0, 7.34, 0), "mesh": make_flame_mesh()},
        {"name": "FlagPivot_0", "translation": (0.05, 12.0, 0), "mesh": fb},
    ])


# ---------------- 7. WALL (palisade_wall) ----------------
def build_palisade_wall():
    mb = MeshBuilder()
    mb.add_box("stone_dark", (6.02, 1.45, 2.18), (0, -0.52, 0))
    mb.add_box("stone", (6.00, 3.65, 1.85), (0, 1.88, 0))
    mb.add_box("stone_dark", (6.04, 0.28, 2.04), (0, 0.30, 0))
    mb.add_box("stone_dark", (6.04, 0.26, 2.08), (0, 3.66, 0))
    mb.add_box("wood", (6.00, 0.16, 1.25), (0, 3.80, -0.18))
    for mx in (-2.25, -0.75, 0.75, 2.25):
        mb.add_box("stone", (0.96, 0.92, 0.48), (mx, 4.24, 0.74))
    mb.add_box("wood_dark", (6.00, 0.12, 0.14), (0, 4.42, -0.78))
    for px in (-2.6, 0.0, 2.6):
        mb.add_box("wood_dark", (0.14, 0.72, 0.14), (px, 4.12, -0.78))
    write_glb("palisade_wall.glb", "FortWall", [{"name": "WallMesh", "mesh": mb}])


# ---------------- 8. GATE (fort_gate) ----------------
def build_fort_gate():
    mb = MeshBuilder()
    mb.add_box("cobble", (6.5, 0.24, 2.8), (0, 0.08, 0))
    for sx in (-2.35, 2.35):
        mb.add_box("stone_dark", (1.85, 1.45, 2.55), (sx, -0.52, 0))
        mb.add_box("stone", (1.75, 5.15, 2.35), (sx, 2.65, 0))
        mb.add_box("stone_dark", (1.95, 0.30, 2.55), (sx, 5.20, 0))
        for ox in (-0.55, 0.55):
            mb.add_box("stone", (0.58, 0.82, 0.44), (sx + ox, 5.72, 1.02))
            mb.add_box("stone", (0.58, 0.82, 0.44), (sx + ox, 5.72, -1.02))
        mb.add_cyl("iron", 0.14, 0.20, 0.42, 6, (sx * 0.68, 2.65, 1.25))
    mb.add_box("stone", (3.10, 1.55, 2.15), (0, 4.25, 0))
    mb.add_box("stone_dark", (3.20, 0.26, 2.35), (0, 5.02, 0))
    for mx in (-1.0, 0.0, 1.0):
        mb.add_box("stone", (0.62, 0.78, 0.44), (mx, 5.52, 0.92))
    mb.add_cyl("brass", 0.42, 0.42, 0.14, 12, (0, 4.28, 1.12), (math.pi * 0.5, 0, 0))

    children = [{"name": "GateMesh", "mesh": mb}]
    for name, hx, dx in (("DoorL", -1.42, 0.70), ("DoorR", 1.42, -0.70)):
        db = MeshBuilder()
        db.add_box("wood_dark", (1.38, 3.15, 0.24), (dx, 1.58, 0))
        for hy in (0.65, 1.58, 2.55):
            db.add_box("iron", (1.34, 0.14, 0.30), (dx, hy, 0))
        db.add_cyl("brass", 0.12, 0.12, 0.10, 8, (dx * 1.45, 1.42, 0.16), (math.pi * 0.5, 0, 0))
        children.append({"name": name, "translation": (hx, 0.20, 0.0), "mesh": db})
    for idx, sx in enumerate((-2.35, 2.35)):
        children.append({"name": f"Flame_{idx}", "translation": (sx * 0.68, 2.90, 1.25), "mesh": make_flame_mesh()})
    write_glb("fort_gate.glb", "FortGate", children)


# ---------------- 9. DOCK (harbor_dock) ----------------
def build_harbor_dock():
    mb = MeshBuilder()
    mb.add_box("wood_dark", (4.0, 0.24, 15.8), (0, 0.78, 0))
    for i in range(24):
        pz = -7.45 + i * 0.648
        mk = "wood_light" if i % 3 != 0 else "wood"
        mb.add_box(mk, (4.32, 0.12, 0.54), (0, 0.96, pz))
    for pz in (-7.2, -4.3, -1.4, 1.5, 4.4, 7.2):
        for px in (-1.92, 1.92):
            mb.add_cyl("wood_dark", 0.24, 0.22, 5.2, 8, (px, -1.15, pz))
            mb.add_cyl("wood", 0.27, 0.25, 0.22, 8, (px, 1.48, pz))
    for px in (-1.98, 1.98):
        mb.add_box("wood", (0.16, 0.18, 15.6), (px, 1.12, 0))
    mb.add_crate((-1.25, 1.02, -5.4), 0.72, 0.20)
    mb.add_barrel((1.28, 1.02, -4.8), 0.95)
    mb.add_barrel((-1.32, 1.02, 5.8), 0.92)
    mb.add_box("wood_dark", (0.20, 3.10, 0.20), (1.72, 2.55, 7.20))
    mb.add_box("wood_dark", (0.92, 0.16, 0.16), (1.30, 3.92, 7.20))

    lb = MeshBuilder()
    lb.add_cyl("iron", 0.03, 0.03, 0.35, 6, (0, -0.18, 0))
    lb.add_cyl("brass", 0.22, 0.14, 0.12, 6, (0, -0.36, 0))
    lb.add_cyl("glow", 0.16, 0.16, 0.30, 6, (0, -0.54, 0))
    lb.add_cyl("iron", 0.20, 0.20, 0.08, 6, (0, -0.72, 0))
    write_glb("harbor_dock.glb", "HarborDock", [
        {"name": "DockMesh", "mesh": mb},
        {"name": "LanternPivot_0", "translation": (0.95, 3.82, 7.20), "mesh": lb},
    ])


# ---------------- 10. DECOR (decor — campfire + lantern post) ----------------
def build_decor():
    mb = MeshBuilder()
    mb.add_cyl("stone_dark", 1.85, 1.75, 1.15, 10, (0, -0.45, 0))
    mb.add_cyl("cobble", 1.88, 1.82, 0.16, 10, (0, 0.06, 0))
    for i in range(10):
        ang = i * (math.tau / 10.0)
        mb.add_box("stone", (0.36, 0.28, 0.30), (math.cos(ang) * 0.72, 0.24, math.sin(ang) * 0.72), (0, -ang, 0))
    for ang in (0.3, 1.4, 2.5):
        mb.add_cyl("wood_dark", 0.11, 0.09, 1.05, 6, (0, 0.28, 0), (0.32, ang, math.pi * 0.42))
    mb.add_cyl("ember", 0.48, 0.36, 0.18, 8, (0, 0.20, 0))
    for ang in (0.0, math.pi):
        bx, bz = math.cos(ang) * 1.42, math.sin(ang) * 1.42
        mb.add_box("wood", (0.42, 0.14, 1.25), (bx, 0.56, bz), (0, ang, 0))
        mb.add_box("wood_dark", (0.34, 0.42, 0.16), (bx, 0.32, bz - 0.42), (0, ang, 0))
        mb.add_box("wood_dark", (0.34, 0.42, 0.16), (bx, 0.32, bz + 0.42), (0, ang, 0))
    # Carved stone & brass harbor lantern post
    mb.add_box("stone", (0.55, 0.75, 0.55), (0, 0.50, -1.38))
    mb.add_box("wood_dark", (0.20, 2.75, 0.20), (0, 2.18, -1.38))
    mb.add_box("iron", (0.12, 0.12, 0.85), (0, 3.45, -1.02))

    lb = MeshBuilder()
    lb.add_cyl("iron", 0.03, 0.03, 0.32, 6, (0, -0.16, 0))
    lb.add_cyl("brass", 0.22, 0.12, 0.14, 6, (0, -0.34, 0))
    lb.add_cyl("glow", 0.17, 0.17, 0.32, 6, (0, -0.54, 0))
    lb.add_cyl("iron", 0.22, 0.22, 0.08, 6, (0, -0.72, 0))
    write_glb("decor.glb", "PirateDecor", [
        {"name": "DecorMesh", "mesh": mb},
        {"name": "Flame_0", "translation": (0, 0.34, 0), "mesh": make_flame_mesh()},
        {"name": "LanternPivot_0", "translation": (0, 3.38, -0.68), "mesh": lb},
    ])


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
