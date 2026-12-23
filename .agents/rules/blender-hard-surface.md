---
trigger: model_decision
description: >-
  Apply when building, modifying, or auditing hard-surface 3D product models or
  architectural / interior scenes in Blender via MCP.
---

# Hard-Surface 3D Modeling Rules (Product & Architecture)

1. **Units First (Metric Real-World Scale):** Always configure Blender scene units to metric (`1 Blender Unit = 1 meter`) and derive all part dimensions in millimeters/meters before creating any mesh.
2. **Spec Before Code:** Never jump straight into `bpy.ops.mesh.primitive_*`. Produce a structured dimensional Spec Sheet (bounding box, part hierarchy, joints, panel gaps, bevel radii) first.
3. **Zero Unapplied Scale:** Always apply scale (`bpy.ops.object.transform_apply(scale=True)`) before adding `Bevel`, `Solidify`, or `Boolean` modifiers.
4. **No Floating or Exploding Parts:** Verify world-space bounding boxes and contact overlaps programmatically after blockout and before shading.
5. **Depth Comes From Secondary & Tertiary Details:** Flat primitives always look fake. Every hero product or architectural element must include chamfers/bevels, panel seams (0.5mm–2mm), recessed screens/ports/frames, and material transitions.
6. **Visual Critique Gate:** Render or capture at least 4 orthographic/3-4 viewport angles (`Front`, `Right`, `Back`, `Hero 3/4`) before claiming completion.
