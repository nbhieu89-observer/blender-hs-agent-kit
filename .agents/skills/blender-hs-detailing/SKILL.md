---
name: blender-hs-detailing
description: >-
  Use this skill during the final detailing stage of hard-surface product or
  mechanical models in Blender via MCP to add seamless 3D fasteners/bolts onto
  curved shells (Shrinkwrap + Data Transfer), non-destructive parametric panel
  lines (Screw + Bevel + Solidify + Boolean), and catenary cables with braided
  wireframe sleeves.
---

# Blender Hard-Surface Detailing (V1)

> Version: `V1` | Extracted via `blender-video-to-skill` from *"Blender Hard-Surface Modeling Techniques with Bryant Momo Koshu"* ([provenance.json](./provenance.json)). All add-on workflows from the source video (DECALmachine, Cablerator) are translated into **100% native, add-on-free `bpy` / `bmesh` Python**.

## When to Use
- After Tier 1 & Tier 2 primary/secondary massing passes `audit_scene()` (`blender-hs-geometry`), when adding high-detail finishing touches: bolts, recessed vents, panel parting seams, technical hoses, and braided cable sleeves.

## 3 Core Finishing Workflows

All reusable `bpy` implementations live in [hs_detailing.py](./scripts/hs_detailing.py); timestamped video evidence and exact parameter tables live in [techniques.md](./references/techniques.md).

### 1. Seamless 3D Surface Fasteners & Details (Replaces Flat Decals)
Flat decal cards break the 3D illusion in product close-ups. Use true 3D geometry blended seamlessly into curved shells:
1. Place detail origin at bottom face (`min_z = 0`) and apply scale/rotation (`scale == (1,1,1)`).
2. Add a beveled flared skirt ring around the base and assign graduated weights to vertex group `"BlendSkirt"` from outer ring inward: **`1.0 → 0.8 → 0.6 → 0.4 → 0.2`**.
3. Call `apply_seamless_surface_blend(detail_obj, host_obj, vg_name="BlendSkirt")`:
   - Adds `SHRINKWRAP` targeting `host_obj` masked by `"BlendSkirt"`.
   - Adds `DATA_TRANSFER` targeting `host_obj` masked by `"BlendSkirt"` with `CUSTOM_NORMAL` + `POLYINTERP_NEAREST` (*Nearest Face Interpolated*) to erase the shading seam.
   - Parents `detail_obj` to `host_obj` so transforms stay locked.

### 2. Non-Destructive Parametric Panel Lines (Polyline Cutter Stack)
Never permanently slice fragile topology for tech/product parting lines when layout may iterate:
1. Define a 1D polyline of 3D coordinates tracing the desired seam path.
2. Call `create_parametric_panel_cutter(name, points, host_obj, cutters_col, cut_depth=0.02, gap_width=0.0012, corner_bevel=0.004)`:
   - **Mandatory modifier order:** `SCREW` (`angle=0°`, `steps=1`, extrudes polyline into ribbon) → **`BEVEL` ABOVE `SOLIDIFY`** (rounds seam corners cleanly) → `SOLIDIFY` (`thickness=gap_width`, controls exact seam width).
   - Applies `BOOLEAN` (`DIFFERENCE`, `solver='EXACT'`) on `host_obj` and hides the cutter inside `99_CUTTERS` (`hide_render=True`, `hide_viewport=True`).
   - Follow with clamped angle-limited `BEVEL` + `WEIGHTED_NORMAL` on `host_obj` if crisp highlight bevels along the cut are needed.

### 3. Parametric Catenary Cables & 45° Braided Wireframe Sleeves
1. Call `create_catenary_cable(name, p1, p2, droop=0.05, radius=0.008)` to generate a smooth Bezier cable with natural gravity sag (supports per-point radius & tilt variation for collars/grooves).
2. For braided chrome/steel mesh hoses, call `create_braided_wireframe_sleeve(name, cable_obj, radius=0.010, segments=16, wire_thickness=0.0012)`:
   - Builds a 16-segment open-ended cylinder (clean manageable polycount), adds loop rings, runs **Poke Faces → Triangles to Quads** to form a 45° diagonal diamond weave, applies a `WIREFRAME` modifier, and mounts it along the cable via `ARRAY` (`FIT_CURVE`) + `CURVE`.

## Known Anti-Patterns (V1 Extracted From Video)
- **Corner Pinching (`[11:18]`):** Never place `Shrinkwrap + Data Transfer` details directly across sharp 90° edges or tight corners; keep them on planar or gently curved regions.
- **Wrong Panel Cutter Stack Order (`[18:31]`):** Always place `BEVEL` **above** `SOLIDIFY` on the polyline panel cutter; placing `BEVEL` below `SOLIDIFY` rounds the thickness instead of the seam path corners.
- **Floating Cutter Clutter (`[21:40]`):** Always isolate panel cutters in `99_CUTTERS` with `display_type = 'WIRE'` and `hide_render = True` so dozens of cutters never pollute renders or viewports.
- **High-Density Cylinder Overhead (`[26:45]`):** Keep braided sleeve base cylinders at `16` radial segments (not `32`/`64`) before `Poke → Tris-to-Quads → Wireframe` to avoid massive triangle explosions.

## Verification Gate
Run `audit_scene()` (`blender-hs-geometry`) and `render_4views()` (`blender-visual-critic`) to confirm zero shading seams on blended fasteners, clean non-clipping panel grooves, and smooth cable tangency.
