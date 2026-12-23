---
name: blender-hs-geometry
description: >-
  Use this skill when writing Blender Python (bpy/bmesh) code via MCP to build
  hard-surface products, mechanical enclosures, furniture, or architectural
  geometry. Enforces exact metric dimensions, clean Boolean/Bevel/WeightedNormal
  modifier stacks, depth layering, and automated bounds/overlap auditing.
---

# Blender Hard-Surface Geometry Skill

This skill enforces clean, watertight, real-world-scale geometry creation in Blender via MCP. Read [bpy-patterns.md](./references/bpy-patterns.md) for reusable code snippets and [archviz-product-standards.md](./references/archviz-product-standards.md) for standard real-world dimensions.

## Non-Negotiable Geometry Rules

1. **Metric Scene Setup:**
   Always initialize `scene.unit_settings.system = 'METRIC'` and `scale_length = 1.0`.
2. **Use `bmesh` Over UI Operators Whenever Possible:**
   - Avoid mode-switching `bpy.ops.mesh.*` inside loops where selection/context bugs happen.
   - Build exact boxes, extrusions, profiles, beams, and connecting struts using `bmesh` directly, or apply transforms immediately after creating any primitive.
3. **Never Guess Dimensions — Measure From Existing Geometry:**
   - Import and run helpers from [hs_audit.py](./scripts/hs_audit.py) inside Blender to query `verify_bounds(obj)` and derive child object coordinates from parent world bounds (`min_x`, `max_x`, `min_y`, `max_y`, `min_z`, `max_z`).
4. **Apply Scale Before Modifiers:**
   - A non-uniform scale `(2.0, 0.5, 1.0)` ruins `Bevel`, `Solidify`, and `Boolean` calculations. Always apply scale so `obj.scale == (1.0, 1.0, 1.0)`.
5. **Standard Hard-Surface Modifier Stack Order:**
   Apply non-destructive modifiers in this exact order (automated by `apply_hs_stack()` in `hs_audit.py`):
   1. `MIRROR` (if symmetrical, enable `use_clip = True` and `use_bisect_axis`)
   2. `SOLIDIFY` (for thin shells/housings, `use_even_offset = True`)
   3. `BOOLEAN` (solver=`'EXACT'` for coplanar architectural cuts; hide cutter in `CUTTERS` collection with `display_type = 'WIRE'`)
   4. `BEVEL` (`limit_method = 'ANGLE'`, `angle_limit = radians(30)`, `use_clamp_overlap = True`, `harden_normals = False`, `segments = 3`)
   5. `WEIGHTED_NORMAL` (`keep_sharp = True`, `weight = 50`) — eliminates flat-surface shading gradients without dense subdivision!
6. **Always Build True Physical Depth (Solving the "Flat Model" Problem):**
   - Never represent buttons, screens, vents, window frames, or panel seams as flat painted textures alone.
   - **Recesses:** Cut inward with Boolean Difference (`2–10 mm` for products; `60–150 mm` for architectural reveals) and insert a separate bezel/frame mesh inside.
   - **Panel Gaps:** Create explicit `0.6–1.5 mm` separation gaps or inward channels between adjoining enclosure shells so light catches the seam.
   - **No Razor-Sharp 90° Edges:** Real manufactured objects and walls always have at least a `0.3–2.0 mm` highlight-catching bevel.

## Staged Build Workflow

### Stage A: Collection & Blockout (Tier 1)
1. Create clean collections: `00_RIG_CAM`, `01_PRIMARY`, `02_DETAILS`, `03_PROPS`, `99_CUTTERS` (hidden from render).
2. Build Tier 1 massing meshes at exact metric dimensions.
3. Run `audit_scene()` from [hs_audit.py](./scripts/hs_audit.py) and confirm:
   - Overall bounding box matches Spec Sheet within `±1%`.
   - Zero unintended floating parts (`verify_overlap()` passes for all mating pairs).

### Stage B: Cutouts, Recesses & Secondary Forms (Tier 2)
1. Place Boolean cutter objects in `99_CUTTERS` (`hide_render = True`, `hide_viewport = True` after verification).
2. Add recessed housings, frames, feet, handles, knobs, mullions, baseboards, and cornices.
3. Re-run `audit_scene()` to confirm clean normals and zero unapplied scales.

### Stage C: Tertiary Micro-Details & Finalize (Tier 3)
1. Apply `Bevel` + `WeightedNormal` stack to every hero mesh.
2. Add parting seams, chamfers, vents, screw heads, and subtle contact fillets.
3. Run `finalize_uvs()` (Smart UV Project or Cube Projection with consistent texel scale) and final `audit_scene()`.

## Verification Gate
Do not hand off to `blender-hs-lookdev` until `audit_scene()` reports:
- `unapplied_scale_objects == []`
- `non_manifold_critical == []` (for closed solids)
- `floating_pairs == []`
- Every cutter object has `hide_render == True`
