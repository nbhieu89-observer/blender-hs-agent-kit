# Hard-Surface Dimensional Spec Sheet Template

Fill this blueprint before writing any Blender `bpy` script. All coordinates use Blender right-handed Z-up metric space (`X` = Width/Left-Right, `Y` = Depth/Front-Back where `-Y` faces the front camera, `Z` = Height/Up).

## 1. Project Metadata
- **Asset Name:** `<e.g., Espresso_Machine_Pro or Minimalist_Living_Room>`
- **Category:** `Product Design` | `Architectural Exterior` | `Interior Archviz`
- **Real-World Overall Bounds (m):** `W (X) = ... m`, `D (Y) = ... m`, `H (Z) = ... m`
- **Origin Convention:** Bottom-center at `(0, 0, 0)` for products; floor-level corner or room center at `Z = 0` for architecture.

## 2. Multi-View Depth Analysis (For 1–6 Reference Images)
List every recessed or protruding feature visible across angles so depth is never flattened:
| Feature | View(s) Visible | Direction (`±X / ±Y / ±Z`) | Depth / Offset (mm) | Modeling Method |
| :--- | :--- | :--- | :--- | :--- |
| e.g., Front display bezel | Front, Side | `-Y` (recessed inward) | `4.0 mm` | Boolean Difference + Bevel |
| e.g., Top/bottom housing seam | All 4 sides | Radial inward groove | `1.2 mm` | Inset + Extrude Along Normals |
| e.g., Window frame reveal | Front, Perspective | `+Y` inward from wall face | `80.0 mm` | Wall Boolean + Separate Frame Mesh |

## 3. Component Hierarchy & Contact Table
| Collection / Object | Parent / Anchor | Dimensions `W × D × H` (m) | Exact Contact Rule | Build Engine |
| :--- | :--- | :--- | :--- | :--- |
| `01_MainBody` | World `(0,0,0)` | `... × ... × ...` | `min_z = foot_height` | Blender `bmesh` |
| `02_ControlPanel` | `01_MainBody` | `... × ... × ...` | Flush with `01_MainBody.min_y - 0.002` | Blender `bpy` |
| `99_DecorPlant` | Floor `Z = 0` | `0.40 × 0.40 × 0.90` | `min_z = 0.0` | Meshy / Tripo GLB |

## 4. Hard-Surface Detail Specifications
- **Primary Edge Fillet Radius:** `<e.g., 6 mm, 4 segments>`
- **Secondary Chamfer / Micro-Bevel:** `<e.g., 0.8 mm, 2 segments>`
- **Panel Gap / Seam Width:** `<e.g., 1.0 mm>`
- **Wall / Shell Thickness:** `<e.g., 2.5 mm for injection-molded plastic; 150 mm interior wall / 220 mm exterior wall>`

## 5. Material Assignments
| Material Name | Target Objects | PBR Type | Roughness / Metallic |
| :--- | :--- | :--- | :--- |
| `M_Anodized_Alu_Dark` | `01_MainBody` | Brushed Metal | Metallic `1.0`, Roughness `0.28` |
| `M_ABS_Matte_Black` | `02_Trim`, `03_Feet` | Matte Plastic | Metallic `0.0`, Roughness `0.48` |
| `M_Glass_Clear` | `04_Lens` | Architectural/Product Glass | Transmission `0.95`, IOR `1.50` |
