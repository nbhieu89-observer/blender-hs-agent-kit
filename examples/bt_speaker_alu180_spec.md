# Spec Sheet & Case Study: CNC Brushed Aluminum Bluetooth Speaker (`180 × 70 × 75 mm`)

> Verified benchmark executed via Blender MCP (`Blender 5.3`, Cycles OptiX GPU) using `blender-hs-director`, `blender-hs-geometry`, `blender-hs-detailing`, `blender-hs-lookdev`, and visual critique across 4 orthographic/3-4 angles.
> Reproducible script: [bt_speaker_alu180.py](./bt_speaker_alu180.py)

---

## 1. Project Metadata
- **Asset Name:** `BT_Speaker_Alu180`
- **Category:** `Product Design`
- **Target Real-World Bounds (mm):** `180.0 (X) × 70.0 (Y) × 75.0 (Z)`
- **Verified Evaluated Bounds (mm):** `180.0 × 70.08 × 75.0`
- **Origin Convention:** Bottom-center at `(0, 0, 0)` (bottom of rubber base rests cleanly at `Z = 0.000 m`).
- **Build Engine:** 100% native `bpy` / `bmesh` (zero external add-ons).

---

## 2. Component Hierarchy & Contact Rules

| Collection / Object | Dimensions `W × D × H` (mm) | Exact Contact Rule | Tier / Method |
| :--- | :--- | :--- | :--- |
| `01_PRIMARY / 01_Main_Shell` | `180 × 70 × 72` | `Z = 3.0 → 75.0 mm`, corner `R = 11 mm` | Tier 1 `bmesh` + `1.8 mm` front/back rim bevel |
| `02_DETAILS / 02_Rubber_Base` | `156 × 54 × 4` | `Z = 0.0 → 4.0 mm` (`3.0 mm` exposed, `1.0 mm` overlap into shell) | Tier 2 + underside relief Boolean |
| `02_DETAILS / 02_Front_Grille_Bezel` | `163 × 4.4 × 55` | Overlaps front recess walls (`Y = -34.2 → -29.8 mm`) | Tier 2 manifold ring |
| `02_DETAILS / 02_Front_Grille_Plate` | `158 × 1.4 × 50` | Seated behind bezel (`Y = -33.4 → -32.0 mm`), `24 × 7 = 168` holes | Tier 2 pure manifold `bmesh` |
| `02_DETAILS / 02_Front_Acoustic_Baffle` | `158 × 2.0 × 50` | Flush against recess floor (`Y = -30.2 mm`) | Tier 2 |
| `02_DETAILS / 02_Driver_Left & Right` | `Ø43 × 2.4` | Mounted on baffle (`X = ±41 mm`) | Tier 2 revolved profile |
| `02_DETAILS / 02_Rear_Radiator_Surround` | `113 × 3.2 × 37` | Seated in rear radiator recess (`Z = 44.5 mm`) | Tier 2 manifold ring |
| `02_DETAILS / 02_Rear_Radiator_Plate` | `100 × 2.6 × 26` | Overlaps surround inner edge | Tier 2 |
| `02_DETAILS / 02_Rear_IO_Plate` | `47 × 2.4 × 13` | Seated in lower rear I/O bay (`Z = 15.0 mm`) | Tier 2 |
| `02_DETAILS / 02_Port_USBC_Rim & Tongue` | `9.4 × 2.6 × 3.6` | `X = -8.5 mm`, recessed inside I/O bay | Tier 2 |
| `02_DETAILS / 02_Port_AUX_Collar` | `Ø6.2 × 2.8` | `X = +11.0 mm`, recessed inside I/O bay | Tier 2 |
| `02_DETAILS / 02_Top_Control_Bed` | `95 × 19 × 1.0` | Seated in top recess floor (`Z = 73.6 mm`) | Tier 2 |
| `02_DETAILS / 02_Btn_* (5 CNC Buttons)` | `10–13 × 10 × 1.5` | Flush to top plane (`Z = 73.5 → 75.0 mm`) | Tier 2 |
| `02_DETAILS / 02_Status_LED` | `Ø3.6 × 2.2` | `(-62, -14, 73.9 mm)`, top flush at `Z = 75.0 mm` | Tier 2 |
| `02_DETAILS / 02_Fastener_Rear_TL/TR/BL/BR` | `Ø8.8` skirt | Flush on planar rear face (`Y = +35.0 mm`) | Tier 3 `Shrinkwrap + DataTransfer` |

---

## 3. Panel Seams & Modifier Stack (`blender-hs-detailing`)
- **Perimeter 1.0 mm CNC Parting Lines:**
  - `FrontPerimeter_1mm`: 360° continuous groove at `Y = -20.0 mm`, width `1.0 mm`, depth `1.6 mm`.
  - `RearPerimeter_1mm`: 360° continuous groove at `Y = +22.0 mm`, width `1.0 mm`, depth `1.5 mm`.
- **Top Parametric 1.0 mm CNC Seams (`create_parametric_panel_cutter()`):**
  - `TopParam_Left_1mm`, `TopParam_Right_1mm`, `TopParam_ControlAccent_1mm`
  - Mandatory modifier order: `SCREW (0°) → BEVEL (above Solidify) → SOLIDIFY (1.0 mm) → BOOLEAN (EXACT)`.
- **Hero Modifier Stack Order on `01_Main_Shell`:**
  `Bool_FrontRecess` → `Bool_RearRadRecess` → `Bool_RearIORecess` → `Bool_TopCtrlRecess` → `PanelSeam_FrontPerimeter_1mm` → `PanelSeam_RearPerimeter_1mm` → `PanelCut_TopParam_*` → `HS_Bevel (0.32 mm, 3 segs, 30°)` → `HS_WeightedNormal`.

---

## 4. Material & Studio Lighting Summary (`blender-hs-lookdev`)
- `M_Brushed_Aluminum`: Metallic `1.0`, Anisotropic `0.45`, **UV-mapped** noise grain (`Scale = (4, 140, 1)`) for roughness `0.20–0.31` and micro-bump `0.018`.
- `M_Anodized_Alu_Dark`: Metallic `1.0`, Base `(0.055, 0.060, 0.070)`, Roughness `0.26–0.34`.
- `M_Rubber_SoftTouch`: Roughness `0.68–0.78`, micro-grain bump `0.02`.
- `M_Brushed_Steel`, `M_ABS_Black`, `M_Acoustic_Baffle`, `M_Speaker_Driver`, `M_Status_LED` (`Emission Strength 2.8`).
- **Lighting & Camera:** Seamless curved `Studio_Cyclorama` at `Z = 0.000 m`, `setup_product_studio()` 3-point softboxes (`Studio_Key`, `Studio_Fill`, `Studio_Rim`), `85 mm` `Hero_Cam` (`f/8.0`, `fill_ratio = 0.68`), Cycles GPU + `AgX - Medium High Contrast`.

---

## 5. Verification Results (`hs_audit.audit_scene()`)
- `passed`: **`True`**
- `mesh_count`: `25` (24 speaker meshes + `Studio_Cyclorama`)
- `unapplied_scale_objects`: `[]`
- `negative_scale_objects`: `[]`
- `empty_meshes`: `[]`
- `render_visible_cutters`: `[]`
- `non_manifold_closed_solids`: **`{}` (0 non-manifold edges)**
- `verify_overlap()`: All 19 detail objects report `OVERLAPPING` cleanly with `01_Main_Shell` (zero floating parts).

---

## 6. Visual Critique Lessons Learned
1. **Merge doubles after `bmesh.ops.bevel()` on rounded-profile shells:** Pre-chamfering front/back rim edges on `01_Main_Shell` left duplicate verts causing `24` → `40` non-manifold edges after Boolean cuts. Calling `bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)` right after pre-bevel reduced evaluated non-manifold edges to **`0`**.
2. **Use UV coordinates instead of Object coordinates for brushed metal:** Object-space stretched Noise `(12, 260, 260)` produces horizontal hairlines on Front/Back/Top but loses directional streaks on Left/Right side walls. Switching `M_Brushed_Aluminum` to Box UV coordinates with `Mapping Scale (4, 140, 1)` gives consistent horizontal brushed streaks across every side of the enclosure.
3. **Avoid tight zig-zag jogs on narrow `1.0 mm` parametric polyline cutters:** Straight CNC lines and `≥12 mm` segments with generous `corner_bevel` stay crisp under `HS_Bevel` without self-intersection.
