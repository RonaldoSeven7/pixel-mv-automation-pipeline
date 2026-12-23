"""Run the frozen production renderer with locally available media tools."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import p4_render as media


def media_path(explicit, packaged_default, command):
    if explicit:
        path = Path(explicit).expanduser().resolve()
    elif packaged_default.is_file():
        path = packaged_default
    else:
        found = shutil.which(command)
        if not found:
            raise SystemExit(f'Provide the local {command} path')
        path = Path(found).resolve()
    if not path.is_file():
        raise SystemExit(f'Media tool not found: {path}')
    return path


def smoke(renderer):
    root = renderer.R
    inputs = root / 'docs/release-inputs'
    expected = json.loads((inputs / 'restore-samples.json').read_text('utf-8'))
    plan = json.loads((inputs / 'approved-subtitle-plan.json').read_text('utf-8'))
    song = root.parent / 'song.mp3'
    if media.sha(song) != expected['song_sha256']:
        raise SystemExit('The adjacent song.mp3 differs from the accepted input')
    verified = []
    for sample in expected['samples']:
        image, metadata = renderer.P.raw_frame(sample['index'])
        image, _ = renderer.P.add_caption(image, metadata, plan)
        digest = hashlib.sha256(image.tobytes()).hexdigest()
        if digest != sample['native_sha256']:
            raise SystemExit(f"Restored frame differs at {sample['index']}")
        verified.append(sample['index'])

    output = root / 'analysis/p6-restore-smoke'
    output.mkdir(parents=True, exist_ok=True)
    preview = output / 'restore-sample.mp4'
    first = 5244
    frames = []
    for index in range(first, first + 60):
        image, metadata = renderer.P.raw_frame(index)
        image, _ = renderer.P.add_caption(image, metadata, plan)
        frames.append(image.tobytes())
    command = [
        str(media.FF), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', '384x216', '-r', '30', '-i', '-', '-i', str(song),
        '-filter_complex',
        f'[0:v]scale=1920:1080:flags=neighbor[v];[1:a]atrim=start={first/30:.8f}:duration=2,asetpts=PTS-STARTPTS,volume=19dB[a]',
        '-map', '[v]', '-map', '[a]', '-frames:v', '60', '-t', '2',
        '-c:v', 'libx264', '-profile:v', 'high', '-crf', '17', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '256k', '-ar', '44100', str(preview),
    ]
    subprocess.run(command, input=b''.join(frames), check=True, capture_output=True)
    streams = media.probe(preview)['streams']
    video = next(s for s in streams if s['codec_type'] == 'video')
    audio = next(s for s in streams if s['codec_type'] == 'audio')
    checks = {
        'all_reference_frames_match': len(verified) == len(expected['samples']) == 84,
        'full_decode': media.decode_ok(preview),
        '60_frames_1080P30': (video['width'], video['height'], video['r_frame_rate'], int(video['nb_frames'])) == (1920, 1080, '30/1', 60),
        'audio_AAC_44100': audio['codec_name'] == 'aac' and audio['sample_rate'] == '44100',
    }
    result = {'all_pass': all(checks.values()), 'checks': checks, 'verified_frames': verified, 'song_sha256': expected['song_sha256'], 'sample': preview.relative_to(root).as_posix(), 'sample_sha256': media.sha(preview)}
    (output / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n', 'utf-8')
    print(json.dumps({'all_pass': result['all_pass'], 'reference_frames': len(verified), 'encoded_sample_frames': 60}))
    if not result['all_pass']:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument('--smoke', action='store_true')
    operation.add_argument('--render', action='store_true')
    parser.add_argument('--ffmpeg')
    parser.add_argument('--ffprobe')
    args = parser.parse_args()
    media.FF = media_path(args.ffmpeg, media.FF, 'ffmpeg')
    media.PROBE = media_path(args.ffprobe, media.FF.with_name(media.PROBE.name), 'ffprobe')

    # Import after configuring the binaries so the frozen renderer receives them.
    import p5_render as renderer

    renderer.guard()
    if args.smoke:
        smoke(renderer)
        return
    if (renderer.R / 'docs/gate3-approval-20261106.json').is_file() and (renderer.OUT / 'current.json').is_file():
        raise SystemExit('For a new render, use a fresh extraction of the source archive')
    renderer.base(renderer.P.SHOTS, workers=1)
    renderer.compose()
    renderer.finalize()


if __name__ == '__main__':
    main()
