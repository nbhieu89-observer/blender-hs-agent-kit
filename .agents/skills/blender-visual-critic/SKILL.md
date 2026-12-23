---
name: blender-visual-critic
description: >-
  Use this skill to visually inspect Blender MCP renders across 4 views
  (Front, Right, Back, Hero 3/4), diagnose flatness or geometric defects against
  reference photos, patch the model iteratively, and promote lessons learned
  into Skill versions (V1 -> V6).
---

# Blender Visual Critic & Skill Evolution Loop (V1 → V6)

This skill closes the blind spot of text-only code generation by enforcing a structured visual inspection and self-improvement loop.

## Inspection Protocol (Per Stage)

1. **Capture 4 Views:**
   - Call `render_4views()` from `../blender-hs-lookdev/scripts/studio_presets.py` (or Blender MCP's viewport screenshot tool across Front `-Y`, Right `+X`, Back `+Y`, and Hero 3/4).
2. **Score Across 5 Hard-Surface Criteria (0–2 pts each, Pass >= 8/10):**
   - **Silhouette & Proportions (0–2):** Does the outer profile match the Spec Sheet and reference views?
   - **Depth & Layering (0–2):** Are recesses, bezels, window reveals, panel seams, and overhangs physically deep — not flat?
   - **Joints & Grounding (0–2):** Zero floating gaps, clean contact shadows, aligned fasteners/feet?
   - **Edge Quality & Shading (0–2):** Clean highlight-catching bevels, zero stretched smoothing gradients or Boolean tear artifacts?
   - **Materials & Framing (0–2):** Plausible PBR roughness contrast (matte vs. metal vs. glass) and straight architectural verticals?
3. **Targeted Patch Only:**
   - Never wipe and rebuild the whole scene on a minor flaw. Patch only the failing object(s), re-run `audit_scene()`, and re-capture the affected view(s).
   - Cap at **3 critique cycles** per stage to control token and render cost.

## Upgrading Skills From V1 to V6 (Eval-Driven Iteration)

Whenever a defect repeats across 2+ test assets (for example: Boolean wall cutters causing shading stripes, or product buttons sitting flush without bezel depth):
1. Record the failure and verified fix using [iteration-log-template.md](./references/iteration-log-template.md).
2. Add a concrete **Anti-Pattern → Mandatory Fix** rule directly into the target skill's `SKILL.md` or `references/bpy-patterns.md`.
3. Bump the skill version using `scaffold_skill.py bump` (from `blender-video-to-skill`) so progress from `V1` → `V2` → ... → `V6` is tracked against the same benchmark objects.
