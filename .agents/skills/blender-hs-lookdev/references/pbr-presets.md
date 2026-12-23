# Verified Hard-Surface PBR Material Presets (Blender 4.x / 5.x Principled BSDF)

Use these physically grounded baseline parameters. Never leave roughness at a uniform `0.5` or set pure black `(0,0,0)` / pure white `(1,1,1)` albedo.

| Material | Base Color (Linear sRGB) | Metallic | Roughness | IOR | Coat Weight / Extra |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Anodized Aluminum (Dark)** | `(0.06, 0.065, 0.075)` | `1.0` | `0.26 – 0.34` | `1.5` | Anisotropic `0.35` (for brushed look) |
| **Brushed Stainless Steel** | `(0.62, 0.63, 0.65)` | `1.0` | `0.18 – 0.28` | `1.5` | Anisotropic `0.5` |
| **Matte ABS / Polycarbonate (Black)** | `(0.025, 0.025, 0.028)` | `0.0` | `0.42 – 0.52` | `1.46` | Subtle micro-bump `Noise scale=400`, strength `0.015` |
| **Glossy Acrylic / Piano Black** | `(0.015, 0.015, 0.018)` | `0.0` | `0.06 – 0.10` | `1.49` | Coat Weight `1.0`, Coat Roughness `0.03` |
| **Soft-Touch Rubber / Feet** | `(0.02, 0.02, 0.02)` | `0.0` | `0.68 – 0.78` | `1.52` | Specular IOR Level `0.35` |
| **Clear Product / Archviz Glass** | `(0.95, 0.98, 0.97)` | `0.0` | `0.02 – 0.04` | `1.50` | Transmission Weight `0.95` (use architectural thin glass shader for windows to avoid noisy caustics) |
| **Matte Architectural Plaster / Paint** | `(0.76, 0.74, 0.70)` | `0.0` | `0.65 – 0.78` | `1.45` | Subtle `Noise scale=25` bump `0.02` |
| **Poured Architectural Concrete** | `(0.28, 0.28, 0.27)` | `0.0` | `0.55 – 0.72` | `1.50` | Blend 2 Noise scales (`8` + `80`) into Base Color & Roughness |
| **Satin Oak Wood (Archviz)** | `(0.36, 0.23, 0.13)` | `0.0` | `0.32 – 0.44` | `1.50` | Coat Weight `0.15`, Coat Roughness `0.25` |
| **LED Indicator / Screen Emissive** | Target color | `0.0` | `0.15` | `1.45` | Emission Strength `1.5 – 4.0` (avoid blowing out highlights) |
