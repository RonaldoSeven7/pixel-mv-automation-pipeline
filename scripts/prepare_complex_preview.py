"""Prepare only the approved S14-S16 complex-preview data and lossless audio.

Run with the existing music-mv Python environment. This does not render video,
change approved text/times, adjust gain, or modify any existing source asset.
Outputs are create-only; an existing version must be inspected rather than replaced.
"""
from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

import numpy as np
import soundfile as sf


ROOT = Path(__file__).resolve().parents[1]
SKILL = Path(r"D:\codex\skills\codex\music-mv")
FFMPEG = Path(r"D:\codex\runtimes\media-tools\gyan-essentials-60f467265b1e\ffmpeg-9.0.2-essentials_build\bin\ffmpeg.exe")
SHOT_IDS = ["S14", "S15", "S16"]
START = Decimal("67.960")
END = Decimal("82.100")
DURATION = END - START
RATE = 44100
EXPECTED_ANALYSIS_KEYS = {
    "file", "duration", "lufs", "true_peak", "bpm", "beat_interval", "beats",
    "downbeats", "sections", "events", "hits", "last_hit",
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def local_time(seconds) -> float:
    return float(Decimal(str(seconds)) - START)


def in_window(seconds) -> bool:
    return START <= Decimal(str(seconds)) < END


def stamp(seconds) -> str:
    value = Decimal(str(seconds)) * 1000
    if value != value.to_integral_value():
        raise ValueError("SRT timestamp would require unapproved rounding")
    ms = int(value)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def parse_srt(path: Path) -> list[dict]:
    def seconds(value):
        hh, mm, ss, ms = map(int, re.split(r"[:,]", value))
        return (hh * 3600000 + mm * 60000 + ss * 1000 + ms) / 1000
    cues = []
    source = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()
    for block in re.split(r"\n\s*\n", source):
        lines = block.splitlines()
        match = re.fullmatch(r"(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})", lines[1])
        if not match:
            raise ValueError("Unexpected approved SRT time format")
        cues.append({"id": int(lines[0]), "start": seconds(match[1]),
                     "end": seconds(match[2]), "text": "\n".join(lines[2:])})
    return cues


def fresh(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as output:
        output.write(data)
    if path.read_bytes() != data:
        raise RuntimeError(f"Written bytes did not round-trip: {path.name}")


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def measure_loudness(ffmpeg: Path, audio: Path) -> dict:
    command = [str(ffmpeg), "-hide_banner", "-nostats", "-i", str(audio),
               "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    tail = result.stderr[result.stderr.rfind("Summary:"):]
    loudness = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", tail)
    peak = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
    if not loudness or not peak:
        raise RuntimeError("FFmpeg loudness summary was not found")
    def value(match):
        return None if match.group(1) == "-inf" else float(match.group(1))
    return {"lufs": value(loudness), "true_peak": value(peak),
            "method": "FFmpeg ebur128=peak=true, same summary precision as upstream _common.lufs",
            "command": command}


def slice_analysis(source: dict) -> dict:
    # Keep exactly the upstream analyze_song schema consumed by video_rhythm.
    # The untouched BPM/interval and section rel_db values remain full-song estimates.
    if set(source) != EXPECTED_ANALYSIS_KEYS:
        raise ValueError("Analysis schema changed; inspect all new temporal fields before slicing")
    result = copy.deepcopy(source)
    result.update(file="cut-source.wav", duration=float(DURATION))
    for key in ("beats", "downbeats"):
        result[key] = [local_time(t) for t in source[key] if in_window(t)]
    result["sections"] = []
    for section in source["sections"]:
        start = max(START, Decimal(str(section["start"])))
        end = min(END, Decimal(str(section["end"])))
        if start < end:
            cropped = copy.deepcopy(section)
            cropped.update(start=float(start - START), end=float(end - START))
            result["sections"].append(cropped)
    for key in ("events", "hits"):
        result[key] = [{**copy.deepcopy(event), "t": local_time(event["t"])}
                       for event in source[key] if in_window(event["t"])]
    last = source["last_hit"]
    result["last_hit"] = local_time(last) if last is not None and in_window(last) else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--ffmpeg", type=Path, default=FFMPEG)
    args = parser.parse_args()
    root = args.root.resolve()
    out = root / "analysis/complex-preview-v1"
    destinations = {
        "data": root / "scenes/preview-v1/data.js",
        "lyrics": out / "lyrics.srt",
        "analysis": out / "song-analysis.json",
        "audio": out / "cut-source.wav",
        "manifest": out / "manifest.json",
    }
    existing = [str(p) for p in destinations.values() if p.exists()]
    if existing:
        raise SystemExit("Refusing to overwrite existing preview output(s): " + ", ".join(existing))
    sources = {
        "approved_lyrics_json": root / "analysis/lyrics-user-approved-v1.json",
        "approved_lyrics_srt": root / "analysis/lyrics-user-approved-v1.srt",
        "full_song_analysis": root / "analysis/song-analysis.json",
        "approved_storyboard": root / "storyboard/shots-approved-v1.json",
        "original_volume_working_wav": root / "ASSETS/audio/song.wav",
        "preparation_script": Path(__file__).resolve(),
        "upstream_video_rhythm": SKILL / "scripts/video_rhythm.py",
        "upstream_finalize_audio": SKILL / "scripts/finalize_audio.py",
        "upstream_common": SKILL / "scripts/_common.py",
    }
    source_evidence = {key: {"path": str(path), "sha256": digest(path), "bytes": path.stat().st_size}
                       for key, path in sources.items()}
    if not args.ffmpeg.is_file():
        raise FileNotFoundError("The configured existing FFmpeg executable is missing")
    lyrics_source = read_json(sources["approved_lyrics_json"])
    if lyrics_source["status"] != "approved_by_explicit_user_chat_reply":
        raise ValueError("Lyrics source has no explicit approval")
    cues = [{key: cue[key] for key in ("id", "start", "end", "text")} for cue in lyrics_source["cues"]]
    if parse_srt(sources["approved_lyrics_srt"]) != cues:
        raise ValueError("Approved SRT and JSON differ; do not choose one silently")
    story = read_json(sources["approved_storyboard"])
    if not story.get("approval") or not story["status"].startswith("approved"):
        raise ValueError("Storyboard does not contain an approval record")
    if story["approved_lyric_manifest"] != cues:
        raise ValueError("Storyboard lyric manifest differs from approved cues")
    for key, reference in (("lyrics_sha256", "approved_lyrics_json"), ("analysis_sha256", "full_song_analysis")):
        if story["sources"][key] != source_evidence[reference]["sha256"]:
            raise ValueError("Approved storyboard source hash mismatch: " + key)
    shots = [copy.deepcopy(shot) for shot in story["shots"] if shot["id"] in SHOT_IDS]
    if [shot["id"] for shot in shots] != SHOT_IDS or Decimal(str(shots[0]["start"])) != START or Decimal(str(shots[-1]["end"])) != END:
        raise ValueError("S14-S16 no longer match the authorized source range")
    for previous, current in zip(shots, shots[1:]):
        if previous["end"] != current["start"]:
            raise ValueError("Approved shots do not form a continuous interval")
    selected = [cue for cue in cues if Decimal(str(cue["start"])) < END and Decimal(str(cue["end"])) > START]
    if any(Decimal(str(cue["start"])) < START or Decimal(str(cue["end"])) > END for cue in selected):
        raise ValueError("A cue crosses the preview boundary; clipping would need a separate policy")
    if [cue["id"] for cue in selected] != [cue_id for shot in shots for cue_id in shot["lyric_ids"]]:
        raise ValueError("Selected lyrics do not match S14-S16")
    lyrics = [{**copy.deepcopy(cue), "start": local_time(cue["start"]), "end": local_time(cue["end"]),
               "sourceStart": cue["start"], "sourceEnd": cue["end"]} for cue in selected]
    srt = "".join(f"{index}\n{stamp(cue['start'])} --> {stamp(cue['end'])}\n{cue['text']}\n\n"
                  for index, cue in enumerate(lyrics, 1))
    song = read_json(sources["full_song_analysis"])
    analysis = slice_analysis(song)
    data = {
        "schemaVersion": 1, "sourceStart": float(START), "sourceEnd": float(END), "duration": float(DURATION),
        "fps": story["format"]["fps"], "width": 1920, "height": 1080, "logicalWidth": 384, "logicalHeight": 216,
        "lyrics": lyrics, "approvedShots": shots,
        "shotWindows": [{"id": s["id"], "start": local_time(s["start"]), "end": local_time(s["end"]),
                         "sourceStart": s["start"], "sourceEnd": s["end"]} for s in shots],
        "beats": analysis["beats"], "downbeats": analysis["downbeats"],
        "beatSourceIndices": [i for i, t in enumerate(song["beats"]) if in_window(t)],
        "subtitlePolicy": copy.deepcopy(story["subtitle_policy"]),
        "audioSrc": "../../analysis/complex-preview-v1/cut-source.wav",
        "timingContract": {
            "renderTime": "local seconds, source time = sourceStart + t",
            "lyricsAndBeats": "local seconds, half-open [start, end)",
            "approvedShots": "unaltered approved source objects; start/end and nested anchors remain absolute source seconds",
            "shotWindows": "local seconds for selecting the active shot",
        },
    }
    start_sample = START * RATE
    end_sample = END * RATE
    if start_sample != start_sample.to_integral_value() or end_sample != end_sample.to_integral_value():
        raise ValueError("Requested boundaries are not exact source samples")
    first, last = int(start_sample), int(end_sample)
    with sf.SoundFile(sources["original_volume_working_wav"]) as original:
        if (original.samplerate, original.channels, original.subtype) != (RATE, 2, "FLOAT"):
            raise ValueError("Source is not the verified 44100 Hz stereo float32 working WAV")
        if original.frames < last:
            raise ValueError("Requested interval exceeds source length")
        full_frames = original.frames
        original.seek(first)
        samples = original.read(last - first, dtype="float32", always_2d=True)
    if samples.shape != (last - first, 2) or not np.isfinite(samples).all():
        raise ValueError("Source sample interval is incomplete or nonfinite")
    out.mkdir(parents=True, exist_ok=True)
    with destinations["audio"].open("xb") as stream:
        sf.write(stream, samples, RATE, format="WAV", subtype="FLOAT")
    reread, reread_rate = sf.read(destinations["audio"], dtype="float32", always_2d=True)
    if reread_rate != RATE or reread.tobytes() != samples.tobytes():
        raise RuntimeError("Crop PCM does not exactly match source interval")
    loudness = measure_loudness(args.ffmpeg, destinations["audio"])
    analysis.update(lufs=loudness["lufs"], true_peak=loudness["true_peak"])
    fresh(destinations["lyrics"], srt.encode("utf-8"))
    fresh(destinations["analysis"], json_bytes(analysis))
    fresh(destinations["data"], b"/* Generated from approved local sources; do not edit cue text or timings. */\nwindow.PREVIEW_DATA = " + json_bytes(data).rstrip() + b";\n")
    # Explicitly check the emitted subtitle mapping without logging protected text.
    expected_srt = [{"id": i, **{k: c[k] for k in ("start", "end", "text")}} for i, c in enumerate(lyrics, 1)]
    if parse_srt(destinations["lyrics"]) != expected_srt:
        raise RuntimeError("Preview SRT did not round-trip")
    for key, path in sources.items():
        if digest(path) != source_evidence[key]["sha256"]:
            raise RuntimeError("A source changed while preparing the preview: " + key)
    fps = data["fps"]
    frame_count = math.ceil(float(DURATION) * fps)
    pcm_digest = hashlib.sha256(samples.astype("<f4", copy=False).tobytes()).hexdigest()
    manifest = {
        "version": "complex-preview-v1", "prepared_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "data_and_audio_prepared_no_video_rendered", "source_interval": {"start": float(START), "end_exclusive": float(END), "duration": float(DURATION)},
        "sources": source_evidence,
        "outputs": {key: {"path": str(path), "sha256": digest(path), "bytes": path.stat().st_size}
                    for key, path in destinations.items() if key != "manifest"},
        "shots": SHOT_IDS, "approved_shot_objects_unchanged": True,
        "lyric_mapping": [{"srt_index": i, "approved_id": c["id"], "source_start": c["sourceStart"],
                           "source_end": c["sourceEnd"], "local_start": c["start"], "local_end": c["end"]}
                          for i, c in enumerate(lyrics, 1)],
        "approved_lyric_text_preserved": True, "approved_source_files_unchanged": True,
        "audio": {"sample_rate": RATE, "channels": 2, "subtype": "FLOAT", "source_total_sample_frames": full_frames,
                  "source_first_sample": first, "source_end_sample_exclusive": last, "sample_frames": last - first,
                  "duration_seconds": (last - first) / RATE, "boundary_rounding_samples": 0,
                  "source_slice_pcm_f32le_sha256": pcm_digest, "cut_pcm_f32le_sha256": pcm_digest,
                  "sample_identical_to_source_slice": True, "gain_db": 0, "resampled": False,
                  "fade_applied": False, "time_stretch_applied": False, "normalization_applied": False,
                  "max_absolute_sample_difference": float(np.max(np.abs(samples - reread))),
                  "measured_loudness": loudness},
        "analysis_transform": {
            "schema_keys_preserved": sorted(analysis) == sorted(song),
            "offset_seconds": float(START), "point_filter": "sourceStart <= time < sourceEnd",
            "shifted_point_fields": ["beats[]", "downbeats[]", "events[].t", "hits[].t", "last_hit"],
            "clipped_interval_fields": ["sections[].start", "sections[].end"],
            "counts": {key: {"full_song": len(song[key]), "preview": len(analysis[key])}
                       for key in ("beats", "downbeats", "sections", "events", "hits")},
            "last_hit_policy": "null when the original last_hit is outside the preview; no new hit inferred",
            "inherited_full_song_fields": ["bpm", "beat_interval", "sections[].rel_db", "sections[].level"],
            "loudness_fields": "remeasured from lossless cut, not inherited from full song",
            "beats_are_algorithmic_candidates_not_human_verified": True,
            "video_rhythm_dependency": "upstream script consumes beats as numeric seconds in video-local time",
        },
        "render_boundary_note": {"fps": fps, "ceil_frame_count": frame_count, "grid_duration_seconds": frame_count / fps,
                                 "grid_excess_ms": (frame_count / fps - float(DURATION)) * 1000,
                                 "policy": "Audio remains exactly 14.14 seconds; renderer must account for fractional final video frame without extending source selection"},
        "finalize_audio_usage": "Use cut-source.wav with --start 0 (default), no --target-lufs or --fade-out; do not apply the 67.960 source offset again.",
        "limitations": ["No video rendered or motion/synchronization acceptance performed", "No new beat analysis or human listening verification"],
    }
    fresh(destinations["manifest"], json_bytes(manifest))
    print(json.dumps({"status": manifest["status"], "duration": float(DURATION), "shots": SHOT_IDS,
                      "cue_ids": [c["id"] for c in lyrics], "beats": len(analysis["beats"]),
                      "sample_frames": last - first, "pcm_identical": True,
                      "lufs": loudness["lufs"], "true_peak": loudness["true_peak"],
                      "manifest": str(destinations["manifest"])}, ensure_ascii=True))


if __name__ == "__main__":
    main()
