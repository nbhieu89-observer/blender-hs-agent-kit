"""Reproducible Hard-Surface Example: CNC Brushed Aluminum Bluetooth Speaker (180 x 70 x 75 mm).

Run inside Blender (Scripting workspace or via Blender MCP `execute_blender_code`) to build
the full Tier 1 -> Tier 2 -> Tier 3 speaker geometry, run `hs_audit.audit_scene()`, apply
Blender 5.x-compatible PBR materials (with UV-mapped horizontal brushed aluminum), set up
a seamless studio cyclorama + 3-point softbox lighting, and position an 85 mm Hero camera.

Zero external add-ons required. Imports helpers directly from `.agents/skills/*`.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

import bmesh
import bpy
from mathutils import Vector

# Resolve kit skill scripts dynamically relative to this file (no hardcoded home paths)
KIT_ROOT = Path(__file__).resolve().parent.parent / ".agents" / "skills"
for _rel in (
    Path("blender-hs-geometry") / "scripts",
    Path("blender-hs-detailing") / "scripts",
    Path("blender-hs-lookdev") / "scripts",
):
    _p = str(KIT_ROOT / _rel)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import hs_audit  # type: ignore  # noqa: E402
import hs_detailing  # type: ignore  # noqa: E402
import studio_presets  # type: ignore  # noqa: E402

# Primary dimensions (meters)
W = 0.180
D = 0.070
H_TOTAL = 0.075
FOOT_H = 0.003
H_SHELL = H_TOTAL - FOOT_H  # 0.072 m
SHELL_CZ = FOOT_H + H_SHELL * 0.5  # 0.039 m
SHELL_CORNER_R = 0.011
FOOT_OVERLAP = 0.001


def clear_scene() -> None:
    """Remove default objects and orphan data-blocks cleanly."""
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for datablock in list(collection):
            if datablock.users == 0:
                collection.remove(datablock)


def rounded_rect_2d(w: float, h: float, r: float, segs: int = 12) -> List[Tuple[float, float]]:
    """Return 2D CCW points for a rounded rectangle centered at (0, 0)."""
    hw, hh = w * 0.5, h * 0.5
    r = min(r, hw - 1e-5, hh - 1e-5)
    pts: List[Tuple[float, float]] = []
    corners = [
        (hw - r, hh - r, 0.0, math.pi * 0.5),
        (-hw + r, hh - r, math.pi * 0.5, math.pi),
        (-hw + r, -hh + r, math.pi, math.pi * 1.5),
        (hw - r, -hh + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def create_rounded_prism_y(
    name: str,
    w: float,
    d: float,
    h: float,
    r: float,
    center: Tuple[float, float, float],
    col: bpy.types.Collection,
    segs: int = 12,
) -> bpy.types.Object:
    """Solid rounded-rectangle prism in XZ extruded along Y."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    prof = rounded_rect_2d(w, h, r, segs=segs)
    y0, y1 = -d * 0.5, d * 0.5
    v_front = [bm.verts.new((px, y0, pz)) for (px, pz) in prof]
    v_back = [bm.verts.new((px, y1, pz)) for (px, pz) in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_front[i], v_front[j], v_back[j], v_back[i]))
    bm.faces.new(list(reversed(v_front)))
    bm.faces.new(v_back)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(center)
    return obj


def create_rounded_prism_z(
    name: str,
    w: float,
    d: float,
    h: float,
    r: float,
    center: Tuple[float, float, float],
    col: bpy.types.Collection,
    segs: int = 12,
) -> bpy.types.Object:
    """Solid rounded-rectangle prism in XY extruded along Z."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    prof = rounded_rect_2d(w, d, r, segs=segs)
    z0, z1 = -h * 0.5, h * 0.5
    v_bot = [bm.verts.new((px, py, z0)) for (px, py) in prof]
    v_top = [bm.verts.new((px, py, z1)) for (px, py) in prof]
    n = len(prof)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(center)
    return obj


def create_rounded_ring_y(
    name: str,
    w_out: float,
    h_out: float,
    r_out: float,
    w_in: float,
    h_in: float,
    r_in: float,
    depth: float,
    center: Tuple[float, float, float],
    col: bpy.types.Collection,
    segs: int = 12,
) -> bpy.types.Object:
    """Hollow rounded-rectangle frame extruded along Y (100% manifold quads)."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    p_out = rounded_rect_2d(w_out, h_out, r_out, segs=segs)
    p_in = rounded_rect_2d(w_in, h_in, r_in, segs=segs)
    y0, y1 = -depth * 0.5, depth * 0.5
    n = len(p_out)
    vo0 = [bm.verts.new((x, y0, z)) for x, z in p_out]
    vo1 = [bm.verts.new((x, y1, z)) for x, z in p_out]
    vi0 = [bm.verts.new((x, y0, z)) for x, z in p_in]
    vi1 = [bm.verts.new((x, y1, z)) for x, z in p_in]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vo0[i], vo0[j], vo1[j], vo1[i]))
        bm.faces.new((vi0[j], vi0[i], vi1[i], vi1[j]))
        bm.faces.new((vo0[j], vo0[i], vi0[i], vi0[j]))
        bm.faces.new((vo1[i], vo1[j], vi1[j], vi1[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(center)
    return obj


def add_bool_diff(host: bpy.types.Object, cutter: bpy.types.Object, mod_name: str) -> bpy.types.Modifier:
    """Attach a hidden wireframe Boolean EXACT difference modifier."""
    cutter.display_type = "WIRE"
    cutter.hide_render = True
    cutter.hide_viewport = True
    mod = host.modifiers.new(mod_name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    return mod


def create_perforated_grille_y(
    name: str,
    w: float,
    h: float,
    thickness: float,
    cols_n: int,
    rows_n: int,
    hole_r: float,
    center: Tuple[float, float, float],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Pure manifold bmesh perforated grille plate (cols_n x rows_n circular apertures)."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()

    margin_x, margin_z = 0.0045, 0.0045
    perf_w = w - 2.0 * margin_x
    perf_h = h - 2.0 * margin_z
    cw = perf_w / cols_n
    ch = perf_h / rows_n
    y0, y1 = -thickness * 0.5, thickness * 0.5
    x_start = -perf_w * 0.5
    z_start = -perf_h * 0.5

    vmap: Dict[Tuple[int, int, int], bmesh.types.BMVert] = {}

    def get_v(ix2: int, iz2: int, side: int) -> bmesh.types.BMVert:
        k = (ix2, iz2, side)
        if k not in vmap:
            x = x_start + (ix2 * 0.5) * cw
            z = z_start + (iz2 * 0.5) * ch
            y = y0 if side == 0 else y1
            vmap[k] = bm.verts.new((x, y, z))
        return vmap[k]

    angles = [k * math.pi * 0.25 for k in range(8)]
    hr = min(hole_r, min(cw, ch) * 0.36)

    for ci in range(cols_n):
        for cj in range(rows_n):
            cx = x_start + (ci + 0.5) * cw
            cz = z_start + (cj + 0.5) * ch
            ix2, iz2 = ci * 2, cj * 2
            b_coords = [
                (ix2 + 2, iz2 + 1),
                (ix2 + 2, iz2 + 2),
                (ix2 + 1, iz2 + 2),
                (ix2, iz2 + 2),
                (ix2, iz2 + 1),
                (ix2, iz2),
                (ix2 + 1, iz2),
                (ix2 + 2, iz2),
            ]
            bf = [get_v(a, b, 0) for a, b in b_coords]
            bb = [get_v(a, b, 1) for a, b in b_coords]
            hf = [bm.verts.new((cx + hr * math.cos(a), y0, cz + hr * math.sin(a))) for a in angles]
            hb = [bm.verts.new((cx + hr * math.cos(a), y1, cz + hr * math.sin(a))) for a in angles]
            for k in range(8):
                kn = (k + 1) % 8
                bm.faces.new((bf[k], bf[kn], hf[kn], hf[k]))
                bm.faces.new((bb[kn], bb[k], hb[k], hb[kn]))
                bm.faces.new((hf[k], hf[kn], hb[kn], hb[k]))

    perim_idx: List[Tuple[int, int]] = []
    for ix2 in range(0, 2 * cols_n):
        perim_idx.append((ix2, 0))
    for iz2 in range(0, 2 * rows_n):
        perim_idx.append((2 * cols_n, iz2))
    for ix2 in range(2 * cols_n, 0, -1):
        perim_idx.append((ix2, 2 * rows_n))
    for iz2 in range(2 * rows_n, 0, -1):
        perim_idx.append((0, iz2))

    hw, hh = w * 0.5, h * 0.5
    of_list: List[bmesh.types.BMVert] = []
    ob_list: List[bmesh.types.BMVert] = []
    for ix2, iz2 in perim_idx:
        px = x_start + (ix2 * 0.5) * cw
        pz = z_start + (iz2 * 0.5) * ch
        ox = -hw if ix2 == 0 else (hw if ix2 == 2 * cols_n else px)
        oz = -hh if iz2 == 0 else (hh if iz2 == 2 * rows_n else pz)
        of_list.append(bm.verts.new((ox, y0, oz)))
        ob_list.append(bm.verts.new((ox, y1, oz)))

    np = len(perim_idx)
    for k in range(np):
        kn = (k + 1) % np
        if0 = get_v(*perim_idx[k], 0)
        if1 = get_v(*perim_idx[kn], 0)
        ib0 = get_v(*perim_idx[k], 1)
        ib1 = get_v(*perim_idx[kn], 1)
        bm.faces.new((of_list[k], of_list[kn], if1, if0))
        bm.faces.new((ob_list[kn], ob_list[k], ib0, ib1))
        bm.faces.new((of_list[kn], of_list[k], ob_list[k], ob_list[kn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector(center)
    return obj


def create_speaker_driver(
    name: str,
    cx: float,
    cz: float,
    y_face: float,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Revolved 44 mm woofer driver (flange, rubber surround, cone, center dust cap)."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()
    profile = [
        (0.0215, 0.0008),
        (0.0215, -0.0005),
        (0.0195, -0.0014),
        (0.0170, -0.0004),
        (0.0085, 0.0010),
        (0.0075, -0.0006),
        (0.0040, -0.0012),
        (0.0002, -0.0014),
    ]
    segs = 32
    rings = []
    for r, dy in profile:
        rings.append(
            [
                bm.verts.new((r * math.cos(2.0 * math.pi * i / segs), dy, r * math.sin(2.0 * math.pi * i / segs)))
                for i in range(segs)
            ]
        )
    for ri in range(len(rings) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((rings[ri][i], rings[ri][j], rings[ri + 1][j], rings[ri + 1][i]))
    bm.faces.new(rings[-1])
    bm.faces.new(list(reversed(rings[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = Vector((cx, y_face, cz))
    return obj


def create_perimeter_seam_cutter(
    name: str,
    y_pos: float,
    cutters_col: bpy.types.Collection,
    host_obj: bpy.types.Object,
    gap_width: float = 0.001,
    groove_depth: float = 0.0016,
) -> bpy.types.Object:
    """360-degree continuous 1.0 mm CNC parting line cutter around the 180 x 72 mm shell."""
    margin_out = 0.008
    w_out, h_out, r_out = W + 2.0 * margin_out, H_SHELL + 2.0 * margin_out, SHELL_CORNER_R + margin_out
    w_in, h_in = W - 2.0 * groove_depth, H_SHELL - 2.0 * groove_depth
    r_in = max(0.002, SHELL_CORNER_R - groove_depth)
    cutter = create_rounded_ring_y(
        name,
        w_out=w_out,
        h_out=h_out,
        r_out=r_out,
        w_in=w_in,
        h_in=h_in,
        r_in=r_in,
        depth=gap_width,
        center=(0.0, y_pos, SHELL_CZ),
        col=cutters_col,
        segs=14,
    )
    add_bool_diff(host_obj, cutter, f"PanelSeam_{name}")
    return cutter


def create_seamless_rear_fastener(
    name: str,
    x_pos: float,
    z_pos: float,
    host_obj: bpy.types.Object,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Flush-seated machined socket fastener blended via Shrinkwrap + Data Transfer custom normals."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    bm = bmesh.new()

    segs = 18
    skirt_radii = [0.0044, 0.0040, 0.0036, 0.0032, 0.0029]
    skirt_y = [0.0000, 0.00002, 0.00008, 0.00008, 0.00008]
    head_profile = [
        (0.0025, 0.00008),
        (0.0014, 0.00008),
        (0.0012, -0.00035),
        (0.0002, -0.00040),
    ]
    all_radii = skirt_radii + [p[0] for p in head_profile]
    all_ys = skirt_y + [p[1] for p in head_profile]

    rings = []
    for r, dy in zip(all_radii, all_ys):
        rings.append(
            [
                bm.verts.new((r * math.cos(2.0 * math.pi * i / segs), dy, r * math.sin(2.0 * math.pi * i / segs)))
                for i in range(segs)
            ]
        )
    for ri in range(len(rings) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new((rings[ri][i], rings[ri][j], rings[ri + 1][j], rings[ri + 1][i]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    vg = obj.vertex_groups.new(name="BlendSkirt")
    for ring_idx, weight in enumerate(hs_detailing.compute_skirt_ring_weights(5)):
        start_v = ring_idx * segs
        vg.add(list(range(start_v, start_v + segs)), weight, "REPLACE")

    obj.location = Vector((x_pos, 0.035, z_pos))
    hs_audit.apply_transform_safe(obj, location=False, rotation=True, scale=True)
    hs_detailing.apply_seamless_surface_blend(obj, host_obj, vg_name="BlendSkirt", parent_to_host=True)
    return obj


def ensure_box_uvs(obj: bpy.types.Object, scale: float = 5.0) -> None:
    """Assign consistent metric box UV projection for brushed metal textures."""
    if obj.type != "MESH" or len(obj.data.polygons) == 0:
        return
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ay >= ax and ay >= az:
                u, v = co.x * scale, co.z * scale
            else:
                u, v = co.y * scale, co.z * scale
            uv_layer[li].uv = (u, v)


def _make_pbr_mat(name: str):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def _set_inp(bsdf: bpy.types.Node, input_name: str, value) -> None:
    if input_name in bsdf.inputs:
        bsdf.inputs[input_name].default_value = value


def build_materials() -> Dict[str, bpy.types.Material]:
    """Build Blender 5.x-compatible PBR materials following pbr-presets.md."""
    mats: Dict[str, bpy.types.Material] = {}

    # UV-mapped brushed natural aluminum (uniform horizontal grain on Front, Back, Top & Sides)
    mat_alu, nt, bsdf = _make_pbr_mat("M_Brushed_Aluminum")
    _set_inp(bsdf, "Base Color", (0.64, 0.65, 0.67, 1.0))
    _set_inp(bsdf, "Metallic", 1.0)
    _set_inp(bsdf, "IOR", 1.5)
    _set_inp(bsdf, "Anisotropic", 0.45)
    _set_inp(bsdf, "Anisotropic Rotation", 0.0)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.0, 140.0, 1.0)
    n_br = nt.nodes.new("ShaderNodeTexNoise")
    n_br.inputs["Scale"].default_value = 4.0
    n_br.inputs["Detail"].default_value = 8.0
    n_br.inputs["Roughness"].default_value = 0.65
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.20, 0.20, 0.20, 1.0)
    rmp.color_ramp.elements[1].position = 0.78
    rmp.color_ramp.elements[1].color = (0.31, 0.31, 0.31, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.018
    bmp.inputs["Distance"].default_value = 0.0005
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_br.inputs["Vector"])
    nt.links.new(n_br.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(n_br.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["alu"] = mat_alu

    # Dark anodized aluminum (grille, bezel, I/O plate)
    mat_dark, nt, bsdf = _make_pbr_mat("M_Anodized_Alu_Dark")
    _set_inp(bsdf, "Base Color", (0.055, 0.060, 0.070, 1.0))
    _set_inp(bsdf, "Metallic", 1.0)
    _set_inp(bsdf, "IOR", 1.5)
    _set_inp(bsdf, "Anisotropic", 0.35)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_da = nt.nodes.new("ShaderNodeTexNoise")
    n_da.inputs["Scale"].default_value = 180.0
    n_da.inputs["Detail"].default_value = 6.0
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.20
    rmp.color_ramp.elements[0].color = (0.26, 0.26, 0.26, 1.0)
    rmp.color_ramp.elements[1].position = 0.80
    rmp.color_ramp.elements[1].color = (0.34, 0.34, 0.34, 1.0)
    nt.links.new(tc.outputs["Object"], n_da.inputs["Vector"])
    nt.links.new(n_da.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Roughness"])
    mats["dark_alu"] = mat_dark

    # Soft-touch rubber (3 mm base, rear surround, top control bed)
    mat_rubber, nt, bsdf = _make_pbr_mat("M_Rubber_SoftTouch")
    _set_inp(bsdf, "Base Color", (0.020, 0.020, 0.022, 1.0))
    _set_inp(bsdf, "Metallic", 0.0)
    _set_inp(bsdf, "IOR", 1.52)
    _set_inp(bsdf, "Specular IOR Level", 0.35)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n_rb = nt.nodes.new("ShaderNodeTexNoise")
    n_rb.inputs["Scale"].default_value = 600.0
    n_rb.inputs["Detail"].default_value = 6.0
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.25
    rmp.color_ramp.elements[0].color = (0.68, 0.68, 0.68, 1.0)
    rmp.color_ramp.elements[1].position = 0.78
    rmp.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.02
    bmp.inputs["Distance"].default_value = 0.0004
    nt.links.new(tc.outputs["Object"], n_rb.inputs["Vector"])
    nt.links.new(n_rb.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(n_rb.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    mats["rubber"] = mat_rubber

    mat_baffle, _, bsdf = _make_pbr_mat("M_Acoustic_Baffle")
    _set_inp(bsdf, "Base Color", (0.015, 0.015, 0.018, 1.0))
    _set_inp(bsdf, "Metallic", 0.0)
    _set_inp(bsdf, "Roughness", 0.88)
    mats["baffle"] = mat_baffle

    mat_driver, _, bsdf = _make_pbr_mat("M_Speaker_Driver")
    _set_inp(bsdf, "Base Color", (0.045, 0.048, 0.055, 1.0))
    _set_inp(bsdf, "Metallic", 0.35)
    _set_inp(bsdf, "Roughness", 0.34)
    mats["driver"] = mat_driver

    mat_steel, _, bsdf = _make_pbr_mat("M_Brushed_Steel")
    _set_inp(bsdf, "Base Color", (0.58, 0.59, 0.61, 1.0))
    _set_inp(bsdf, "Metallic", 1.0)
    _set_inp(bsdf, "Roughness", 0.22)
    _set_inp(bsdf, "Anisotropic", 0.5)
    mats["steel"] = mat_steel

    mat_abs, _, bsdf = _make_pbr_mat("M_ABS_Black")
    _set_inp(bsdf, "Base Color", (0.025, 0.025, 0.028, 1.0))
    _set_inp(bsdf, "Metallic", 0.0)
    _set_inp(bsdf, "Roughness", 0.46)
    _set_inp(bsdf, "IOR", 1.46)
    mats["abs"] = mat_abs

    mat_led, _, bsdf = _make_pbr_mat("M_Status_LED")
    _set_inp(bsdf, "Base Color", (0.45, 0.85, 1.0, 1.0))
    _set_inp(bsdf, "Metallic", 0.0)
    _set_inp(bsdf, "Roughness", 0.15)
    _set_inp(bsdf, "IOR", 1.45)
    _set_inp(bsdf, "Emission Color", (0.35, 0.82, 1.0, 1.0))
    _set_inp(bsdf, "Emission Strength", 2.8)
    mats["led"] = mat_led

    mat_cyc, _, bsdf = _make_pbr_mat("M_Studio_Cyclorama")
    _set_inp(bsdf, "Base Color", (0.14, 0.145, 0.155, 1.0))
    _set_inp(bsdf, "Metallic", 0.0)
    _set_inp(bsdf, "Roughness", 0.72)
    _set_inp(bsdf, "Specular IOR Level", 0.30)
    mats["cyc"] = mat_cyc

    return mats


def create_cyclorama(col_rig: bpy.types.Collection, mat_cyc: bpy.types.Material) -> bpy.types.Object:
    """Create a curved seamless studio backdrop resting cleanly at Z = 0.000 m."""
    cyc_mesh = bpy.data.meshes.new("Studio_Cyclorama_Mesh")
    cyc_obj = bpy.data.objects.new("Studio_Cyclorama", cyc_mesh)
    col_rig.objects.link(cyc_obj)
    bm = bmesh.new()
    half_w = 1.2
    pts_yz = [(-0.90, 0.0), (0.30, 0.0)]
    r_sweep = 0.35
    for i in range(1, 17):
        a = -math.pi * 0.5 + (math.pi * 0.5) * (i / 16.0)
        pts_yz.append((0.30 + r_sweep * math.cos(a), r_sweep + r_sweep * math.sin(a)))
    pts_yz.append((0.30 + r_sweep, 1.0))
    v_left = [bm.verts.new((-half_w, y, z)) for y, z in pts_yz]
    v_right = [bm.verts.new((half_w, y, z)) for y, z in pts_yz]
    for i in range(len(pts_yz) - 1):
        bm.faces.new((v_left[i], v_right[i], v_right[i + 1], v_left[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(cyc_mesh)
    bm.free()
    cyc_mesh.polygons.foreach_set("use_smooth", [True] * len(cyc_mesh.polygons))
    cyc_mesh.update()
    cyc_obj.data.materials.append(mat_cyc)
    hs_audit.apply_transform_safe(cyc_obj, location=False, rotation=False, scale=True)
    return cyc_obj


def enable_cycles_gpu_if_available() -> str:
    """Enable GPU rendering for Cycles when available (OPTIX -> CUDA -> HIP -> ONEAPI -> CPU)."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                if any(d.type == dev_type for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = d.type == dev_type
                    bpy.context.scene.cycles.device = "GPU"
                    return f"GPU ({dev_type})"
            except Exception:
                continue
    except Exception:
        pass
    bpy.context.scene.cycles.device = "CPU"
    return "CPU"


def build_speaker_scene() -> Dict[str, object]:
    """Build the complete verified Bluetooth speaker scene and return the audit report."""
    clear_scene()
    hs_audit.setup_metric_scene(unit_scale=1.0)
    cols = hs_audit.ensure_collections()
    col_rig = cols["00_RIG_CAM"]
    col_primary = cols["01_PRIMARY"]
    col_details = cols["02_DETAILS"]
    col_cutters = cols["99_CUTTERS"]

    # ---- TIER 1: Main Enclosure (180 x 70 x 72 mm, Z = 3 -> 75 mm) ----
    main_shell = create_rounded_prism_y(
        "01_Main_Shell", w=W, d=D, h=H_SHELL, r=SHELL_CORNER_R, center=(0.0, 0.0, SHELL_CZ), col=col_primary, segs=14
    )

    # ---- TIER 2: 3 mm Rubber Base (1 mm overlap into shell + underside relief) ----
    foot_full_h = FOOT_H + FOOT_OVERLAP  # 0.004 m
    rubber_base = create_rounded_prism_z(
        "02_Rubber_Base",
        w=0.156,
        d=0.054,
        h=foot_full_h,
        r=0.008,
        center=(0.0, 0.0, foot_full_h * 0.5),
        col=col_details,
        segs=12,
    )
    foot_relief = create_rounded_prism_z(
        "Cutter_Rubber_Underside", w=0.132, d=0.034, h=0.006, r=0.005, center=(0.0, 0.0, -0.002), col=col_cutters, segs=10
    )
    add_bool_diff(rubber_base, foot_relief, "Bool_FootRelief")

    # ---- TIER 2: Shell Recess Cutters (extended past outer walls to prevent coplanar faces) ----
    cut_front = create_rounded_prism_y(
        "Cutter_Front_Recess", w=0.162, d=0.015, h=0.054, r=0.007, center=(0.0, -0.0375, SHELL_CZ), col=col_cutters, segs=12
    )
    add_bool_diff(main_shell, cut_front, "Bool_FrontRecess")

    cut_rear_rad = create_rounded_prism_y(
        "Cutter_Rear_Radiator", w=0.112, d=0.015, h=0.036, r=0.006, center=(0.0, 0.0390, 0.0445), col=col_cutters, segs=12
    )
    add_bool_diff(main_shell, cut_rear_rad, "Bool_RearRadRecess")

    cut_rear_io = create_rounded_prism_y(
        "Cutter_Rear_IOBay", w=0.046, d=0.015, h=0.012, r=0.0035, center=(0.0, 0.0390, 0.015), col=col_cutters, segs=10
    )
    add_bool_diff(main_shell, cut_rear_io, "Bool_RearIORecess")

    cut_top_ctrl = create_rounded_prism_z(
        "Cutter_Top_ControlBay", w=0.094, d=0.018, h=0.012, r=0.006, center=(0.0, 0.0, 0.0798), col=col_cutters, segs=12
    )
    add_bool_diff(main_shell, cut_top_ctrl, "Bool_TopCtrlRecess")

    # ---- TIER 2: Front Grille, Acoustic Baffle & Dual 44 mm Drivers ----
    create_rounded_ring_y(
        "02_Front_Grille_Bezel",
        w_out=0.163,
        h_out=0.055,
        r_out=0.0072,
        w_in=0.156,
        h_in=0.048,
        r_in=0.0055,
        depth=0.0044,
        center=(0.0, -0.0320, SHELL_CZ),
        col=col_details,
        segs=12,
    )
    create_perforated_grille_y(
        "02_Front_Grille_Plate",
        w=0.158,
        h=0.050,
        thickness=0.0014,
        cols_n=24,
        rows_n=7,
        hole_r=0.00195,
        center=(0.0, -0.0327, SHELL_CZ),
        col=col_details,
    )
    create_rounded_prism_y(
        "02_Front_Acoustic_Baffle",
        w=0.158,
        d=0.002,
        h=0.050,
        r=0.005,
        center=(0.0, -0.0302, SHELL_CZ),
        col=col_details,
        segs=10,
    )
    create_speaker_driver("02_Driver_Left", -0.041, SHELL_CZ, -0.0308, col_details)
    create_speaker_driver("02_Driver_Right", 0.041, SHELL_CZ, -0.0308, col_details)

    # ---- TIER 2: Rear Passive Bass Radiator & I/O Bay ----
    create_rounded_ring_y(
        "02_Rear_Radiator_Surround",
        w_out=0.113,
        h_out=0.037,
        r_out=0.0062,
        w_in=0.098,
        h_in=0.024,
        r_in=0.004,
        depth=0.0032,
        center=(0.0, 0.0326, 0.0445),
        col=col_details,
        segs=12,
    )
    create_rounded_prism_y(
        "02_Rear_Radiator_Plate",
        w=0.100,
        d=0.0026,
        h=0.026,
        r=0.0042,
        center=(0.0, 0.0332, 0.0445),
        col=col_details,
        segs=12,
    )
    create_rounded_prism_y(
        "02_Rear_IO_Plate", w=0.047, d=0.0024, h=0.013, r=0.0036, center=(0.0, 0.0322, 0.015), col=col_details, segs=10
    )
    create_rounded_ring_y(
        "02_Port_USBC_Rim",
        w_out=0.0094,
        h_out=0.0036,
        r_out=0.0016,
        w_in=0.0080,
        h_in=0.0024,
        r_in=0.0010,
        depth=0.0026,
        center=(-0.0085, 0.0333, 0.015),
        col=col_details,
        segs=8,
    )
    create_rounded_prism_y(
        "02_Port_USBC_Tongue",
        w=0.0064,
        d=0.0020,
        h=0.0007,
        r=0.0002,
        center=(-0.0085, 0.0328, 0.015),
        col=col_details,
        segs=4,
    )
    create_rounded_ring_y(
        "02_Port_AUX_Collar",
        w_out=0.0062,
        h_out=0.0062,
        r_out=0.00305,
        w_in=0.0036,
        h_in=0.0036,
        r_in=0.00175,
        depth=0.0028,
        center=(0.011, 0.0334, 0.015),
        col=col_details,
        segs=8,
    )

    # ---- TIER 2: Top Control Bed, 5 CNC Buttons & Status LED ----
    create_rounded_prism_z(
        "02_Top_Control_Bed", w=0.095, d=0.019, h=0.0010, r=0.0062, center=(0.0, 0.0, 0.0736), col=col_details, segs=12
    )
    button_specs: Sequence[Tuple[str, float, float, float, float]] = [
        ("02_Btn_Power", -0.036, 0.010, 0.010, 0.0048),
        ("02_Btn_Bluetooth", -0.019, 0.010, 0.010, 0.0048),
        ("02_Btn_VolDown", -0.002, 0.011, 0.010, 0.0032),
        ("02_Btn_PlayPause", 0.016, 0.013, 0.010, 0.0035),
        ("02_Btn_VolUp", 0.035, 0.011, 0.010, 0.0032),
    ]
    for bname, bx, bw, bd, br in button_specs:
        create_rounded_prism_z(bname, w=bw, d=bd, h=0.0015, r=br, center=(bx, 0.0, 0.07425), col=col_details, segs=10)

    led_mesh = bpy.data.meshes.new("02_Status_LED_Mesh")
    led_obj = bpy.data.objects.new("02_Status_LED", led_mesh)
    col_details.objects.link(led_obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.0018, radius2=0.0016, depth=0.0022)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(led_mesh)
    bm.free()
    led_obj.location = Vector((-0.062, -0.014, 0.0739))  # top strictly flush at Z = 0.0750 m

    # ---- TIER 3: Pre-chamfer front/back rim + clean vertices ----
    bm = bmesh.new()
    bm.from_mesh(main_shell.data)
    rim_edges = [
        e for e in bm.edges if abs(abs(e.verts[0].co.y) - 0.035) < 1e-4 and abs(abs(e.verts[1].co.y) - 0.035) < 1e-4
    ]
    bmesh.ops.bevel(
        bm,
        geom=rim_edges,
        offset=0.0018,
        offset_type="OFFSET",
        segments=3,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(main_shell.data)
    bm.free()
    main_shell.data.update()

    # ---- TIER 3: 1.0 mm CNC Panel Seams ----
    create_perimeter_seam_cutter("FrontPerimeter_1mm", -0.020, col_cutters, main_shell, gap_width=0.001, groove_depth=0.0016)
    create_perimeter_seam_cutter("RearPerimeter_1mm", 0.022, col_cutters, main_shell, gap_width=0.001, groove_depth=0.0015)

    z_top_start = H_TOTAL + 0.003
    hs_detailing.create_parametric_panel_cutter(
        name="TopParam_Left_1mm",
        points=[(-0.056, -0.0202, z_top_start), (-0.056, 0.0222, z_top_start)],
        host_obj=main_shell,
        cutters_col=col_cutters,
        cut_depth=-0.0044,
        gap_width=0.001,
        corner_bevel=0.0,
        bevel_segments=3,
        screw_axis="Z",
    )
    hs_detailing.create_parametric_panel_cutter(
        name="TopParam_Right_1mm",
        points=[(0.056, -0.0202, z_top_start), (0.056, 0.0222, z_top_start)],
        host_obj=main_shell,
        cutters_col=col_cutters,
        cut_depth=-0.0044,
        gap_width=0.001,
        corner_bevel=0.0,
        bevel_segments=3,
        screw_axis="Z",
    )
    hs_detailing.create_parametric_panel_cutter(
        name="TopParam_ControlAccent_1mm",
        points=[
            (-0.0562, 0.0145, z_top_start),
            (-0.044, 0.0145, z_top_start),
            (0.044, 0.0145, z_top_start),
            (0.0562, 0.0145, z_top_start),
        ],
        host_obj=main_shell,
        cutters_col=col_cutters,
        cut_depth=-0.0042,
        gap_width=0.001,
        corner_bevel=0.0025,
        bevel_segments=3,
        screw_axis="Z",
    )

    # ---- TIER 3: 4 Seamless Rear Fasteners ----
    for fname, fx, fz in (
        ("02_Fastener_Rear_TL", -0.072, 0.058),
        ("02_Fastener_Rear_TR", 0.072, 0.058),
        ("02_Fastener_Rear_BL", -0.072, 0.017),
        ("02_Fastener_Rear_BR", 0.072, 0.017),
    ):
        create_seamless_rear_fastener(fname, fx, fz, main_shell, col_details)

    # ---- TIER 3: Hard-Surface Modifier Stacks (AFTER Booleans) ----
    hs_audit.apply_hs_stack(main_shell, bevel_width=0.00032, bevel_segments=3, angle_limit_deg=30.0, add_weighted_normal=True)
    bevel_overrides = {
        "02_Rubber_Base": (0.0008, 3),
        "02_Front_Grille_Bezel": (0.0004, 2),
        "02_Front_Grille_Plate": (0.00018, 2),
        "02_Rear_Radiator_Surround": (0.0005, 2),
        "02_Rear_Radiator_Plate": (0.0005, 2),
        "02_Rear_IO_Plate": (0.0003, 2),
        "02_Port_USBC_Rim": (0.00018, 2),
        "02_Port_AUX_Collar": (0.0002, 2),
        "02_Top_Control_Bed": (0.0003, 2),
        "02_Btn_Power": (0.00035, 3),
        "02_Btn_Bluetooth": (0.00035, 3),
        "02_Btn_VolDown": (0.00035, 3),
        "02_Btn_PlayPause": (0.00035, 3),
        "02_Btn_VolUp": (0.00035, 3),
        "02_Status_LED": (0.0002, 2),
    }
    for oname, (bw, bsegs) in bevel_overrides.items():
        obj = bpy.data.objects.get(oname)
        if obj is not None:
            hs_audit.apply_hs_stack(obj, bevel_width=bw, bevel_segments=bsegs, angle_limit_deg=30.0, add_weighted_normal=True)

    for oname in ("02_Driver_Left", "02_Driver_Right", "02_Front_Acoustic_Baffle"):
        obj = bpy.data.objects.get(oname)
        if obj is not None:
            hs_audit.apply_transform_safe(obj, location=False, rotation=False, scale=True)
            obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
            obj.data.update()

    for cutter in col_cutters.objects:
        cutter.hide_render = True
        cutter.hide_viewport = True

    # Box UV projection on all visible speaker meshes
    cutter_names = {o.name for o in col_cutters.objects}
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name not in cutter_names:
            ensure_box_uvs(obj, scale=5.0)

    # ---- LOOKDEV: PBR Materials, Cyclorama, 3-Point Studio & Hero Camera ----
    mats = build_materials()
    assignments = {
        "01_Main_Shell": mats["alu"],
        "02_Rubber_Base": mats["rubber"],
        "02_Front_Grille_Bezel": mats["dark_alu"],
        "02_Front_Grille_Plate": mats["dark_alu"],
        "02_Front_Acoustic_Baffle": mats["baffle"],
        "02_Driver_Left": mats["driver"],
        "02_Driver_Right": mats["driver"],
        "02_Rear_Radiator_Surround": mats["rubber"],
        "02_Rear_Radiator_Plate": mats["alu"],
        "02_Rear_IO_Plate": mats["dark_alu"],
        "02_Port_USBC_Rim": mats["steel"],
        "02_Port_USBC_Tongue": mats["abs"],
        "02_Port_AUX_Collar": mats["steel"],
        "02_Top_Control_Bed": mats["rubber"],
        "02_Btn_Power": mats["alu"],
        "02_Btn_Bluetooth": mats["alu"],
        "02_Btn_VolDown": mats["alu"],
        "02_Btn_PlayPause": mats["alu"],
        "02_Btn_VolUp": mats["alu"],
        "02_Status_LED": mats["led"],
        "02_Fastener_Rear_TL": mats["steel"],
        "02_Fastener_Rear_TR": mats["steel"],
        "02_Fastener_Rear_BL": mats["steel"],
        "02_Fastener_Rear_BR": mats["steel"],
    }
    for oname, mat in assignments.items():
        obj = bpy.data.objects.get(oname)
        if obj is not None and obj.type == "MESH":
            obj.data.materials.clear()
            obj.data.materials.append(mat)

    create_cyclorama(col_rig, mats["cyc"])

    target_center = (0.0, 0.0, H_TOTAL * 0.5)
    studio_info = studio_presets.setup_product_studio(
        target_center=target_center,
        target_size=W,
        collection_name="00_RIG_CAM",
    )

    world = bpy.context.scene.world or bpy.data.worlds.new("Studio_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.04, 0.042, 0.048, 1.0)
    wbg.inputs["Strength"].default_value = 0.25
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    dist = studio_presets.compute_camera_distance(max_dim=W, focal_mm=85.0, fill_ratio=0.68)
    cam_data = bpy.data.cameras.new("Hero_Cam")
    cam_data.lens = 85.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = dist
    cam_data.dof.aperture_fstop = 8.0
    cam_obj = bpy.data.objects.new("Hero_Cam", cam_data)
    col_rig.objects.link(cam_obj)
    cam_obj.location = Vector((dist * 0.60, -dist * 0.74, target_center[2] + dist * 0.25))
    studio_presets._aim_object_at(cam_obj, target_center)
    bpy.context.scene.camera = cam_obj

    studio_presets.configure_agx_render(engine="CYCLES", samples=64, res_x=1280, res_y=960)
    device_label = enable_cycles_gpu_if_available()

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.update()

    audit_report = hs_audit.audit_scene()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    nm_solids: Dict[str, int] = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.name in cutter_names or "Fastener" in obj.name:
            continue
        ev = obj.evaluated_get(depsgraph)
        em = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(em)
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        bm.free()
        ev.to_mesh_clear()
        if nm > 0:
            nm_solids[obj.name] = nm

    print("=== BT SPEAKER ALU180 AUDIT REPORT ===")
    print("passed:", audit_report["passed"])
    print("mesh_count:", audit_report["mesh_count"], "| base_tris_est:", audit_report["total_tris_est"])
    print("unapplied_scale_objects:", audit_report["unapplied_scale_objects"])
    print("render_visible_cutters:", audit_report["render_visible_cutters"])
    print("non_manifold_closed_solids:", nm_solids)
    print("studio:", studio_info, "| cycles_device:", device_label)
    print("overlap(base vs shell):", hs_audit.verify_overlap(rubber_base, main_shell))

    return audit_report


if __name__ == "__main__":
    build_speaker_scene()
