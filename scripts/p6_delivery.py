"""Package and verify the accepted final release. Run from the original project."""
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image

from p4_render import FF, PROBE, decode_ok, probe, sha

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / 'final'
EVIDENCE = ROOT / 'analysis/p6-delivery'
STEM = '泪桥_深情版_原创像素动画MV_1080P'
ARCHIVE = FINAL / '泪桥_可恢复制作工程.zip'
ROOT_DOCS = ['README.md', 'PROJECT_STATUS.md', 'HANDOFF.md', 'CHANGELOG.md', 'ART_DIRECTION.md', 'QUALITY_REPORT.md']


def read(relative):
    return json.loads((ROOT / relative).read_text('utf-8'))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', 'utf-8')


def bundle_paths():
    paths = {ROOT / name for name in ROOT_DOCS + ['requirements-render.txt']}
    for directory in ['scripts', 'story', 'assets/fonts', 'assets/palettes', 'assets/titles', 'assets/characters', 'assets/props', 'assets/scenes/p5-r1', 'assets/animation/p4-r2', 'docs/release-inputs']:
        paths.update(p for p in (ROOT / directory).rglob('*') if p.is_file() and p.suffix.lower() in {'.py', '.mjs', '.md', '.json', '.txt', '.png', '.ttf', '.mp4'})
    paths.update(p for p in (ROOT / 'docs').iterdir() if p.is_file() and p.suffix in {'.md', '.json'})
    paths.update(ROOT / 'assets' / name for name in ['LICENSES.md', 'p3-source-manifest.json', 'p4-source-manifest.json', 'p5-source-manifest.json'])
    paths.update(ROOT / 'analysis' / name for name in ['song.md', 'song-analysis.json', 'lyrics.txt', 'lyrics.srt', 'word-timing.json', 'lyrics-review.md', 'reference-analysis.md', 'reference-style-guide.md', 'reference-overview.jpg', 'p2-music/music-profile.png', 'p2-music/music-verification.json', 'p2-music/media-metering.json', 'p5-review/r2/media-qa.json', 'p5-review/motion.json', 'p5-review/validation.json', 'p5-review/visual-review.md', 'p5-review/metrics-plot.png'])
    p3 = read('art/p3-r1/manifest.json')
    paths.add(ROOT / 'art/p3-r1/manifest.json')
    paths.update(ROOT / item['path'] for item in p3['assets'])
    p4 = read('art/p4-r1/storyboard-current.json')
    paths.update(ROOT / name for name in ['art/p4-r1/storyboard-current.json', p4['contact_sheet'], 'analysis/p4-character/manifest.json', 'analysis/p4-character/validation.json', 'final/production-report.md'])
    for frame in p4['records']:
        paths.update(ROOT / frame[key] for key in ['file', 'large', 'metadata'])
    for path in paths:
        if not path.is_file() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise RuntimeError(f'Invalid source archive input: {path}')
    return sorted(paths)


def create_bundle():
    if ARCHIVE.exists():
        return
    entries = []
    intro = '''# 《泪桥》制作工程复现快照

解压后，`song.mp3` 与 `泪桥_像素MV_重制版` 工程目录位于同一级。成片和封面在原交付目录，当前压缩包提供制作源码、输入、字体和原创资源。

在内层工程目录运行 `python -B -X utf8 scripts/render_release.py --smoke` 可重建84张核对帧和一段2秒音画。运行 `python -B -X utf8 scripts/render_release.py --render` 可从源码重建全片。请使用已准备好的 Python 环境，详见内层 `docs/DEPENDENCIES.md`。可向启动脚本提供 FFmpeg 和 ffprobe 的本机路径。

原工程保管完整逐镜缓存和历史审计证据。当前包记录已确认的制作配置，文件摘要见 `工程清单.json`。本机工作目录的最终验收记录随正式成片一起交付。
'''.encode('utf-8')
    with zipfile.ZipFile(ARCHIVE, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in bundle_paths():
            name = f'{ROOT.name}/{path.relative_to(ROOT).as_posix()}'
            if path == ROOT / 'docs/stage-state.json':
                snapshot = read('docs/stage-state.json')
                snapshot.update({'p6_status': 'frozen_source_snapshot', 'source_archive_snapshot': True, 'next_stage': 'Use render_release.py for optional reproduction'})
                data = json.dumps(snapshot, ensure_ascii=False, indent=2).encode('utf-8')
                archive.writestr(name, data)
                entries.append({'file': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
            else:
                archive.write(path, name)
                entries.append({'file': name, 'bytes': path.stat().st_size, 'sha256': sha(path)})
        song = ROOT.parent / 'song.mp3'
        archive.write(song, 'song.mp3')
        entries.append({'file': 'song.mp3', 'bytes': song.stat().st_size, 'sha256': sha(song)})
        archive.writestr('README_开始这里.md', intro)
        entries.append({'file': 'README_开始这里.md', 'bytes': len(intro), 'sha256': hashlib.sha256(intro).hexdigest()})
        archive.writestr('工程清单.json', json.dumps({'files': entries, 'scope': 'Local production reproduction snapshot'}, ensure_ascii=False, indent=2))


def verify_restore():
    scratch = Path(r'D:\codex\work')
    scratch.mkdir(parents=True, exist_ok=True)
    restore = Path(tempfile.mkdtemp(prefix='leiqiao-p6-restore-', dir=scratch))
    with zipfile.ZipFile(ARCHIVE) as archive:
        if archive.testzip() is not None:
            raise RuntimeError('Source archive CRC verification failed')
        manifest = json.loads(archive.read('工程清单.json'))['files']
        expected = {item['file']: item for item in manifest}
        assert len(expected) == len(manifest) and set(archive.namelist()) == {*expected, '工程清单.json'}
        for name in archive.namelist():
            member = PurePosixPath(name)
            assert not member.is_absolute() and '..' not in member.parts and (restore / name).resolve().is_relative_to(restore.resolve())
        archive.extractall(restore)
    for name, item in expected.items():
        restored_file = restore / name
        assert restored_file.stat().st_size == item['bytes'] and sha(restored_file) == item['sha256']
    restored_project = restore / ROOT.name
    assert not (restored_project / 'render/p5-r1/current.json').exists()
    command = [sys.executable, '-B', '-X', 'utf8', str(restored_project / 'scripts/render_release.py'), '--smoke', '--ffmpeg', str(FF), '--ffprobe', str(PROBE)]
    run = subprocess.run(command, cwd=restored_project, capture_output=True, text=True, encoding='utf-8')
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    result = json.loads((restored_project / 'analysis/p6-restore-smoke/receipt.json').read_text('utf-8'))
    result.update({'restored_project': str(restored_project), 'archive_members_verified': len(expected) + 1, 'archive_sha256': sha(ARCHIVE), 'clean_restore_no_render_cache': True})
    save(EVIDENCE / 'restore-verification.json', result)
    print(json.dumps({'restore_pass': result['all_pass'], 'archive_members': result['archive_members_verified'], 'sample_frames': len(result['verified_frames'])}), flush=True)
    return result


def main():
    state = read('docs/stage-state.json')
    approval = read('docs/gate3-approval-20261106.json')
    assert state['current_stage'] == 'P6' and all(gate['approved'] for gate in state['gates'].values()) and approval['approved']
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    create_bundle()
    restore = verify_restore()

    movie_checks = {}
    for level, filename in [('gain19', STEM + '.mp4'), ('original-level', STEM + '_原电平.mp4')]:
        path = FINAL / filename
        streams = probe(path)['streams']
        video = next(s for s in streams if s['codec_type'] == 'video')
        audio = next(s for s in streams if s['codec_type'] == 'audio')
        expected = approval['accepted_movies'][level]
        movie_checks[level] = {
            'file': filename, 'sha256': sha(path), 'bytes': path.stat().st_size,
            'matches_accepted': sha(path) == expected['sha256'] == sha(ROOT / expected['path']),
            'decodes': decode_ok(path),
            'video_spec': (video['codec_name'], video['profile'], video['pix_fmt'], video['width'], video['height'], video['r_frame_rate'], int(video['nb_frames'])) == ('h264', 'High', 'yuv420p', 1920, 1080, '30/1', 6170),
            'audio_spec': audio['codec_name'] == 'aac' and audio['sample_rate'] == '44100',
            'av_duration_delta_s': abs(float(video['duration']) - float(audio['duration'])),
        }
    cover = read('analysis/p6-delivery/cover.json')
    with Image.open(FINAL / 'cover.png') as image:
        cover_ok = image.size == (1920, 1080) and image.format == 'PNG' and sha(FINAL / 'cover.png') == cover['sha256'] == sha(EVIDENCE / 'cover-candidates/S24-03.png')

    prior_sources = [read(f'assets/{name}-source-manifest.json')['files'] for name in ['p3', 'p4', 'p5']]
    all_approved_assets = all(sha(ROOT / item['path']) == item['sha256'] for items in prior_sources for item in items)
    before = read('analysis/p0-old-audit/old-before.json')
    old_root = Path(before['root'])
    expected_old = {item['path']: item['sha256'] for item in before['files']}
    actual_old = {p.relative_to(old_root).as_posix(): sha(p) for p in old_root.rglob('*') if p.is_file()}
    inputs = read('analysis/p0-old-audit/inputs-before.json')['files']
    checks = {
        'GATE3_user_approval_saved': approval['approved'] and state['gates']['GATE-3']['approved'],
        'two_movies_bit_identical_to_accepted': all(x['matches_accepted'] for x in movie_checks.values()),
        'two_final_movies_decode': all(x['decodes'] for x in movie_checks.values()),
        'final_1080P30_H264_AAC': all(x['video_spec'] and x['audio_spec'] for x in movie_checks.values()),
        'final_AV_within_one_frame': all(x['av_duration_delta_s'] < 1/30 for x in movie_checks.values()),
        'cover_actual_S24_encoded_frame': cover_ok,
        'SRT_exact_approved_copy': sha(FINAL / '泪桥_深情版_独立字幕.srt') == sha(ROOT / 'analysis/lyrics.srt'),
        'source_archive_CRC_and_all_member_SHA': restore['archive_sha256'] == sha(ARCHIVE) and restore['archive_members_verified'] > 0,
        'source_archive_clean_offline_reproduction': restore['all_pass'] and restore['clean_restore_no_render_cache'],
        'frozen_G3_files_match': all(sha(ROOT / item['path']) == item['sha256'] for item in approval['approved_files']),
        'P3_P4_P5_source_asset_hashes_match': all_approved_assets,
        'old_project_883_original_hashes_match': len(actual_old) == 883 and actual_old == expected_old,
        'three_original_input_hashes_match': len(inputs) == 3 and all(sha(Path(item['path'])) == item['sha256'] for item in inputs),
        'six_current_root_documents': all((ROOT / n).is_file() and 'P6' in (ROOT / n).read_text('utf-8')[:1500] for n in ROOT_DOCS),
        'production_report_and_dependencies': (FINAL / 'production-report.md').is_file() and (ROOT / 'docs/DEPENDENCIES.md').is_file(),
        'P5_full_quality_receipt_retained': read('analysis/p5-review/validation.json')['all_pass'],
    }
    verification = {'all_pass': all(checks.values()), 'checks': checks, 'client_date': '2026-11-07', 'movies': movie_checks, 'cover': cover, 'restore': restore, 'old_project_files': len(actual_old), 'scope': 'Actual final files and source archive, plus preserved P5 full-film QA and user GATE-3 approval'}
    save(FINAL / 'verification.json', verification)
    if not verification['all_pass']:
        raise RuntimeError('Final checks failed: ' + ', '.join(k for k, v in checks.items() if not v))

    payload_names = [STEM+'.mp4', STEM+'_原电平.mp4', '泪桥_深情版_独立字幕.srt', 'cover.png', 'README.md', 'production-report.md', ARCHIVE.name, 'verification.json']
    payload = [{'file': name, 'bytes': (FINAL / name).stat().st_size, 'sha256': sha(FINAL / name)} for name in payload_names]
    save(FINAL / 'delivery-manifest.json', {'release': 'P6 final', 'client_date': '2026-11-07', 'approved_cut': 'P5 r1', 'approval_reference': 'docs/gate3-approval-20261106.json', 'files': payload, 'checksums': 'SHA256SUMS.txt', 'project_status': 'P6 complete'})
    checksum_records = payload + [{'file': 'delivery-manifest.json', 'sha256': sha(FINAL / 'delivery-manifest.json')}]
    checksum_lines = [f"{item['sha256']}  {item['file']}" for item in checksum_records]
    (FINAL / 'SHA256SUMS.txt').write_text('\n'.join(checksum_lines)+'\n', 'utf-8')
    for line in (FINAL / 'SHA256SUMS.txt').read_text('utf-8').splitlines():
        digest, filename = line.split('  ', 1)
        assert sha(FINAL / filename) == digest
    state.update({'p6_status': 'complete', 'last_client_date': '2026-11-07', 'completed_utc': datetime.now(timezone.utc).isoformat(), 'next_stage': 'complete', 'final_manifest': 'final/delivery-manifest.json', 'final_verification': 'final/verification.json'})
    save(ROOT / 'docs/stage-state.json', state)
    print(json.dumps({'complete': True, 'checks': len(checks), 'checksum_files': len(checksum_lines), 'archive_MiB': round(ARCHIVE.stat().st_size/1048576, 2), 'restored_frames': len(restore['verified_frames'])}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
