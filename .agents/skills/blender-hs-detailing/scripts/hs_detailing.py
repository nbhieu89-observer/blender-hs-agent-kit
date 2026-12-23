"""
Hard-Surface Detailing Helpers for Blender MCP (Native bpy/bmesh, Zero Add-ons).

Translated from Bryant Momo Koshu's hard-surface techniques:
1. `apply_seamless_surface_blend`: Shrinkwrap + Data Transfer (Custom Normals) for 3D bolts/details.
2. `create_parametric_panel_cutter`: 1D Polyline -> Screw(0 deg) -> Bevel (above Solidify!) -> Solidify -> Boolean Difference.
3. `create_catenary_cable`: Natural hanging Bezier cable between two 3D points with droop & radius control.
4. `create_braided_wireframe_sleeve`: 16-seg cylinder -> Poke -> Tris-to-Quads (45 deg weave) -> Wireframe + Array + Curve.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import bpy  # type: ignore
    import bmesh  # type: ignore
    from mathutils import Vector  # type: ignore
    IN_BLENDER = True
except ImportError:
    bpy = None
    bmesh = None
    Vector = None
    IN_BLENDER = False

DEFAULT_SKIRT_WEIGHTS: Tuple[float, ...] = (1.0, 0.8, 0.6, 0.4, 0.2)


def _require_blender() -> None:
    if not IN_BLENDER:
        raise RuntimeError("This function must be executed inside Blender's Python environment.")


def compute_catenary_midpoint(
    p1: Tuple[float, float, float],
    p2: Tuple[float, float, float],
    droop: float = 0.05,
) -> Tuple[float, float, float]:
    """Compute a natural sagging midpoint between p1 and p2 along -Z (unit-testable outside Blender)."""
    if droop < 0:
        raise ValueError("droop must be non-negative")
    mx = (p1[0] + p2[0]) * 0.5
    my = (p1[1] + p2[1]) * 0.5
    mz = (p1[2] + p2[2]) * 0.5 - droop
    return (round(mx, 6), round(my, 6), round(mz, 6))


def compute_skirt_ring_weights(ring_count: int = 5) -> List[float]:
    """Return linearly graduated vertex weights from 1.0 (outer edge) down toward inner transition."""
    if ring_count < 1:
        raise ValueError("ring_count must be >= 1")
    if ring_count == 5:
        return list(DEFAULT_SKIRT_WEIGHTS)
    step = 1.0 / ring_count
    return [round(max(0.0, 1.0 - i * step), 4) for i in range(ring_count)]


def apply_seamless_surface_blend(
    detail_obj: Any,
    host_obj: Any,
    vg_name: str = "BlendSkirt",
    parent_to_host: bool = True,
) -> Dict[str, Any]:
    """
    Blend a 3D detail mesh (bolt, vent, housing) seamlessly onto a curved host mesh
    using Shrinkwrap + Data Transfer (Custom Normals / Nearest Face Interpolated).
    """
    _require_blender()
    if vg_name not in detail_obj.vertex_groups:
        raise ValueError(f"Vertex group '{vg_name}' must exist on '{detail_obj.name}' with graduated skirt weights.")

    # Smooth shading required for custom loop normals
    mesh = detail_obj.data
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()

    sw = detail_obj.modifiers.get("HS_Shrinkwrap") or detail_obj.modifiers.new("HS_Shrinkwrap", "SHRINKWRAP")
    sw.target = host_obj
    sw.vertex_group = vg_name
    sw.wrap_method = "NEAREST_SURFACEPOINT"

    dt = detail_obj.modifiers.get("HS_DataTransfer") or detail_obj.modifiers.new("HS_DataTransfer", "DATA_TRANSFER")
    dt.object = host_obj
    dt.vertex_group = vg_name
    dt.use_loop_data = True
    dt.data_types_loops = {"CUSTOM_NORMAL"}
    dt.loop_mapping = "POLYINTERP_NEAREST"

    if parent_to_host:
        detail_obj.parent = host_obj
        detail_obj.matrix_parent_inverse = host_obj.matrix_world.inverted()

    return {"detail": detail_obj.name, "host": host_obj.name, "modifiers": [sw.name, dt.name]}


def create_parametric_panel_cutter(
    name: str,
    points: Sequence[Tuple[float, float, float]],
    host_obj: Any,
    cutters_col: Any,
    cut_depth: float = 0.025,
    gap_width: float = 0.0012,
    corner_bevel: float = 0.003,
    bevel_segments: int = 3,
    screw_axis: str = "Y",
) -> Any:
    """
    Build a non-destructive 1D polyline panel-line cutter:
      Screw (angle=0, steps=1) -> Bevel (ABOVE Solidify!) -> Solidify -> Boolean Difference on host_obj.
    """
    _require_blender()
    if len(points) < 2:
        raise ValueError("Panel cutter polyline requires at least 2 points.")

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    cutter = bpy.data.objects.new(name, mesh)
    cutters_col.objects.link(cutter)

    bm = bmesh.new()
    verts = [bm.verts.new(p) for p in points]
    for i in range(len(verts) - 1):
        bm.edges.new((verts[i], verts[i + 1]))
    bm.to_mesh(mesh)
    bm.free()

    # 1. Screw modifier (0 deg) extrudes 1D polyline into a ribbon
    screw = cutter.modifiers.new("Panel_Screw", "SCREW")
    screw.axis = screw_axis
    screw.angle = 0.0
    screw.screw_offset = cut_depth
    screw.steps = 1
    screw.render_steps = 1
    screw.use_normal_calculate = True

    # 2. Bevel MUST sit above Solidify to round polyline corners cleanly
    if corner_bevel > 0:
        bev = cutter.modifiers.new("Panel_CornerBevel", "BEVEL")
        bev.affect = "EDGES"
        bev.width = corner_bevel
        bev.segments = bevel_segments
        bev.use_clamp_overlap = True

    # 3. Solidify controls exact panel gap width
    sol = cutter.modifiers.new("Panel_Width", "SOLIDIFY")
    sol.thickness = gap_width
    sol.offset = 0.0
    sol.use_even_offset = True

    cutter.display_type = "WIRE"
    cutter.hide_render = True
    cutter.hide_viewport = True

    bool_mod = host_obj.modifiers.new(name=f"PanelCut_{name}", type="BOOLEAN")
    bool_mod.operation = "DIFFERENCE"
    bool_mod.solver = "EXACT"
    bool_mod.object = cutter

    return cutter


def create_catenary_cable(
    name: str,
    p1: Tuple[float, float, float],
    p2: Tuple[float, float, float],
    droop: float = 0.05,
    radius: float = 0.008,
    bevel_resolution: int = 8,
    collection: Optional[Any] = None,
) -> Any:
    """Create a smooth hanging Bezier cable spanning p1 -> midpoint(droop) -> p2."""
    _require_blender()
    curve_data = bpy.data.curves.new(name=f"{name}_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 24
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = bevel_resolution
    curve_data.use_fill_caps = True

    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(2)  # 3 control points total

    mid = compute_catenary_midpoint(p1, p2, droop=droop)
    coords = [p1, mid, p2]
    for bp, co in zip(spline.bezier_points, coords):
        bp.co = Vector(co)
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"

    obj = bpy.data.objects.new(name, curve_data)
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def create_braided_wireframe_sleeve(
    name: str,
    cable_obj: Any,
    radius: float = 0.010,
    segment_length: float = 0.04,
    radial_segments: int = 16,
    ring_cuts: int = 4,
    wire_thickness: float = 0.0012,
    collection: Optional[Any] = None,
) -> Any:
    """
    Create a 45-degree diagonal braided wireframe mesh sleeve mounted along `cable_obj`:
      16-seg open cylinder -> loop cuts -> Poke Faces -> Tris-to-Quads -> Wireframe -> Array(FIT_CURVE) -> Curve.
    """
    _require_blender()
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    sleeve = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.scene.collection).objects.link(sleeve)

    bm = bmesh.new()
    # Align cylinder axis along +X so Blender Curve modifier deform_axis='POS_X' follows smoothly
    bmesh.ops.create_cone(
        bm,
        cap_ends=False,
        cap_tris=False,
        segments=radial_segments,
        radius1=radius,
        radius2=radius,
        depth=segment_length,
    )
    # Rotate local Z cylinder onto +X axis
    from mathutils import Matrix  # type: ignore

    bmesh.ops.transform(bm, matrix=Matrix.Rotation(math.radians(90.0), 4, "Y"), verts=bm.verts)

    # Add ring subdivisions along the sleeve length (edges parallel to X)
    axial_edges = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1e-4]
    if ring_cuts > 0 and axial_edges:
        bmesh.ops.subdivide_edges(bm, edges=axial_edges, cuts=ring_cuts, use_grid_fill=False)

    # Poke Faces -> Triangles to Quads produces the signature 45-degree diamond weave!
    bmesh.ops.poke(bm, faces=list(bm.faces))
    bmesh.ops.join_triangles(
        bm,
        faces=list(bm.faces),
        angle_face_threshold=math.radians(40.0),
        angle_shape_threshold=math.radians(40.0),
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    wf = sleeve.modifiers.new("Braid_Wireframe", "WIREFRAME")
    wf.thickness = wire_thickness
    wf.use_even_offset = True
    wf.use_boundary = True

    arr = sleeve.modifiers.new("Braid_Array", "ARRAY")
    arr.fit_type = "FIT_CURVE"
    arr.curve = cable_obj
    arr.use_relative_offset = True
    arr.relative_offset_displace = (1.0, 0.0, 0.0)
    arr.use_merge_vertices = True

    curv = sleeve.modifiers.new("Braid_Curve", "CURVE")
    curv.object = cable_obj
    curv.deform_axis = "POS_X"

    sleeve.location = cable_obj.location
    return sleeve
