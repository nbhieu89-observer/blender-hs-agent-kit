"""
Studio Product Lighting, Architectural Daylight & 4-View Inspection Camera Rig for Blender MCP.

Execute inside Blender to:
1. Build a softbox 3-point product studio (`setup_product_studio`).
2. Build a physical Nishita architectural sky (`setup_archviz_daylight`).
3. Render 4 calibrated inspection views (`render_4views`) for Visual Critique Loop.
"""

from __future__ import annotations

import math
import os
from typing import Any, Dict, List, Tuple

try:
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
    IN_BLENDER = True
except ImportError:
    bpy = None
    Vector = None
    IN_BLENDER = False


def _require_blender() -> None:
    if not IN_BLENDER:
        raise RuntimeError("This function must be executed inside Blender's Python environment.")


def compute_camera_distance(max_dim: float, focal_mm: float = 85.0, sensor_mm: float = 36.0, fill_ratio: float = 0.65) -> float:
    """Compute camera distance so an object of `max_dim` fills `fill_ratio` of frame height."""
    if max_dim <= 0 or focal_mm <= 0 or sensor_mm <= 0 or not (0.1 <= fill_ratio <= 0.95):
        raise ValueError("Invalid camera framing parameters.")
    fov_rad = 2.0 * math.atan(sensor_mm / (2.0 * focal_mm))
    return round((max_dim / fill_ratio) / (2.0 * math.tan(fov_rad * 0.5)), 4)


def configure_agx_render(engine: str = "CYCLES", samples: int = 64, res_x: int = 1024, res_y: int = 1024) -> None:
    """Configure clean AgX color management and preview/final render settings."""
    _require_blender()
    scene = bpy.context.scene
    scene.render.engine = engine
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    if engine == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True


def _aim_object_at(obj: Any, target: Tuple[float, float, float]) -> None:
    direction = Vector(target) - obj.location
    rot_quat = direction.to_track_quat("-Z", "Y")
    obj.rotation_euler = rot_quat.to_euler()


def setup_product_studio(
    target_center: Tuple[float, float, float] = (0.0, 0.0, 0.15),
    target_size: float = 0.30,
    collection_name: str = "00_RIG_CAM",
) -> Dict[str, Any]:
    """Create calibrated 3-point softbox lighting scaled automatically to product dimensions."""
    _require_blender()
    col = bpy.data.collections.get(collection_name) or bpy.data.collections.new(collection_name)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)

    cx, cy, cz = target_center
    d = max(target_size * 3.0, 0.8)

    lights_spec = [
        ("Studio_Key", (cx + d * 0.85, cy - d * 0.85, cz + d * 0.75), d * 0.6, 80.0 * (d ** 2), (1.0, 0.97, 0.94)),
        ("Studio_Fill", (cx - d * 1.1, cy - d * 0.65, cz + d * 0.45), d * 0.9, 28.0 * (d ** 2), (0.90, 0.95, 1.0)),
        ("Studio_Rim", (cx - d * 0.4, cy + d * 1.0, cz + d * 0.85), d * 0.45, 55.0 * (d ** 2), (1.0, 1.0, 1.0)),
    ]

    created = []
    for name, loc, size, energy, color in lights_spec:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size
        ldata.size_y = size * 0.65
        ldata.energy = energy
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        _aim_object_at(lobj, target_center)
        col.objects.link(lobj)
        created.append(lobj.name)

    return {"lights": created, "scale_ref_m": round(d, 3)}


def setup_archviz_daylight(sun_elevation_deg: float = 32.0, sun_rotation_deg: float = 45.0, strength: float = 0.4) -> None:
    """Configure a physical Nishita Sky Texture world for architectural interior/exterior renders."""
    _require_blender()
    world = bpy.context.scene.world or bpy.data.worlds.new("Archviz_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(sun_elevation_deg)
    sky.sun_rotation = math.radians(sun_rotation_deg)
    bg.inputs["Strength"].default_value = strength

    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def render_4views(
    output_dir: str,
    target_center: Tuple[float, float, float] = (0.0, 0.0, 0.15),
    max_dim: float = 0.35,
    focal_mm: float = 85.0,
    res: int = 768,
) -> List[str]:
    """
    Render 4 standardized critique images (front, right, back, hero_34) into `output_dir`.
    Returns the list of generated PNG file paths for the Visual Critique Loop.
    """
    _require_blender()
    os.makedirs(output_dir, exist_ok=True)
    scene = bpy.context.scene
    dist = compute_camera_distance(max_dim=max_dim, focal_mm=focal_mm)
    cx, cy, cz = target_center

    cam_data = bpy.data.cameras.new("Critique_Cam")
    cam_data.lens = focal_mm
    cam_obj = bpy.data.objects.new("Critique_Cam", cam_data)
    scene.collection.objects.link(cam_obj)
    prev_cam = scene.camera
    scene.camera = cam_obj

    prev_x, prev_y = scene.render.resolution_x, scene.render.resolution_y
    scene.render.resolution_x = res
    scene.render.resolution_y = res

    views = [
        ("01_front.png", (cx, cy - dist, cz)),
        ("02_right.png", (cx + dist, cy, cz)),
        ("03_back.png", (cx, cy + dist, cz)),
        ("04_hero_34.png", (cx + dist * 0.68, cy - dist * 0.72, cz + dist * 0.42)),
    ]

    outputs: List[str] = []
    try:
        for filename, loc in views:
            cam_obj.location = loc
            _aim_object_at(cam_obj, target_center)
            out_path = os.path.join(output_dir, filename)
            scene.render.filepath = out_path
            bpy.ops.render.render(write_still=True)
            outputs.append(out_path)
    finally:
        scene.camera = prev_cam
        scene.render.resolution_x = prev_x
        scene.render.resolution_y = prev_y
        bpy.data.objects.remove(cam_obj, do_unlink=True)
        bpy.data.cameras.remove(cam_data, do_unlink=True)

    return outputs
