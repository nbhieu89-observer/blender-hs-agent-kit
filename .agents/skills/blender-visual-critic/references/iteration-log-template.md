# Skill Iteration & Benchmark Log (V1 → V6)

Track each skill upgrade objectively against a fixed set of 3 benchmark prompts (e.g., 1 Consumer Tech Product, 1 Furniture/Fixture Item, 1 Architectural Interior Corner).

## Benchmark Suite
- **B1 (Product):** `<e.g., Minimalist wireless speaker with recessed control ring & mesh grille>`
- **B2 (Furniture/Fixture):** `<e.g., Cantilever desk lamp with articulated joints & matte aluminum shade>`
- **B3 (Archviz):** `<e.g., Modern kitchen island & recessed window wall with cove lighting>`

## Version History

| Version | Date | Source of Upgrade | Avg Critique Score (/10) | Key Defects Fixed | Anti-Patterns Added to `SKILL.md` |
| :---: | :--- | :--- | :---: | :--- | :--- |
| **V1** | YYYY-MM-DD | Initial video extraction | `5.0` | Flat surfaces, floating feet, unapplied scale | Added metric unit & `apply_transform` gate |
| **V2** | YYYY-MM-DD | B1–B3 test run #1 | `6.5` | Shading artifacts around Boolean holes | Enforced `Bevel (clamped)` + `WeightedNormal` stack |
| **V3** | YYYY-MM-DD | B1–B3 test run #2 | `7.8` | Missing panel seams & razor edges | Added mandatory `0.5–1.2 mm` parting lines & micro-chamfers |
| **V4** | YYYY-MM-DD | Added tutorial #2–#4 | `8.5` | Inconsistent studio lighting | Standardized `setup_product_studio()` scaled to bounds |
| **V5** | YYYY-MM-DD | Multi-view reference test | `9.0` | Shallow recesses from 6-view refs | Added Multi-View Depth Table in `spec-sheet-template.md` |
| **V6** | YYYY-MM-DD | Production hardening | `9.5` | Zero manual cleanup on B1–B3 | Locked `audit_scene()` + 4-view gate before delivery |
