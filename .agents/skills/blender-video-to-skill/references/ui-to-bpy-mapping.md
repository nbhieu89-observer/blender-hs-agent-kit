# Blender Tutorial UI Hotkeys → Deterministic `bpy` / `bmesh` Mapping

When extracting techniques from YouTube tutorials, always translate visual/mouse operations into context-independent Python code.

| Tutorial UI Action / Hotkey | Do NOT Write in Skill | Deterministic `bpy` / `bmesh` Equivalent |
| :--- | :--- | :--- |
| **Add Cube & Scale (`Shift+A` → `S`)** | "Add a cube and scale it to look right" | Build via `bmesh.ops.create_cube(bm, size=1.0)` + `Matrix.Diagonal((w, d, h, 1.0))` so `obj.scale == (1, 1, 1)` |
| **Apply Scale (`Ctrl+A` → Scale)** | "Remember to press Ctrl+A" | `apply_transform_safe(obj, scale=True)` before adding any modifier |
| **Bevel Edges (`Ctrl+B` + scroll)** | "Bevel the sharp edges nicely" | `mod = obj.modifiers.new("HS_Bevel", "BEVEL"); mod.limit_method = "ANGLE"; mod.angle_limit = radians(30); mod.width = 0.001; mod.segments = 3; mod.use_clamp_overlap = True` |
| **Extrude / Inset (`I` then `E`)** | "Inset the front face and push inward" | In `bmesh`: `bmesh.ops.inset_individual(bm, faces=target_faces, thickness=0.005, depth=-0.003)` |
| **Loop Cut (`Ctrl+R`)** | "Add 2 supporting loop cuts" | In `bmesh`: `bmesh.ops.subdivide_edges(bm, edges=ring_edges, cuts=2, use_grid_fill=False)` or use Bevel + WeightedNormal instead of manual subsurf loops |
| **Boolean Cut (`Bool Tool` / `Ctrl+-`)** | "Use Bool Tool difference" | `mod = obj.modifiers.new("Bool_Cut", "BOOLEAN"); mod.operation = "DIFFERENCE"; mod.solver = "EXACT"; mod.object = cutter` + put cutter in `99_CUTTERS` (`hide_render = True`) |
| **Solidify Shell** | "Add thickness to the case" | `mod = obj.modifiers.new("Solidify", "SOLIDIFY"); mod.thickness = 0.0025; mod.use_even_offset = True` |
| **Mirror Symmetry** | "Mirror across X" | `mod = obj.modifiers.new("Mirror", "MIRROR"); mod.use_axis = (True, False, False); mod.use_bisect_axis = (True, False, False); mod.use_clip = True` |
| **Linear Array (vents/slats/stairs)** | "Duplicate along X with Array" | `mod = obj.modifiers.new("Array", "ARRAY"); mod.count = N; mod.use_relative_offset = False; mod.use_constant_offset = True; mod.constant_offset_displace = (dx, dy, dz)` |
| **Shade Auto Smooth / Harden Normals** | "Right-click Shade Auto Smooth" (broken API in Blender 4.1+) | Set `mesh.polygons.foreach_set("use_smooth", [True]*len(mesh.polygons))` + `WEIGHTED_NORMAL` modifier (`keep_sharp=True`) |
| **Snap to Surface / Floor (`G`, `Z`)** | "Move it down until it touches the floor" | Compute `b = verify_bounds(obj)` and shift `obj.location.z -= b["min"][2]` |
| **Archviz Vertical Camera Fix** | "Make vertical wall lines straight" | Set `cam_obj.rotation_euler.x = math.radians(90.0)` and adjust `cam_data.shift_y` instead of tilting camera pitch |
