"""Read-only independent timing scan; no lyric text is exported."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
P=R/'analysis/p2-review/q03-r2/before-word-timing.json'
D=json.loads(P.read_text('utf-8'))
groups={}
for e in D['events']:groups.setdefault(e['line_id'],[]).append(e)
rows=[]
for lid,events in groups.items():
    for a,b in zip(events,events[1:]):
        gap=b['start']-a['start'];sg=b['score_start']-a['score_start']
        duration=a['end']-a['start']; nominal=a['score_end']-a['score_start']
        if gap<.15 or duration<.1:
            rows.append({'line_id':lid,'first_char_index':a['char_index'],'second_char_index':b['char_index'],
                         'first_onset':a['start'],'second_onset':b['start'],'onset_gap_s':round(gap,5),
                         'score_onset_gap_s':round(sg,5),'gap_to_score_ratio':round(gap/sg,5),
                         'first_duration_s':round(duration,5),'first_score_duration_s':round(nominal,5),
                         'first_source':a['time_source'],'second_source':b['time_source']})
result={'scope':'Independent read-only review of pre-fix P2 timing candidates; no lyric text copied.',
        'word_timing_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),
        'scan_rule':'Report adjacent onset gap <0.15s OR first-character visible interval <0.10s; this is a review heuristic, not a musical impossibility threshold.',
        'findings':rows,
        'root_cause':'Independent per-character acoustic acceptance mixes score and shifted acoustic clocks. Clamping the preceding end to the next onset can leave very short positive intervals, which the current positivity check accepts.',
        'required_fix_scope':['L07 rebuilt from its own 13-character user-corrected text and its own audio window','L17 adjacent groups jointly checked'],
        'other_lines':'Report only; do not silently change user-checked timings outside the requested scope.',
        'gate_L_approved':False}
result['input_file']=str(P.relative_to(R))
with (OUT/'timing-audit.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps({'reported_pairs':len(rows),'source_sha256':result['word_timing_sha256']},ensure_ascii=False))
