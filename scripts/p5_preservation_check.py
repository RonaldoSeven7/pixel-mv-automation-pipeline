"""Check P5 authorization and frozen inputs, without rendering or altering assets.

The report is a current snapshot, not GATE-3 or an animation quality verdict.
Run again with --final-scan after all P5 documents and metadata are written.
Only the selected JSON report is written. Hashes and paths stay in that file.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {'.py', '.mjs', '.js', '.md', '.json', '.html', '.txt', '.srt', '.csv', '.ts', '.tsx'}
ROOT_DOCS = ['PROJECT_STATUS.md', 'HANDOFF.md', 'CHANGELOG.md', 'ART_DIRECTION.md', 'QUALITY_REPORT.md', 'README.md']


def read_json(path):
    return json.loads(path.read_text('utf-8-sig'))


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def project_path(relative):
    path = (ROOT / relative).resolve()
    path.relative_to(ROOT.resolve())
    return path


def compare_file(path, expected, label, expected_bytes=None):
    path = Path(path)
    result = {'path': str(path), 'label': label, 'expected_sha256': expected, 'exists': path.is_file()}
    if result['exists']:
        result.update(sha256=sha256(path), bytes=path.stat().st_size)
        result['matches'] = result['sha256'] == expected
        if expected_bytes is not None:
            result['expected_bytes'] = expected_bytes
            result['matches'] = result['matches'] and result['bytes'] == expected_bytes
    else:
        result['matches'] = False
    return result


def compare_records(records, label):
    return [compare_file(project_path(x['path']), x['sha256'], label, x.get('bytes')) for x in records]


def approved_lines():
    content = (ROOT / 'analysis/lyrics.txt').read_text('utf-8-sig')
    section = content.split('[LINES]', 1)[1].split('\n[', 1)[0]
    return {row.split('\t')[0]: row.split('\t')[1] for row in section.splitlines() if row.startswith('L')}


def p5_scan_paths():
    """Current P5 sources plus their shared status/hand-off documents.

    Approved lyrics.txt / lyrics.srt and historical authority documents are not
    new P5 copies. P4 review HTML is not a frozen production asset and is not
    checked for byte identity here.
    """
    paths = {ROOT / name for name in ROOT_DOCS}
    paths.add(ROOT / 'docs/stage-state.json')
    for directory in ['scripts', 'docs', 'story', 'analysis', 'art', 'assets', 'render']:
        base = ROOT / directory
        if not base.exists():
            continue
        for item in base.iterdir():
            if item.name.lower().startswith('p5') or item.name.lower().startswith('serve_gate3'):
                if item.is_dir():
                    paths.update(p for p in item.rglob('*') if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES)
                elif item.is_file() and item.suffix.lower() in TEXT_SUFFIXES:
                    paths.add(item)
    if (ROOT / 'final').exists():
        paths.update(p for p in (ROOT / 'final').rglob('*') if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES)
    return sorted(p for p in paths if p.is_file())


def scan_p5_lyric_copies(final_scan=False):
    """Exact approved full-line scan, including JSON escaped Unicode values.

    Report IDs rather than lyric text. This is a bounded static scan of files
    which exist at this moment, not a promise about future files or obfuscated
    text assembled at runtime.
    """
    lyrics = approved_lines()
    records, leaks, unreadable, changed = [], [], [], []
    approved_exports = {}
    current_receipt = ROOT / 'render/p5-r1/current.json'
    if current_receipt.is_file():
        current = json.loads(current_receipt.read_text('utf-8'))
        exported = (ROOT / current.get('srt', '__missing__')).resolve()
        approved_srt = ROOT / 'analysis/lyrics.srt'
        if exported.is_relative_to((ROOT / 'render/p5-r1').resolve()) and exported.suffix.lower() == '.srt' and exported.is_file() and sha256(exported) == sha256(approved_srt):
            approved_exports[exported] = {'path': str(exported), 'sha256': sha256(exported), 'basis': 'v3 section13 explicitly requires independent SRT export; exact approved SRT bytes only'}
    for path in p5_scan_paths():
        before = sha256(path)
        try:
            content = path.read_text('utf-8-sig')
            if path.suffix.lower() == '.json':
                content += '\n' + json.dumps(json.loads(content), ensure_ascii=False)
        except (UnicodeError, json.JSONDecodeError, OSError) as error:
            unreadable.append({'path': str(path), 'error': str(error)})
            continue
        after = sha256(path)
        record = {'path': str(path), 'sha256': after, 'bytes': path.stat().st_size, 'stable_while_reading': before == after}
        records.append(record)
        if before != after:
            changed.append(str(path))
        if path.resolve() in approved_exports:
            continue
        for line_id, text in lyrics.items():
            if text and text in content:
                leaks.append({'path': str(path), 'line_id': line_id})
    return {
        'scope': 'Currently existing P5-prefixed code/docs/metadata, shared six root documents and stage state; final text files if any',
        'method': 'Exact approved full-line containment in UTF-8 text and decoded JSON; report line IDs only',
        'final_scan_requested': final_scan,
        'final_completeness_claim': False,
        'limits': 'Files may still be created or edited. Rerun after production settles. Does not detect intentionally obfuscated runtime text.',
        'files_scanned': records, 'file_count': len(records), 'leaks': leaks,
        'explicitly_required_exact_SRT_exports': list(approved_exports.values()),
        'unreadable': unreadable, 'changed_during_read': changed,
        'all_current_files_pass': not leaks and not unreadable and not changed,
    }


def build_report(final_scan=False):
    state = read_json(ROOT / 'docs/stage-state.json')
    gate_l = read_json(ROOT / 'docs/gate-l-approval-20261103.json')
    gate1 = read_json(ROOT / 'docs/gate1-approval-20261104.json')
    gate2_path = project_path(state['gates']['GATE-2']['approval_reference'])
    gate2 = read_json(gate2_path)
    checks, evidence = {}, {}
    checks['current_stage_P5'] = state.get('current_stage') == 'P5'
    checks['gate_L_1_2_explicit_approved'] = all(state['gates'][g].get('approved') is True for g in ['GATE-L', 'GATE-1', 'GATE-2']) and all(g.get('approved') is True for g in [gate_l, gate1, gate2])
    checks['gate3_still_unapproved'] = state['gates']['GATE-3'].get('approved') is False
    checks['grid_story_title_retained'] = state['production_defaults'].get('grid') == [384, 216, 5] and state['production_defaults'].get('story_locked') is True and state['production_defaults'].get('title') == 'A'
    evidence['gate2_approval'] = {'path': str(gate2_path), 'sha256': sha256(gate2_path), 'user_statement': gate2.get('user_statement'), 'scope': gate2.get('scope'), 'limits': gate2.get('limits')}

    timing = read_json(ROOT / 'analysis/word-timing.json')
    timing_values = [(e['line_id'], e['char_index'], e['start'], e['end']) for e in timing['events']]
    timing_hash = hashlib.sha256(json.dumps(timing_values).encode()).hexdigest()
    lyric_checks = [compare_file(ROOT / 'analysis/lyrics.txt', gate_l['lyrics_sha256'], 'GATE-L TXT'), compare_file(ROOT / 'analysis/lyrics.srt', gate_l['srt_sha256'], 'GATE-L SRT')]
    lyrics = approved_lines()
    evidence['approved_lyrics'] = {'files': lyric_checks, 'timing_values_sha256': timing_hash, 'expected_timing_values_sha256': gate_l['timing_values_sha256'], 'events': len(timing_values), 'lines': len(lyrics), 'characters': sum(map(len, lyrics.values()))}
    checks['approved_TXT_SRT_unchanged'] = all(x['matches'] for x in lyric_checks)
    checks['approved239_timing_values_unchanged'] = len(timing_values) == 239 and timing_hash == gate_l['timing_values_sha256']
    checks['25_lines239_characters_retained'] = len(lyrics) == 25 and sum(map(len, lyrics.values())) == 239

    p3_manifest_path = ROOT / 'art/p3-r1/manifest.json'
    p3_source_path = ROOT / 'assets/p3-source-manifest.json'
    p3_manifests = [compare_file(p3_manifest_path, gate1['approved_art_manifest_sha256'], 'GATE-1 art manifest'), compare_file(p3_source_path, gate1['approved_source_assets_manifest_sha256'], 'GATE-1 source manifest')]
    p3_images = compare_records(read_json(p3_manifest_path)['assets'], 'P3 approved image')
    p3_assets = compare_records(read_json(p3_source_path)['files'], 'P3 source asset')
    evidence['P3'] = {'manifests': p3_manifests, 'images': p3_images, 'source_assets': p3_assets}
    checks['GATE1_P3_manifests_unchanged'] = all(x['matches'] for x in p3_manifests)
    checks['all80_P3_images_unchanged'] = len(p3_images) == 80 and all(x['matches'] for x in p3_images)
    checks['all_P3_source_assets_unchanged'] = len(p3_assets) == 27 and all(x['matches'] for x in p3_assets)

    gate2_frozen = compare_records(gate2['approved_files'], 'GATE-2 explicitly frozen file')
    p4_assets = compare_records(read_json(ROOT / 'assets/p4-source-manifest.json')['files'], 'P4 frozen source/production asset')
    p4_media = []
    for kind in ['sample', 'opening']:
        receipt = read_json(ROOT / f'render/p4-r1/{kind}-current.json')
        p4_media.extend([compare_file(project_path(receipt['file']), receipt['video_sha256'], f'P4 {kind} +19dB video'), compare_file(project_path(receipt['original_file']), receipt['original_sha256'], f'P4 {kind} original-level video')])
    actions = read_json(ROOT / 'analysis/p4-character/manifest.json')['records']
    frozen_by_path = {x['path']: x for x in read_json(ROOT / 'assets/p4-source-manifest.json')['files']}
    action_reference_checks = []
    for action in actions:
        for field in ['video', 'strip', 'metadata']:
            relative = action[field]
            action_reference_checks.append({'who': action['who'], 'action': action['action'], 'kind': field, 'path': relative, 'present_in_frozen_source_manifest': relative in frozen_by_path, 'file_exists': project_path(relative).is_file()})
    evidence['P4'] = {'explicit_gate2_files': gate2_frozen, 'source_manifest_assets': p4_assets, 'review_media': p4_media, 'action_references': action_reference_checks, 'review_HTML_not_frozen': True, 'scope_note': 'Gate receipt freezes listed production files, not read-only review HTML status text.'}
    checks['all_GATE2_explicit_frozen_files_unchanged'] = bool(gate2_frozen) and all(x['matches'] for x in gate2_frozen)
    checks['all173_P4_assets_unchanged'] = len(p4_assets) == 173 and all(x['matches'] for x in p4_assets)
    checks['four_actual_P4_review_media_unchanged'] = len(p4_media) == 4 and all(x['matches'] for x in p4_media)
    checks['all28_actions_have_frozen_video_strip_metadata'] = len(actions) == 28 and len(action_reference_checks) == 84 and all(x['present_in_frozen_source_manifest'] and x['file_exists'] for x in action_reference_checks)

    baseline = read_json(ROOT / 'analysis/p0-old-audit/old-before.json')
    old_root = Path(baseline['root'])
    before = {x['path']: x for x in baseline['files']}
    actual = {p.relative_to(old_root).as_posix(): p for p in old_root.rglob('*') if p.is_file()}
    old_checks = [compare_file(actual[name], row['sha256'], 'P0 old project', row['size']) for name, row in before.items() if name in actual]
    missing, added = sorted(set(before) - set(actual)), sorted(set(actual) - set(before))
    evidence['old_project'] = {'root': str(old_root), 'baseline_file': str(ROOT / 'analysis/p0-old-audit/old-before.json'), 'expected_count': len(before), 'actual_count': len(actual), 'added': added, 'missing': missing, 'files': old_checks}
    checks['old883_names_sizes_SHA256_unchanged'] = len(before) == len(actual) == len(old_checks) == 883 and not missing and not added and all(x['matches'] for x in old_checks)
    originals = [compare_file(Path(x['path']), x['sha256'], 'P0 original input', x.get('size', x.get('bytes'))) for x in read_json(ROOT / 'analysis/p0-old-audit/inputs-before.json')['files']]
    evidence['original_inputs'] = originals
    checks['three_original_inputs_unchanged'] = len(originals) == 3 and all(x['matches'] for x in originals)

    final_mp4 = sorted(str(p) for p in (ROOT / 'final').rglob('*') if p.is_file() and p.suffix.lower() == '.mp4') if (ROOT / 'final').exists() else []
    evidence['final_mp4'] = final_mp4
    checks['no_final_MP4_before_GATE3'] = not final_mp4
    evidence['P5_first_cut_location'] = str(ROOT / 'render/p5-r1')
    scan = scan_p5_lyric_copies(final_scan)
    evidence['P5_lyric_storage_scan'] = scan
    checks['current_P5_text_scan_no_full_lyric_copies'] = scan['all_current_files_pass']
    return {'client_date': '2026-11-05', 'created_utc': datetime.now(timezone.utc).isoformat(), 'scope': 'P5 authorization and byte preservation only; current snapshot, not animation QA or GATE-3 acceptance', 'all_pass': all(checks.values()), 'checks': checks, 'evidence': evidence, 'gate3_approved': False, 'limits': ['P5 files may still be created; rerun --final-scan after production settles', 'P4 media is hash-preserved here, not re-decoded or artistically re-approved', 'Review HTML status updates are outside frozen production scope']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--final-scan', action='store_true', help='Record that the caller requested the post-production text scan; no automatic acceptance')
    parser.add_argument('--output', default='analysis/p5-review/preservation.json')
    args = parser.parse_args()
    report = build_report(args.final_scan)
    output = project_path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    print(json.dumps({'all_pass': report['all_pass'], 'checks': len(report['checks']), 'failed': [k for k, value in report['checks'].items() if not value], 'old_files': report['evidence']['old_project']['actual_count'], 'P3_images': len(report['evidence']['P3']['images']), 'P4_assets': len(report['evidence']['P4']['source_manifest_assets']), 'P5_text_files_scanned': report['evidence']['P5_lyric_storage_scan']['file_count'], 'lyric_copy_findings': len(report['evidence']['P5_lyric_storage_scan']['leaks']), 'scan_is_current_snapshot': True}, ensure_ascii=False))
    return 0 if report['all_pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
