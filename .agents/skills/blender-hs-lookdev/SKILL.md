---
name: blender-hs-lookdev
description: >-
  Use this skill after hard-surface geometry passes verification to apply
  physically based (PBR) materials, studio product lighting or architectural
  daylight, and calibrated inspection/hero cameras in Blender via MCP.
---

# Blender Hard-Surface Lookdev & Lighting Skill

Good hard-surface lighting makes bevels, panel seams, and material roughness pop. Bad flat lighting makes even clean geometry look like plastic clay.

## Workflow

1. **UV Projection First:**
   - Before applying brushed/wood/concrete textures, run Smart UV Project or Cube Projection so procedural or image textures do not stretch.
2. **Assign Physically Accurate PBR Materials:**
   - Reference [pbr-presets.md](./references/pbr-presets.md) for verified Principled BSDF values (Blender 4.x / 5.x compatible: `Specular IOR Level`, `Coat Weight`, `Transmission Weight`).
   - Add subtle micro-roughness variation (`Noise Texture` → `ColorRamp` mapped to `±0.05` around base roughness) on large flat product or architectural surfaces so reflections break naturally.
3. **Set Up Scene Lighting & Camera:**
   - Use [studio_presets.py](./scripts/studio_presets.py) inside Blender:
     - **Product Design (`setup_product_studio`):** Seamless curved cyclorama backdrop + 3-point softbox Area lights (Key warm/neutral, Fill cool low-power, Rim edge kicker to highlight bevels) + `85 mm` hero camera (`AgX` color management).
     - **Architecture / Interior (`setup_archviz_daylight`):** Nishita physical Sky Texture (or HDRI) + window Portal Area lights + `28 mm` wide architectural lens with `shift_y` vertical perspective correction (vertical lines must stay vertical!).
4. **Render Engine Settings:**
   - Use `CYCLES` (GPU if available, denoising enabled, `64–128` samples for critique previews, `256–512` for finals) or `BLENDER_EEVEE_NEXT` for rapid viewport checks.
   - Always set View Transform to **`AgX`** (`Medium High Contrast` look for crisp industrial/archviz depth).
