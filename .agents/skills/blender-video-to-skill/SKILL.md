---
name: blender-video-to-skill
description: >-
  Use this skill when the user shares a YouTube tutorial URL, playlist, local
  Blender video, or transcript and wants to turn it into a reusable Antigravity
  Blender MCP skill (SKILL.md + bpy patterns + provenance) or upgrade an
  existing Blender skill from V1 toward V6.
---

# Blender Video-to-Skill Pipeline

Convert Blender hard-surface / product / archviz tutorial videos into **executable, `bpy`-grounded Antigravity skills** — never vague UI summaries.

## Prerequisites (Local Machine)
- `python3` (3.10+)
- `yt-dlp` (for YouTube/online video download & subtitles): `pip install yt-dlp` or `uv tool install yt-dlp`
- `ffmpeg` (for extracting high-signal Blender keyframes): `sudo apt-get install ffmpeg` / `brew install ffmpeg` / `winget install Gyan.FFmpeg`
*(If working from an already-exported `.vtt`, `.srt`, or `.txt` transcript, `yt-dlp` and `ffmpeg` are not required.)*

## 5-Stage Execution Workflow

### Stage 1: Extract Video Evidence
Run [extract_video.py](./scripts/extract_video.py) to pull metadata, deduplicated timestamped transcript, high-signal technical moments, and Blender UI keyframes:

```bash
python3 .agents/skills/blender-video-to-skill/scripts/extract_video.py \
  "<YOUTUBE_URL_OR_LOCAL_VIDEO_OR_SUBTITLE>" \
  --out ./scratch/video_extract \
  --langs en,vi \
  --max-frames 16
```

### Stage 2: Multimodal Analysis (Transcript + Keyframes)
1. Read `./scratch/video_extract/transcript_clean.md` and `./scratch/video_extract/bundle.json`.
2. Inspect the extracted `keyframes/*.jpg` images using your native vision capability to capture exact numeric parameters shown on screen (Modifier stack order, Bevel width/segments, Solidify thickness, Principled BSDF Roughness/IOR, Camera focal length, Light wattage).
3. Follow the 4-layer checklist in [extraction-rubric.md](./references/extraction-rubric.md).

### Stage 3: Translate UI Hotkeys → `bpy` / `bmesh` (Critical Step)
**Never output raw UI instructions like "press Ctrl+B and drag mouse" in the final skill.**
Use [ui-to-bpy-mapping.md](./references/ui-to-bpy-mapping.md) to convert every modeling step from the video into deterministic `bpy` / `bmesh` patterns and explicit metric dimensions.

### Stage 4: Scaffold & Author the Antigravity Skill
Generate the standardized skill directory with [scaffold_skill.py](./scripts/scaffold_skill.py):

```bash
python3 .agents/skills/blender-video-to-skill/scripts/scaffold_skill.py init \
  --name "<kebab-case-skill-name>" \
  --description "<Third-person trigger description>" \
  --source "<YOUTUBE_URL_OR_FILE>" \
  --skills-dir ./.agents/skills
```

Then populate:
- `SKILL.md`: Concise workflow (<250 lines), proportional rules, modifier stack order, and verification gate (`audit_scene()` + 4-view check).
- `references/techniques.md`: Extracted parameters, timestamp citations, and translated `bpy`/`bmesh` recipes.
- `provenance.json`: Auto-tracked source URLs and version history.

### Stage 5: Validate & Evolve (V1 → V6)
1. Run structural validation:
   ```bash
   python3 .agents/skills/blender-video-to-skill/scripts/scaffold_skill.py validate --skills-dir ./.agents/skills
   ```
2. Test the newly authored `V1` skill in Blender MCP against a benchmark asset and run `blender-visual-critic`.
3. After fixing recurring defects and updating `SKILL.md` with new Anti-Patterns, bump the skill version:
   ```bash
   python3 .agents/skills/blender-video-to-skill/scripts/scaffold_skill.py bump \
     --name "<kebab-case-skill-name>" \
     --note "Fixed Boolean bevel clamping and added 1mm panel seam rule (B1 score 8.5/10)" \
     --skills-dir ./.agents/skills
   ```
