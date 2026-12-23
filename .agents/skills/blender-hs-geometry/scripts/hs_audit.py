"""
Hard-Surface Geometry Audit & Modifier Helpers for Blender MCP.

Load or execute inside Blender (via Blender MCP `execute_blender_code`) to:
1. Measure exact world-space bounding boxes (`verify_bounds`).
2. Verify contact/overlap between mating parts (`verify_overlap`).
3. Apply a clean hard-surface modifier stack (`apply_hs_stack`).
4. Audit the entire scene for unapplied scales, bad normals, or visible cutters (`audit_scene`).

Safe to import outside Blender for static syntax checks; Blender calls require `bpy`.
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


def _require_blender() -> None:
    if not IN_BLENDER:
        raise RuntimeError("This function must be executed inside Blender's Python environment.")


def setup_metric_scene(unit_scale: float = 1.0) -> None:
    """Configure the active Blender scene for real-world metric hard-surface modeling."""
    _require_blender()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = unit_scale
    scene.unit_settings.length_unit = "METERS"


def ensure_collections(
    names: Sequence[str] = ("00_RIG_CAM", "01_PRIMARY", "02_DETAILS", "03_PROPS", "99_CUTTERS")
) -> Dict[str, Any]:
    """Ensure standard hard-surface organizational collections exist."""
    _require_blender()
    scene_root = bpy.context.scene.collection
    result: Dict[str, Any] = {}
    for name in names:
        col = bpy.data.collections.get(name)
        if col is None:
            col = bpy.data.collections.new(name)
            scene_root.children.link(col)
        if name == "99_CUTTERS":
            col.hide_render = True
        result[name] = col
    return result


def compute_bounds_from_points(points: Sequence[Tuple[float, float, float]]) -> Dict[str, Any]:
    """Pure-Python AABB computation from world-space points (also unit-testable outside Blender)."""
    if not points:
        raise ValueError("Cannot compute bounds from empty point list.")
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    min_z, max_z = min(zs), max(zs)
    return {
        "min": (round(min_x, 6), round(min_y, 6), round(min_z, 6)),
        "max": (round(max_x, 6), round(max_y, 6), round(max_z, 6)),
        "size": (
            round(max_x - min_x, 6),
            round(max_y - min_y, 6),
            round(max_z - min_z, 6),
        ),
        "center": (
            round((min_x + max_x) * 0.5, 6),
            round((min_y + max_y) * 0.5, 6),
            round((min_z + max_z) * 0.5, 6),
        ),
    }


def check_aabb_relation(
    bounds_a: Dict[str, Any],
    bounds_b: Dict[str, Any],
    tolerance: float = 0.0005,
) -> Dict[str, Any]:
    """
    Compare two AABBs and report overlap depth or gap distance along each axis.
    Positive axis_overlap means penetration; negative means an air gap.
    """
    a_min, a_max = bounds_a["min"], bounds_a["max"]
    b_min, b_max = bounds_b["min"], bounds_b["max"]
    axis_overlaps = [
        min(a_max[i], b_max[i]) - max(a_min[i], b_min[i])
        for i in range(3)
    ]
    min_overlap = min(axis_overlaps)
    if min_overlap > tolerance:
        status = "OVERLAPPING"
    elif min_overlap >= -tolerance:
        status = "TOUCHING"
    else:
        status = "GAP"

    return {
        "status": status,
        "axis_overlap_m": tuple(round(v, 6) for v in axis_overlaps),
        "min_clearance_or_overlap_m": round(min_overlap, 6),
    }


def verify_bounds(obj: Any) -> Dict[str, Any]:
    """Return evaluated world-space AABB for a Blender mesh object."""
    _require_blender()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    world_corners = [tuple(eval_obj.matrix_world @ Vector(corner)) for corner in eval_obj.bound_box]
    info = compute_bounds_from_points(world_corners)
    info["name"] = obj.name
    return info


def verify_overlap(obj_a: Any, obj_b: Any, tolerance: float = 0.0005) -> Dict[str, Any]:
    """Verify whether two Blender objects touch, overlap cleanly, or have an unintended gap."""
    _require_blender()
    ba = verify_bounds(obj_a)
    bb = verify_bounds(obj_b)
    rel = check_aabb_relation(ba, bb, tolerance=tolerance)
    rel["objects"] = (obj_a.name, obj_b.name)
    return rel


def apply_transform_safe(obj: Any, location: bool = False, rotation: bool = True, scale: bool = True) -> None:
    """Apply transforms safely without corrupting unrelated scene selections."""
    _require_blender()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=location, rotation=rotation, scale=scale)


def apply_hs_stack(
    obj: Any,
    bevel_width: float = 0.001,
    bevel_segments: int = 3,
    angle_limit_deg: float = 30.0,
    add_weighted_normal: bool = True,
) -> None:
    """
    Apply standard hard-surface non-destructive finishing stack:
    1. Apply scale (must be 1,1,1)
    2. Smooth polygons
    3. Angle-based clamped Bevel
    4. WeightedNormal for artifact-free flat reflections
    """
    _require_blender()
    if obj.type != "MESH":
        return

    apply_transform_safe(obj, location=False, rotation=False, scale=True)

    mesh = obj.data
    if len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()

    bevel = obj.modifiers.get("HS_Bevel") or obj.modifiers.new(name="HS_Bevel", type="BEVEL")
    bevel.limit_method = "ANGLE"
    bevel.angle_limit = math.radians(angle_limit_deg)
    bevel.width = bevel_width
    bevel.segments = bevel_segments
    bevel.use_clamp_overlap = True
    bevel.miter_outer = "MITER_ARC"

    if add_weighted_normal:
        wn = obj.modifiers.get("HS_WeightedNormal") or obj.modifiers.new(
            name="HS_WeightedNormal", type="WEIGHTED_NORMAL"
        )
        wn.keep_sharp = True
        wn.weight = 50


def audit_scene(scale_tol: float = 1e-3, cutter_collection_name: str = "99_CUTTERS") -> Dict[str, Any]:
    """
    Audit all visible mesh objects in the scene for common AI-generated hard-surface bugs:
    - Unapplied or non-uniform scale
    - Negative scale (flipped normals)
    - Zero-polygon empty meshes
    - Cutters accidentally left visible in render
    """
    _require_blender()
    report: Dict[str, Any] = {
        "mesh_count": 0,
        "total_tris_est": 0,
        "unapplied_scale_objects": [],
        "negative_scale_objects": [],
        "empty_meshes": [],
        "render_visible_cutters": [],
        "bounds_summary": [],
    }

    cutters_col = bpy.data.collections.get(cutter_collection_name)
    cutter_names = set(obj.name for obj in cutters_col.objects) if cutters_col else set()

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if obj.name in cutter_names:
            if not obj.hide_render:
                report["render_visible_cutters"].append(obj.name)
            continue

        report["mesh_count"] += 1
        sx, sy, sz = obj.scale
        if any(s < 0 for s in (sx, sy, sz)):
            report["negative_scale_objects"].append(obj.name)
        if any(abs(s - 1.0) > scale_tol for s in (sx, sy, sz)):
            report["unapplied_scale_objects"].append((obj.name, (round(sx, 4), round(sy, 4), round(sz, 4))))

        poly_count = len(obj.data.polygons)
        if poly_count == 0:
            report["empty_meshes"].append(obj.name)
        else:
            report["total_tris_est"] += sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
            report["bounds_summary"].append(verify_bounds(obj))

    report["passed"] = (
        not report["unapplied_scale_objects"]
        and not report["negative_scale_objects"]
        and not report["empty_meshes"]
        and not report["render_visible_cutters"]
    )
    return report
