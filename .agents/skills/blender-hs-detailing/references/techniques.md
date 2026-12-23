# Extracted Techniques & `bpy` Recipes — Blender Hard-Surface Detailing (V1)

- **Source Video:** [Blender Hard-Surface Modeling Techniques with Bryant Momo Koshu](https://www.youtube.com/watch?v=xS2Bv7-cDe8)
- **Extraction Date:** `2026-12-23`
- **Core Goal:** Capture pro-level Tier-3 detailing (nuts/bolts, panel seams, cables/braided sleeves) and translate paid add-on UI workflows (`DECALmachine`, `Cablerator`) into **native, add-on-free `bpy` / `bmesh`**.

---

## Layer 1: Detail Hierarchy & Depth Rules Extracted
1. **Why 3D Geometry Beats Decal Cards (`[04:37 – 04:50]`):** Flat decal cards break 3D parallax in close-up product shots. Use physical 3D fasteners with a blended skirt (`Shrinkwrap` + `Data Transfer`) whenever camera distance is close.
2. **Parametric Seam Width & Depth (`[16:15 – 20:20]`):** Control groove width via `Solidify.thickness` (`0.6–2.0 mm` for consumer tech/mecha panels) and groove depth via `Screw.screw_offset` (`10–30 mm` ribbon extending cleanly past target surface).
3. **Cable Secondary Layering (`[26:10 – 28:50]`):** Plain smooth tubes look simplistic. Layer a slightly larger braided wireframe sleeve (`radius = cable_radius * 1.2–1.35`) or collar segments sliding along the same curve.

---

## Layer 2: Exact Parameters Verified From Transcript

| Technique | Parameter | Verified Value / Setting | Timestamp |
| :--- | :--- | :--- | :---: |
| **Seamless 3D Detail** | Origin placement | Bottom center of detail mesh (`min_z = 0`) | `[05:38]` |
| **Seamless 3D Detail** | Rotation/Scale hygiene | `Apply Rotation & Scale` before snapping/wrapping | `[05:15]` |
| **Seamless 3D Detail** | Vertex Group falloff | 5 concentric rings: `1.0`, `0.8`, `0.6`, `0.4`, `0.2` | `[06:35 – 07:08]` |
| **Seamless 3D Detail** | Data Transfer mode | `Face Corner Data` → `Custom Normals` → `Nearest Face Interpolated` (`POLYINTERP_NEAREST`) | `[08:32 – 08:45]` |
| **Parametric Panel Line** | Screw modifier | `angle = 0°`, `steps = 1`, `render_steps = 1`, `screw_offset = cut_depth` | `[16:18 – 16:36]` |
| **Parametric Panel Line** | Modifier stack order | `Screw` → `Bevel` (**above Solidify!**) → `Solidify` → Host `Boolean (Difference)` | `[18:28 – 18:49]` |
| **Braided Cable Sleeve** | Base cylinder segments | `16` vertices (downgraded from `32` for clean density) | `[26:45 – 26:50]` |
| **Braided Cable Sleeve** | Diagonal weave trick | Delete top/bottom caps → Loop cuts → `Poke Faces` → `Triangles to Quads` → `Wireframe` modifier | `[27:14 – 27:48]` |

---

## Layer 3: Timestamped Workflow → Native `bpy` / `bmesh` Translation

| Timestamp | Instructor Action (UI / Add-on) | Native `bpy` / `bmesh` Equivalent (Zero Add-ons) |
| :--- | :--- | :--- |
| `[05:40 – 07:08]` | Set origin to bottom, extrude flared skirt, bevel inner loop, assign `1.0..0.2` weights | `bmesh` flared base + `obj.vertex_groups.new(name="BlendSkirt")` + ring weight assignment in `create_blended_bolt_detail()` |
| `[07:16 – 08:50]` | Add `Shrinkwrap` + `Data Transfer` (`Custom Normals`, `Nearest Face Interpolated`) | `apply_seamless_surface_blend()` in [hs_detailing.py](../scripts/hs_detailing.py) |
| `[15:46 – 19:25]` | Collapse plane to edge line → `Screw(0°)` → `Bevel` → `Solidify` → `Ctrl+Numpad-` Boolean | `create_parametric_panel_cutter()` in [hs_detailing.py](../scripts/hs_detailing.py) |
| `[22:40 – 26:00]` | Cablerator create cable between 2 points, adjust droop/tension, scale radius (`S`/`T`), twist (`Ctrl+T`) | `create_catenary_cable()` using Bezier curve handles + `spline.bezier_points[i].radius` & `.tilt` |
| `[26:10 – 28:50]` | 16-vert cylinder → delete caps → loop cuts → `Poke` → `Tris to Quads` → `Wireframe` → Cablerator `Add/Edit Segment` | `create_braided_wireframe_sleeve()` using `bmesh.ops.poke` + `bmesh.ops.join_triangles` + `WIREFRAME` + `ARRAY(FIT_CURVE)` + `CURVE` |

---

## Layer 4: Failure Modes & Anti-Patterns Captured
1. **Sharp Corner Shading Break (`[11:18 – 11:47]`):**
   - *Symptom:* Blended 3D detail pinches or shows broken normals near tight corners.
   - *Fix:* Validate surface curvature / keep blended fasteners away from sharp edges (`margin >= 2 * skirt_radius`).
2. **Boolean Instability on Complex Meshes (`[19:46 – 20:03]`):**
   - *Symptom:* Panel cutter creates missing faces or jagged cuts on dense/curved hosts.
   - *Fix:* Use `solver = 'EXACT'`, keep `Screw` ribbon depth oversized past the shell surface, and never leave cutter edges coplanar with host faces.
3. **Unbeveled Boolean Panel Cuts (`[21:14 – 21:27]`):**
   - *Note:* The tutorial notes difficulty beveling after Boolean panel cuts in UI.
   - *Fix:* Append an angle-limited clamped `BEVEL` (`30°`, `0.3–0.6 mm`, `use_clamp_overlap=True`) + `WEIGHTED_NORMAL` on the host mesh after the panel `BOOLEAN`.
