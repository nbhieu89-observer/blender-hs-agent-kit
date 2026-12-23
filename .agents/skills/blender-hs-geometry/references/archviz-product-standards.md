# Real-World Hard-Surface & Architectural Standards

Use these reference ranges when the user does not specify exact measurements. Realistic proportions and edge radii are the fastest way to make a 3D model read as authentic rather than "CG toy-like".

## 1. Product Design Standards (Industrial / Consumer Tech / Appliances)
| Detail Element | Typical Range | Why It Matters |
| :--- | :--- | :--- |
| **Micro-bevel (machined metal / glass edge)** | `0.3 – 0.8 mm` | Catches specular highlights; eliminates CG razor edges |
| **Standard plastic housing fillet** | `1.5 – 6.0 mm` | Matches injection-molded consumer hardware |
| **Parting line / Panel gap** | `0.5 – 1.2 mm` wide, `0.8 – 1.5 mm` deep | Creates realistic shadow lines between upper/lower shells |
| **Button travel protrusion** | `0.8 – 2.5 mm` | Prevents buttons looking glued flat onto surfaces |
| **Button clearance gap around hole** | `0.3 – 0.6 mm` | Realistic physical tolerance around tactile controls |
| **Recessed screen / glass bezel depth** | `0.5 – 3.0 mm` | Gives depth reflection around display edges |
| **Rubber foot height** | `1.5 – 4.0 mm` | Creates subtle contact shadow separating product from floor |
| **Shell wall thickness** | `1.8 – 3.5 mm` | Realistic thickness visible inside vents and ports |

## 2. Architectural & Interior Standards (Metric)
| Element | Standard Dimension | Notes |
| :--- | :--- | :--- |
| **Ceiling height (residential)** | `2.70 – 3.20 m` | Modern loft: `3.40 – 4.20 m` |
| **Interior partition wall thickness** | `0.10 – 0.15 m` | Exterior structural wall: `0.20 – 0.30 m` |
| **Standard door opening** | `0.90 m × 2.10 m` (or `2.20 m`) | Frame width `40–60 mm`, leaf thickness `40–45 mm`, undercut gap `5–10 mm` |
| **Window sill height** | `0.80 – 0.90 m` | Floor-to-ceiling glazing: sill `0.05 – 0.15 m` |
| **Window frame & mullion depth** | `60 – 120 mm` | Always recess glazing `30–60 mm` behind exterior/interior wall plane |
| **Baseboard / Skirting board** | Height `70 – 120 mm`, thickness `12 – 18 mm` | Crucial for grounding walls onto floors |
| **Wall corner bevel** | `2 – 5 mm` (1–2 segments) | Real plaster/concrete corners are never mathematically sharp |
| **Dining / Office desk height** | `0.73 – 0.76 m` | Tabletop thickness `25 – 40 mm` |
| **Kitchen countertop** | Height `0.85 – 0.90 m`, depth `0.60 m` | Toe-kick recess: height `100 mm`, recessed `60 – 80 mm` |
| **Chair seat height** | `0.45 m` | Sofa seat height: `0.40 – 0.44 m`, depth `0.85 – 1.00 m` |
| **Stair riser / tread** | Riser `165 – 180 mm`, tread `270 – 300 mm` | Include `20 – 30 mm` nosing overhang |

## 3. Polycount & Modifier Hygiene
- **Bevel segments:** `2` segments for micro-chamfers (`<1 mm`), `3–4` segments for visible hero curves, `6–8` for close-up macro product hero shots.
- **Cylinders / Knobs / Pipes:** `32` segments minimum for small buttons/ports; `48–64` segments for hero curved product drums or bottles.
- **Shadow Gap (Archviz):** A `10–15 mm` shadow-line reveal between ceiling and wall or floor and wall instantly elevates modern minimalist interiors.
