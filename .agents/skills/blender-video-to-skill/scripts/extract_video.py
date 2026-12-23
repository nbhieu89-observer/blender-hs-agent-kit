#!/usr/bin/env python3
"""
Extract structured Blender tutorial evidence from a YouTube URL, local video, or
local subtitle/transcript file (.vtt, .srt, .txt) for the Antigravity
`blender-video-to-skill` workflow.

Outputs inside `--out`:
  - bundle.json          : Metadata, timestamped segments, high-signal moments, keyframe index
  - transcript_clean.md  : Deduplicated, readable timestamped transcript for Agent analysis
  - keyframes/*.jpg      : Extracted frames at high-signal Blender modeling/shader moments (if video + ffmpeg available)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

# High-signal Blender hard-surface & archviz keywords used to pick keyframe timestamps
BLENDER_SIGNAL_KEYWORDS: Dict[str, int] = {
    "bevel": 4,
    "boolean": 4,
    "solidify": 4,
    "weighted normal": 5,
    "subdivision": 3,
    "subsurf": 3,
    "modifier": 3,
    "inset": 3,
    "extrude": 3,
    "chamfer": 4,
    "fillet": 4,
    "panel": 3,
    "seam": 3,
    "recess": 4,
    "array": 3,
    "mirror": 3,
    "apply scale": 5,
    "ctrl a": 4,
    "roughness": 4,
    "metallic": 4,
    "principled": 4,
    "shader": 3,
    "material": 2,
    "lighting": 3,
    "area light": 4,
    "hdri": 3,
    "camera": 3,
    "focal": 4,
    "millimeter": 4,
    "mm": 3,
    "dimension": 4,
    "scale": 2,
    "wall": 2,
    "window": 3,
    "frame": 2,
    "topology": 3,
    "shading": 3,
    "geometry node": 4,
    "agx": 4,
    "cycles": 3,
    "bmesh": 5,
    "bpy": 5,
}


@dataclass
class Segment:
    start_sec: float
    end_sec: float
    text: str
    score: int = 0
    matched_keywords: Tuple[str, ...] = ()


def format_ts(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def parse_timestamp(ts_str: str) -> float:
    """Parse VTT/SRT timestamp like 00:01:23.450 or 01:23,450 into float seconds."""
    cleaned = ts_str.strip().replace(",", ".")
    parts = cleaned.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    raise ValueError(f"Unrecognized timestamp format: {ts_str}")


def _clean_caption_line(line: str) -> str:
    # Strip VTT inline tags like <00:00:01.200><c>word</c> and HTML-like tags
    text = re.sub(r"<[^>]+>", "", line)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_vtt_or_srt(content: str) -> List[Segment]:
    """
    Parse .vtt or .srt subtitle text into deduplicated Segment objects.
    Handles YouTube rolling auto-captions where lines repeat across consecutive cues.
    """
    raw_segments: List[Segment] = []
    time_re = re.compile(
        r"(?P<start>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{1,3})\s*-->\s*(?P<end>(?:\d{1,2}:)?\d{2}:\d{2}[.,]\d{1,3})"
    )

    lines = content.splitlines()
    i = 0
    n = len(lines)
    while i < n:
        match = time_re.search(lines[i])
        if not match:
            i += 1
            continue
        start_s = parse_timestamp(match.group("start"))
        end_s = parse_timestamp(match.group("end"))
        i += 1
        cue_lines: List[str] = []
        while i < n and lines[i].strip() != "":
            cleaned = _clean_caption_line(lines[i])
            if cleaned and not cleaned.isdigit():
                cue_lines.append(cleaned)
            i += 1
        text = " ".join(cue_lines).strip()
        if text:
            raw_segments.append(Segment(start_sec=start_s, end_sec=end_s, text=text))

    # Deduplicate rolling YouTube auto-captions
    deduped: List[Segment] = []
    for seg in raw_segments:
        if deduped:
            prev = deduped[-1]
            if seg.text == prev.text:
                prev.end_sec = max(prev.end_sec, seg.end_sec)
                continue
            if seg.text.startswith(prev.text) and len(seg.text) > len(prev.text):
                prev.text = seg.text
                prev.end_sec = max(prev.end_sec, seg.end_sec)
                continue
            if prev.text.endswith(seg.text):
                prev.end_sec = max(prev.end_sec, seg.end_sec)
                continue
        deduped.append(seg)

    return score_segments(deduped)


def parse_plain_transcript(content: str) -> List[Segment]:
    """Parse plain text transcripts, optionally with [MM:SS] prefixes."""
    segments: List[Segment] = []
    prefix_re = re.compile(r"^\[?(?P<ts>(?:\d{1,2}:)?\d{1,2}:\d{2})\]?\s*(?P<text>.+)$")
    synthetic_t = 0.0
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        m = prefix_re.match(line)
        if m:
            ts = parse_timestamp(m.group("ts") + ".000")
            text = m.group("text").strip()
            segments.append(Segment(start_sec=ts, end_sec=ts + 10.0, text=text))
            synthetic_t = ts + 10.0
        else:
            segments.append(Segment(start_sec=synthetic_t, end_sec=synthetic_t + 10.0, text=line))
            synthetic_t += 10.0
    return score_segments(segments)


def score_segments(segments: List[Segment]) -> List[Segment]:
    """Score each segment by hard-surface / Blender technical density."""
    for seg in segments:
        lower = seg.text.lower()
        score = 0
        hits: List[str] = []
        for kw, weight in BLENDER_SIGNAL_KEYWORDS.items():
            if kw in lower:
                score += weight
                hits.append(kw)
        # Bonus for explicit numeric values (e.g., "0.002", "3 segments", "85mm")
        if re.search(r"\b\d+(?:\.\d+)?\s*(?:mm|cm|m|deg|degrees|segments|%|px)\b", lower):
            score += 3
            hits.append("numeric_param")
        seg.score = score
        seg.matched_keywords = tuple(sorted(set(hits)))
    return segments


def select_keyframe_timestamps(
    segments: Sequence[Segment],
    max_frames: int = 16,
    min_gap_sec: float = 12.0,
    video_duration_sec: Optional[float] = None,
) -> List[Dict[str, object]]:
    """
    Pick up to `max_frames` non-overlapping timestamps prioritizing the highest-signal
    Blender modeling/modifier/shader moments, then sort chronologically.
    """
    if max_frames <= 0:
        return []

    ranked = sorted(
        [s for s in segments if s.score > 0],
        key=lambda s: (-s.score, s.start_sec),
    )

    chosen: List[Dict[str, object]] = []
    for seg in ranked:
        if len(chosen) >= max_frames:
            break
        mid = round((seg.start_sec + seg.end_sec) * 0.5, 2)
        if all(abs(mid - float(c["timestamp_sec"])) >= min_gap_sec for c in chosen):
            chosen.append(
                {
                    "timestamp_sec": mid,
                    "timestamp": format_ts(mid),
                    "score": seg.score,
                    "keywords": list(seg.matched_keywords),
                    "excerpt": seg.text[:160],
                }
            )

    # Fallback uniform sampling if transcript had few/no keyword hits
    if not chosen and video_duration_sec and video_duration_sec > 0:
        step = video_duration_sec / (max_frames + 1)
        for idx in range(1, max_frames + 1):
            t = round(step * idx, 2)
            chosen.append(
                {
                    "timestamp_sec": t,
                    "timestamp": format_ts(t),
                    "score": 0,
                    "keywords": ["uniform_sample"],
                    "excerpt": "",
                }
            )

    chosen.sort(key=lambda item: float(item["timestamp_sec"]))
    return chosen


def _run_cmd(cmd: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def download_from_url(
    url: str,
    work_dir: Path,
    langs: str,
    download_video: bool,
) -> Tuple[Dict[str, object], Optional[Path], Optional[Path]]:
    """Use yt-dlp to fetch metadata, subtitles, and optionally capped 720p video."""
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        raise RuntimeError(
            "yt-dlp is not installed on PATH. Install it with `pip install yt-dlp` or `uv tool install yt-dlp`."
        )

    work_dir.mkdir(parents=True, exist_ok=True)
    # 1. Fetch metadata JSON
    meta_proc = _run_cmd([ytdlp, "--dump-single-json", "--no-warnings", url])
    metadata: Dict[str, object] = {"source_url": url}
    if meta_proc.returncode == 0 and meta_proc.stdout.strip():
        try:
            raw = json.loads(meta_proc.stdout)
            metadata.update(
                {
                    "id": raw.get("id"),
                    "title": raw.get("title"),
                    "uploader": raw.get("uploader"),
                    "duration_sec": raw.get("duration"),
                    "chapters": raw.get("chapters") or [],
                }
            )
        except json.JSONDecodeError:
            pass

    # 2. Fetch subtitles (manual + auto)
    sub_cmd = [
        ytdlp,
        "--skip-download",
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs",
        langs,
        "--sub-format",
        "vtt/srt/best",
        "-o",
        str(work_dir / "source.%(ext)s"),
        url,
    ]
    _run_cmd(sub_cmd)

    sub_path: Optional[Path] = None
    for ext in ("*.vtt", "*.srt"):
        matches = sorted(work_dir.glob(ext))
        if matches:
            sub_path = matches[0]
            break

    video_path: Optional[Path] = None
    if download_video:
        vid_cmd = [
            ytdlp,
            "-f",
            "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]",
            "--merge-output-format",
            "mp4",
            "-o",
            str(work_dir / "source_video.%(ext)s"),
            url,
        ]
        vid_proc = _run_cmd(vid_cmd)
        if vid_proc.returncode == 0:
            vids = sorted(work_dir.glob("source_video.*"))
            if vids:
                video_path = vids[0]

    return metadata, sub_path, video_path


def extract_keyframes(video_path: Path, keyframe_plan: List[Dict[str, object]], out_dir: Path) -> List[Dict[str, object]]:
    """Extract JPEG keyframes at planned timestamps using ffmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return keyframe_plan

    frames_dir = out_dir / "keyframes"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for idx, item in enumerate(keyframe_plan, start=1):
        ts = float(item["timestamp_sec"])
        frame_file = frames_dir / f"frame_{idx:02d}_{item['timestamp'].replace(':', '-')}.jpg"
        cmd = [
            ffmpeg,
            "-y",
            "-ss",
            str(ts),
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "3",
            str(frame_file),
        ]
        proc = _run_cmd(cmd)
        if proc.returncode == 0 and frame_file.exists():
            item["image_path"] = str(frame_file)
    return keyframe_plan


def write_outputs(
    out_dir: Path,
    metadata: Dict[str, object],
    segments: Sequence[Segment],
    keyframe_plan: Sequence[Dict[str, object]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    bundle = {
        "metadata": metadata,
        "segment_count": len(segments),
        "high_signal_moments": list(keyframe_plan),
        "segments": [asdict(s) for s in segments],
    }
    (out_dir / "bundle.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")

    md_lines = [
        f"# Extracted Tutorial Evidence: {metadata.get('title') or metadata.get('source_url') or 'Local Source'}",
        "",
        f"- **Source:** `{metadata.get('source_url', 'local')}`",
        f"- **Segments parsed:** {len(segments)}",
        f"- **High-signal moments selected:** {len(keyframe_plan)}",
        "",
        "## High-Signal Modeling / Shader Moments",
        "",
    ]
    for item in keyframe_plan:
        kws = ", ".join(item.get("keywords", []))
        img = item.get("image_path")
        img_note = f" → `{img}`" if img else ""
        md_lines.append(f"- **[{item['timestamp']}]** (score={item['score']}, tags: `{kws}`){img_note}: {item.get('excerpt', '')}")

    md_lines.extend(["", "## Clean Timestamped Transcript", ""])
    for seg in segments:
        prefix = f"[{format_ts(seg.start_sec)}]"
        tag = f" *(tags: {', '.join(seg.matched_keywords)})*" if seg.matched_keywords else ""
        md_lines.append(f"- **{prefix}** {seg.text}{tag}")

    (out_dir / "transcript_clean.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Extract Blender tutorial transcript & keyframes for video-to-skill.")
    parser.add_argument("source", help="YouTube/video URL, local video file, or local .vtt/.srt/.txt transcript")
    parser.add_argument("--out", required=True, help="Output directory for bundle.json, transcript_clean.md, keyframes/")
    parser.add_argument("--langs", default="en,vi", help="Comma-separated subtitle languages (default: en,vi)")
    parser.add_argument("--max-frames", type=int, default=16, help="Maximum keyframes to extract (default: 16)")
    parser.add_argument("--min-gap", type=float, default=12.0, help="Minimum seconds between keyframes (default: 12.0)")
    parser.add_argument("--no-video", action="store_true", help="Skip video download; extract transcript & metadata only")
    args = parser.parse_args(argv)

    out_dir = Path(args.out).resolve()
    raw_dir = out_dir / "_raw"
    source = args.source

    metadata: Dict[str, object] = {"source_url": source}
    sub_path: Optional[Path] = None
    video_path: Optional[Path] = None

    if source.startswith(("http://", "https://")):
        metadata, sub_path, video_path = download_from_url(
            url=source,
            work_dir=raw_dir,
            langs=args.langs,
            download_video=not args.no_video,
        )
    else:
        local_path = Path(source).expanduser().resolve()
        if not local_path.exists():
            print(f"Error: source file does not exist: {local_path}", file=sys.stderr)
            return 2
        metadata["title"] = local_path.stem
        metadata["source_url"] = str(local_path)
        ext = local_path.suffix.lower()
        if ext in {".vtt", ".srt", ".txt"}:
            sub_path = local_path
        else:
            video_path = local_path
            # Auto-detect sibling subtitle file if present
            for cand_ext in (".vtt", ".srt", ".txt"):
                cand = local_path.with_suffix(cand_ext)
                if cand.exists():
                    sub_path = cand
                    break

    segments: List[Segment] = []
    if sub_path and sub_path.exists():
        raw_text = sub_path.read_text(encoding="utf-8", errors="replace")
        if sub_path.suffix.lower() in {".vtt", ".srt"}:
            segments = parse_vtt_or_srt(raw_text)
        else:
            segments = parse_plain_transcript(raw_text)

    duration_sec = metadata.get("duration_sec")
    keyframe_plan = select_keyframe_timestamps(
        segments=segments,
        max_frames=args.max_frames,
        min_gap_sec=args.min_gap,
        video_duration_sec=float(duration_sec) if isinstance(duration_sec, (int, float)) else None,
    )

    if video_path and video_path.exists() and keyframe_plan:
        keyframe_plan = extract_keyframes(video_path, keyframe_plan, out_dir)

    write_outputs(out_dir, metadata, segments, keyframe_plan)
    print(f"Extraction complete: {out_dir / 'bundle.json'} ({len(segments)} segments, {len(keyframe_plan)} moments)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
