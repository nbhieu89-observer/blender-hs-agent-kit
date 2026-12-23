# Reusable `bpy` & `bmesh` Patterns for Hard-Surface Modeling

Use these context-safe patterns instead of fragile `bpy.ops.mesh.*` sequences.

## 1. Create an Exact Metric Box via `bmesh` (Bottom-Center Origin)
```python
import bpy
import bmesh
from mathutils import Matrix

def create_metric_box(name, width_x, depth_y, height_z, location=(0.0, 0.0, 0.0), collection=None):
    """Create a box with bottom-center at local (0,0,0) and clean scale=(1,1,1)."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    target_col = collection or bpy.context.scene.collection
    target_col.objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    scale_mat = Matrix.Diagonal((width_x, depth_y, height_z, 1.0))
    trans_mat = Matrix.Translation((0.0, 0.0, height_z * 0.5))
    bmesh.ops.transform(bm, matrix=trans_mat @ scale_mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.location = location
    return obj
```

## 2. Create a Strut / Pipe / Rail Spanning Exact Point A to Point B
Avoids broken Euler cylinder rotations completely:
```python
import bpy
import bmesh
from mathutils import Vector, Matrix

def create_beam_between(name, p1, p2, radius=0.015, segments=24, collection=None):
    """Create a clean cylinder spanning exactly from Vector p1 to Vector p2."""
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-6:
        raise ValueError("p1 and p2 are identical")

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)

    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=length,
    )
    rot_quat = Vector((0.0, 0.0, 1.0)).rotation_difference(diff.normalized())
    mid = (v1 + v2) * 0.5
    mat = Matrix.Translation(mid) @ rot_quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj
```

## 3. Clean Non-Destructive Boolean Cutout
```python
def add_boolean_cut(target_obj, cutter_obj, cutters_col, operation='DIFFERENCE', solver='EXACT'):
    """Apply a clean Boolean modifier and hide the cutter from final render."""
    # Move cutter to cutters collection
    for col in list(cutter_obj.users_collection):
        col.objects.unlink(cutter_obj)
    cutters_col.objects.link(cutter_obj)
    cutter_obj.display_type = 'WIRE'
    cutter_obj.hide_render = True
    cutter_obj.hide_viewport = True

    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = solver
    mod.object = cutter_obj
    return mod
```

## 4. Architectural Wall With Exact Window/Door Opening
```python
def create_wall_with_opening(name, length_x, thickness_y, height_z, opening, location=(0, 0, 0), main_col=None, cutters_col=None):
    """
    opening: dict(offset_x=..., sill_z=..., width=..., height=...)
    offset_x is measured from the wall's left edge (-length_x/2).
    """
    wall = create_metric_box(name, length_x, thickness_y, height_z, location=location, collection=main_col)
    if opening:
        cx = location[0] - length_x * 0.5 + opening["offset_x"] + opening["width"] * 0.5
        cy = location[1]
        cz = location[2] + opening["sill_z"]
        cutter = create_metric_box(
            f"{name}_Cut",
            opening["width"],
            thickness_y + 0.04,  # Extend 20mm past both wall faces to avoid coplanar artifacts
            opening["height"],
            location=(cx, cy, cz),
            collection=cutters_col,
        )
        add_boolean_cut(wall, cutter, cutters_col)
    return wall
```

## 5. Smooth Shading Without Shading Artifacts (Blender 4.1+ / 5.x Safe)
Note: `mesh.use_auto_smooth` was removed in Blender 4.1+. Always use smooth faces + `WeightedNormal` or `EdgeSplit`/`Bevel`:
```python
def set_hard_surface_shading(obj):
    mesh = obj.data
    if hasattr(mesh, "polygons"):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()
```
