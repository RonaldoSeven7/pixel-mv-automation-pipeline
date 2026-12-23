"""Validate Q03 r2 scope and preservation. Never save reviews or approve gates."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, urllib.request
from p2_timing_constraints import jointly_select

R = Path(__file__).resolve().parents[1]
A = R / 'analysis'
O = A / 'p2-review/q03-r2'
OLD = R.with_name('泪桥_像素MV')
TARGET = {'L07', 'L17'}

def read(p):
    return json.loads(p.read_text('utf-8'))

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def sections(text):
    result, key = {}, None
    for line in text.splitlines():
        if line.startswith('[') and line.endswith(']'):
            key = line[1:-1]
            result[key] = []
        elif key and line and not line.startswith('#'):
            result[key].append(line.split('\t'))
    return result

def seconds(s):
    h, m, sec, ms = map(int, re.split('[:,]', s))
    return h * 3600 + m * 60 + sec + ms / 1000

txt = (A / 'lyrics.txt').read_text('utf-8')
parts = sections(txt)
lyrics = {x[0]: x[1] for x in parts['LINES']}
proposed = {x[0]: x[2] for x in parts['USER_PROPOSED_LINES']}
checked = {x[0] for x in parts['USER_PROPOSED_LINES'] if x[1] == '1'}
d = read(A / 'word-timing.json')
before = read(O / 'before-word-timing.json')
events = d['events']
rows = {lid: [e for e in events if e['line_id'] == lid] for lid in lyrics}
old_rows = {lid: [e for e in before['events'] if e['line_id'] == lid] for lid in lyrics}
raw = {x['line_id']: x for x in read(O / 'acoustic-candidates.json')['lines']}
snapshot = read(O / 'input-snapshot.json')
correction = read(O / 'correction-report.json')
meta = read(A / 'p2-review/user-review.json')
state = read(R / 'docs/stage-state.json')
qa = read(O / 'browser-qa-r2.json')
page = json.load(urllib.request.urlopen('http://127.0.0.1:8775/data'))
overrides = read(A / 'p2-alignment/review-overrides.json')

srt = []
for block in re.split(r'\n\s*\n', (A / 'lyrics.srt').read_text('utf-8').strip()):
    lines = block.splitlines()
    start, end = lines[1].split(' --> ')
    srt.append((int(lines[0]), seconds(start), seconds(end), ''.join(lines[2:])))

source_checks = []
for item in read(A / 'p0-old-audit/inputs-before.json')['files']:
    p = Path(item['path'])
    actual = sha(p)
    source_checks.append({'path': str(p), 'sha256': actual, 'matches_P0': actual == item['sha256']})
old_before = read(A / 'p0-old-audit/old-before.json')['files']
old_after = [{'path': p.relative_to(OLD).as_posix(), 'size': p.stat().st_size, 'sha256': sha(p)}
             for p in sorted(OLD.rglob('*')) if p.is_file()]

joint_recomputed = {}
for lid in TARGET:
    accepted, rejected = jointly_select([e['score_start'] for e in rows[lid]], raw[lid]['chars'])
    joint_recomputed[lid] = (accepted, rejected)
threshold_ok = all(
    row[i+1]['start'] - row[i]['start'] >=
    max(.10, .65 * (row[i+1]['score_start'] - row[i]['score_start'])) - 1e-5
    for lid, row in rows.items() if lid in TARGET for i in range(len(row)-1))
old_compressed = [old_rows['L17'][b]['start'] - old_rows['L17'][a]['start'] for a, b in [(6, 7), (10, 11)]]
new_gaps = [rows['L17'][b]['start'] - rows['L17'][a]['start'] for a, b in [(6, 7), (10, 11)]]
gap_offset = 20 * 3.6364
independent_pickups = any(abs((rows['L17'][i]['start']-rows['L07'][i]['start'])-gap_offset) > .1 for i in [2, 3])
grid = [tuple(x[:2]) for x in parts['SCORE_EVENTS']]
expected_grid = [(e['line_id'], str(e['char_index'])) for e in events]
bar_events = [x for b in read(A / 'p2-alignment/bar-grid.json')['bars'] for x in b['syllables_starting_here']]

checks = {
    '25_lines_239_unique_char_events': len(lyrics) == 25 and len(events) == 239 and
        len({(e['line_id'], e['char_index']) for e in events}) == 239 and
        {(e['line_id'], e['char_index']) for e in events} == {(lid, i) for lid, t in lyrics.items() for i in range(len(t))},
    'L07_13_chars_13_cells_and_L17_13': len(lyrics['L07']) == len(rows['L07']) == len(lyrics['L17']) == len(rows['L17']) == 13,
    'canonical_matches_all_saved_proposals': lyrics == proposed,
    'old_L07_text_retained_only_in_TXT': len(parts['PRIOR_LINE_TEXT_R1']) == 1 and parts['PRIOR_LINE_TEXT_R1'][0][0] == 'L07' and len(parts['PRIOR_LINE_TEXT_R1'][0][1]) == 11,
    'other23_event_rows_exactly_unchanged': all(rows[lid] == old_rows[lid] for lid in lyrics if lid not in TARGET),
    'all_caption_windows_unchanged': all((x['display_start'], x['display_end']) == (y['display_start'], y['display_end']) for x, y in zip(d['lines'], before['lines'])),
    'other23_user_checkmarks_retained': checked == set(lyrics)-TARGET and set(meta['checked_lines']) == checked,
    'original_saved_time_and_changed_line_record_retained': meta['saved_utc'] == snapshot['user_review']['saved_utc'] and meta['original_user_changed_lines'] == ['L07'],
    'user_notes_section_still_present': '[USER_REVIEW_NOTES]' in txt,
    'lyrics_not_mutated_by_browser_test': sha(A / 'lyrics.txt') == correction['lyrics_sha256_after'] == meta['lyrics_sha256'],
    'independent_audio_windows_and_provenance': raw['L07']['crop'] == [45.94, 54.22] and raw['L17']['crop'] == [117.82, 126.98] and
        all(e['grid_position_origin'] == 'first_pass_audio_reconstruction_for_user_text' for e in rows['L07']) and independent_pickups,
    'joint_rule_reproduces_target_acceptance': all(
        [e['time_source'] == 'bounded_acoustic_correction' for e in rows[lid]] == joint_recomputed[lid][0] for lid in TARGET),
    'old_L17_two_compressions_reproduced': abs(old_compressed[0]-.05155) < 1e-5 and abs(old_compressed[1]-.07335) < 1e-5,
    'new_L17_two_gaps_about_227ms': all(abs(g-.227275) < 1e-5 for g in new_gaps),
    'target_joint_intervals_satisfy_guard': threshold_ok,
    'positive_durations_monotonic_no_overlap': all(e['end'] > e['start'] for e in events) and
        all(events[i]['end'] <= events[i+1]['start'] + 1e-5 for i in range(len(events)-1)),
    'bounded_acoustic_onsets_only': all(abs(e['acoustic_delta_s']) <= .25001 and e['acoustic_probability'] >= .35 for e in events if e['time_source'] == 'bounded_acoustic_correction'),
    '77_acoustic_162_base_events': sum(e['time_source'] == 'bounded_acoustic_correction' for e in events) == 77 and sum(e['time_source'] == 'score_formula' for e in events) == 162,
    'TXT_score_events_match': grid == expected_grid,
    'bar_grid_239_events': len(bar_events) == 239 and {(x['line_id'],x['char_index']) for x in bar_events} == {(e['line_id'],e['char_index']) for e in events},
    'SRT25_current_text_and_same_windows': len(srt) == 25 and all(c[0] == i+1 and c[3] == lyrics[f'L{i+1:02}'] and abs(c[1]-d['lines'][i]['display_start']) <= .00051 and abs(c[2]-d['lines'][i]['display_end']) <= .00051 for i,c in enumerate(srt)),
    'SRT_no_overlap_and_covers_candidates': all(srt[i][2] <= srt[i+1][1]+.001 for i in range(24)) and all(c[1] <= min(e['start'] for e in rows[f'L{i+1:02}'])+.001 and c[2] >= max(e['end'] for e in rows[f'L{i+1:02}'])-.001 for i,c in enumerate(srt)),
    'server_current_239_events_and_saved_marks': len(page['lines']) == 25 and sum(len(x['words']) for x in page['lines']) == 239 and {x['id'] for x in page['lines'] if x['checked']} == checked,
    'browser16_checks_pass_no_save': qa['all_pass'] and len(qa['checks']) == 16 and qa['user_save_was_not_called'],
    'future_overrides_preserve_target_events': all(overrides['lines'][lid]['events'] == rows[lid] for lid in TARGET),
    'builder_user_data_guard_retained': "'[USER_PROPOSED_LINES]'" in (R/'scripts/p2_build_timeline.py').read_text('utf-8') and 'review-overrides.json' in (R/'scripts/p2_build_timeline.py').read_text('utf-8'),
    'all_candidates_and_gates_unapproved': all(not e['approved'] for e in events) and all(not x['approved'] for x in d['lines']) and all(not x['approved'] for x in state['gates'].values()) and not meta['gate_approved'],
    'stage_remains_P2_relisten_two_targets': state['current_stage'] == 'P2' and set(state['gates']['GATE-L']['requires_relisten']) == TARGET,
    'remaining8_risk_lines_explicit': len(state['gates']['GATE-L']['other_timing_risk_lines']) == 8,
    'protected_inputs_unchanged': all(x['matches_P0'] for x in source_checks),
    'old_project_all_files_unchanged': old_before == old_after,
    'no_new_story_or_final_film': not (R/'story/story.md').exists() and not list((R/'final').glob('*.mp4')),
}

leaks = []
scan = [A/'song.md', A/'lyrics-review.md', A/'song-analysis.json', A/'word-timing.json']
for folder in [A/'p2-review', A/'p2-alignment', R/'scripts']:
    scan.extend(p for p in folder.rglob('*') if p.is_file() and p.suffix in {'.json','.md','.html','.py','.mjs'})
for p in scan:
    content = p.read_text('utf-8')
    for lid, text in lyrics.items():
        if text in content:
            leaks.append({'path': p.relative_to(R).as_posix(), 'line_id': lid})
checks['no_full_lyric_lines_in_reports_metadata_scripts'] = not leaks
artifacts = ['PROJECT_STATUS.md','HANDOFF.md','QUALITY_REPORT.md','README.md','CHANGELOG.md','ART_DIRECTION.md',
             'analysis/lyrics.txt','analysis/lyrics.srt','analysis/word-timing.json','analysis/song.md','analysis/song-analysis.json',
             'analysis/lyrics-review.md','analysis/p2-review/index.html','analysis/p2-review/user-review.json',
             'analysis/p2-review/q03-r2/README.md','analysis/p2-review/q03-r2/browser-qa-r2.json',
             'analysis/p2-alignment/review-overrides.json','docs/stage-state.json','docs/p2-gate-l-submission.json']
receipt = {
    'created_utc': datetime.now(timezone.utc).isoformat(), 'revision': 'q03-r2',
    'scope': 'L07 text/timing and L17 timing correction, UI stale-grid protection, preservation; not human listening acceptance',
    'all_pass': all(checks.values()), 'checks': checks, 'lyric_storage_leaks': leaks,
    'protected_inputs': source_checks, 'old_files': len(old_after),
    'old_L17_gaps_s': old_compressed, 'new_L17_gaps_s': new_gaps,
    'known_remaining_risk_pairs_outside_scope': 8,
    'notes_preservation_limit': 'Original notes were retained in place by scoped section replacement; no separate plaintext note archive was created.',
    'artifacts': [{'path': p, 'sha256': sha(R/p), 'bytes': (R/p).stat().st_size} for p in artifacts],
    'gate_approved': False, 'review_url': 'http://127.0.0.1:8775/'
}
with (O/'validation.json').open('x', encoding='utf-8') as f:
    json.dump(receipt, f, ensure_ascii=False, indent=2)
print(json.dumps({'all_pass': receipt['all_pass'], 'checks': len(checks), 'failed': [k for k,v in checks.items() if not v], 'old_files': len(old_after), 'leaks': leaks}, ensure_ascii=False))
assert receipt['all_pass']
