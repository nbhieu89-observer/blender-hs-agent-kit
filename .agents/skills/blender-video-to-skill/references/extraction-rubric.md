# 4-Layer Hard-Surface Video Extraction Rubric

When converting a Blender tutorial into a `SKILL.md`, reject generic summaries ("first block out, then add details"). Extract concrete, measurable data across all 4 layers below.

## Layer 1: Proportion & Depth Hierarchy
- Overall aspect ratio (`W : D : H`) or real-world metric dimensions.
- Explicit breakdown of **Tier 1 (Primary Massing)** → **Tier 2 (Recesses / Cutouts / Structural Reveals)** → **Tier 3 (Panel Gaps / Chamfers / Fasteners)**.
- Note exact depth offsets (e.g., "window glass sits 60mm behind exterior wall face", "USB-C bezel recessed 2mm").

## Layer 2: Exact Numeric Parameters (OCR / Keyframe Verified)
Capture real numbers from the instructor's Blender panels whenever visible:
- Modifier stack order and parameter values (`Bevel width`, `segments`, `miter_outer`, `Solidify thickness`, `Array count/offset`).
- Shader values (`Base Color`, `Metallic`, `Roughness`, `IOR`, `Noise scale`, `Bump strength`).
- Lighting & Camera (`focal length`, `f-stop`, `area light size/power`, `AgX look`).

## Layer 3: Executable `bpy` / `bmesh` Recipes
- Every recurring modeling maneuver in the video must be translated into a clean Python snippet in `references/techniques.md` (zero reliance on viewport mouse position or active selection luck).
- Record timestamp citations (`[MM:SS]`) so the user can audit where each technique came from.

## Layer 4: Failure Modes & Anti-Patterns (Fuel for V2 → V6)
- Capture every warning the instructor gives ("if you forget to apply scale, bevels stretch", "don't let boolean cutters sit coplanar with the wall").
- Format each warning as a strict rule: **Symptom → Root Cause → Mandatory Code Fix**.
