"""Measure actual P5 native frames and metadata; report defects, never fix assets.

Input: render/p5-r1/current.json with frame_metadata, native_frames_index and
base_frames_index. Output only analysis/p5-review/motion.json and color-series.json.
Missing contact/target information is explicitly unmeasured, never zero error.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import importlib
import json
import math
import sys

import numpy as np
from PIL import Image, ImageColor

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_FRAMES = 6170
FPS = 30


def load(path):
    return json.loads(path.read_text('utf-8-sig'))


def resolve(value):
    path = (ROOT / value).resolve()
    path.relative_to(ROOT.resolve())
    return path


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def vector(value):
    return isinstance(value, (list, tuple)) and len(value) == 2 and all(finite_number(x) for x in value)


def peak_or_none(values):
    return max(values) if values else None


def add_count(mapping, key, n=1):
    mapping[key] = mapping.get(key, 0) + n


def box_mask(boxes):
    mask = np.zeros((216, 384), dtype=bool)
    malformed = 0
    for box in boxes:
        if isinstance(box, dict):
            box = box.get('box', box.get('bbox', []))
        if not isinstance(box, (list, tuple)) or len(box) != 4 or not all(finite_number(x) for x in box):
            malformed += 1
            continue
        x1, y1, x2, y2 = [round(x) for x in box]
        x1, x2 = max(0, x1), min(384, x2)
        y1, y2 = max(0, y1), min(216, y2)
        if x2 > x1 and y2 > y1:
            mask[y1:y2, x1:x2] = True
    return mask, malformed


def boxes_collision(mask, boxes):
    """Match engine's per-box sum, also measure union to expose double counting."""
    summed = 0
    for box in boxes:
        one, _ = box_mask([box])
        summed += int(np.count_nonzero(mask & one))
    union, malformed = box_mask(boxes)
    return summed, int(np.count_nonzero(mask & union)), malformed


def color_row(image, index):
    hsv = np.asarray(image.convert('HSV'), dtype=np.float64) / 255
    rgb = np.asarray(image, dtype=np.float64) / 255
    h, s, v = hsv[:, :, 0] * 360, hsv[:, :, 1], hsv[:, :, 2]
    weight = s * (v > .08)
    denominator = weight.sum()
    warm = (h <= 70) | (h >= 330)
    cool = (h >= 150) & (h <= 300)
    w = float((weight * warm).sum() / denominator) if denominator else 0.0
    c = float((weight * cool).sum() / denominator) if denominator else 0.0
    category = 'warm' if w >= .5 and w - c >= .1 else 'cool' if c >= .5 and c - w >= .1 else 'mixed'
    return {'frame': index, 'time_s': index / FPS, 'mean_v': float(v.mean()), 'mean_s': float(s.mean()), 'warm_weight_share': w, 'cool_weight_share': c, 'category': category, 'mean_r_minus_b': float((rgb[:, :, 0] - rgb[:, :, 2]).mean())}


def index_map(path):
    value = load(path)
    rows = value['frames']
    result = {int(row['index']): row['file'] for row in rows}
    return result, len(rows) == len(result)


def caption_mask(engine, timing, metadata):
    sub = metadata.get('subtitle', {})
    if not sub.get('visible'):
        return None, np.zeros((216, 384), dtype=bool)
    lid = sub['line_id']
    active = max((event['char_index'] for event in timing['events'] if event['line_id'] == lid and event['start'] <= metadata['global_time']), default=-1)
    layer, _ = engine.caption_layer(lid, sub['style'], sub['placement'], active, sub.get('y_offset', 0))
    layer = layer.copy()
    alpha = np.asarray(layer)[:, :, 3].copy()
    rank = sub['binary_reveal_rank']
    if not finite_number(rank) or not 0 <= rank <= 16:
        raise ValueError('Invalid binary reveal rank')
    ranks = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.uint8)
    alpha[np.tile(ranks, (54, 96)) >= rank] = 0
    layer.putalpha(Image.fromarray(alpha))
    return layer, alpha > 0


def check_current(receipt_path):
    receipt = load(receipt_path)
    metadata_path = resolve(receipt['frame_metadata'])
    native_index_path = resolve(receipt['native_frames_index'])
    base_index_path = resolve(receipt['base_frames_index'])
    rows = load(metadata_path)
    natives, native_indices_unique = index_map(native_index_path)
    bases, base_indices_unique = index_map(base_index_path)
    palette_path = ROOT / 'assets/palettes/master-96.json'
    colors = load(palette_path)['colours']
    colors = [tuple(ImageColor.getrgb(c)) if isinstance(c, str) else tuple(c) for c in colors]
    lookup = np.zeros(1 << 24, dtype=bool)
    for r, g, b in colors:
        lookup[(r << 16) | (g << 8) | b] = True

    timing = load(ROOT / 'analysis/word-timing.json')
    try:
        engine = importlib.import_module('p5_engine')
        mask_engine_error = None
    except Exception as error:
        engine = None
        mask_engine_error = f'{type(error).__name__}: {error}'

    expected_shots = [x['id'] for x in load(ROOT / 'story/p5-r1/shots.json')['shots']]
    checks = {}
    checks['6170_metadata_rows_indexed_contiguously'] = len(rows) == EXPECTED_FRAMES and all(m.get('index') == i for i, m in enumerate(rows))
    checks['6170_final_native_index_entries'] = native_indices_unique and set(natives) == set(range(EXPECTED_FRAMES))
    checks['6170_base_native_index_entries'] = base_indices_unique and set(bases) == set(range(EXPECTED_FRAMES))
    errors = {'native_load': [], 'base_load': [], 'native_size': [], 'base_size': [], 'palette': [], 'metadata_native_hash': [], 'noncut_root_jumps': [], 'foot_contact_slips': [], 'hand_target_errors': [], 'camera': [], 'caption_mask': [], 'caption_image_mismatch': [], 'caption_metadata_counts': [], 'face_collision': [], 'critical_collision': [], 'malformed_boxes': [], 'time': []}
    gaps = {'actors_missing_roots': {}, 'actors_missing_world_roots': {}, 'actor_frames_no_feet': {}, 'foot_entries_missing_world_or_contact': {}, 'actor_frames_no_hand_error_field': {}, 'visible_caption_frames_missing_measurements': []}
    root_deltas, foot_deltas, target_errors = [], [], []
    roots_measured = feet_measured = hands_measured = visible_caption_frames = masks_measured = 0
    placements = set()
    previous_actors = {}
    shot_stats = {}
    color_rows = []
    max_run = 0
    repeated_runs = []
    run_start = 0
    previous_rgb_hash = None
    first_last = {}
    transition_extra_frames = set()
    previous_sid = None
    for i, m in enumerate(rows):
        index = m.get('index', i)
        sid = m.get('shot_id', 'UNKNOWN')
        if previous_sid is not None and sid != previous_sid:
            transition_extra_frames.update(n for n in range(max(0, index - 5), min(EXPECTED_FRAMES, index + 6)))
        previous_sid = sid
        if not finite_number(m.get('global_time')) or abs(m['global_time'] - index / FPS) > 1e-6:
            errors['time'].append({'frame': index, 'recorded_time': m.get('global_time')})
        stat = shot_stats.setdefault(sid, {'frames': 0, 'native_hashes': set(), 'base_hashes': set(), 'phase_labels': Counter(), 'actual_action_labels': Counter(), 'actor_action_labels': Counter(), 'actor_state_signatures': set(), 'actor_frames': 0, 'frames_with_actors': 0, 'frames_without_actors': 0, 'measured_root_pairs': 0, 'measured_contact_pairs': 0, 'measured_hand_targets': 0})
        stat['frames'] += 1
        phase_value = m.get('action_phase', m.get('phase'))
        if phase_value is not None:
            stat['phase_labels'][str(phase_value)] += 1
        actual_value = m.get('actual_action', m.get('actual_actions'))
        if actual_value is not None:
            stat['actual_action_labels'][json.dumps(actual_value, ensure_ascii=False, sort_keys=True) if not isinstance(actual_value, str) else actual_value] += 1
        camera = m.get('camera', {})
        if not isinstance(camera, dict) or not all(finite_number(camera.get(k)) and float(camera[k]).is_integer() for k in ['x', 'y']) or camera.get('zoom') != 1:
            errors['camera'].append({'frame': index, 'shot': sid, 'camera': camera})
        actors = m.get('actors', [])
        stat['frames_with_actors' if actors else 'frames_without_actors'] += 1
        for a in actors:
            who = str(a.get('who', a.get('id', 'UNKNOWN')))
            key = sid + ':' + who
            stat['actor_frames'] += 1
            action = str(a.get('action', 'UNREPORTED'))
            stat['actor_action_labels'][who + ':' + action] += 1
            state_fields = ['who', 'root', 'world_root', 'hands', 'feet', 'pose_id', 'head_offset', 'body_offset', 'secondary', 'action', 'view', 'orientation']
            signature = {k: a[k] for k in state_fields if k in a}
            stat['actor_state_signatures'].add(hashlib.sha256(json.dumps(signature, sort_keys=True).encode()).hexdigest())
            if not vector(a.get('root')):
                add_count(gaps['actors_missing_roots'], key)
            if not vector(a.get('world_root')):
                add_count(gaps['actors_missing_world_roots'], key)
            prior = previous_actors.get(who)
            consecutive = prior is not None and prior[0] == index - 1 and prior[1] == sid
            if consecutive and vector(a.get('world_root')) and vector(prior[2].get('world_root')):
                delta = math.dist(a['world_root'], prior[2]['world_root'])
                root_deltas.append(delta)
                roots_measured += 1
                stat['measured_root_pairs'] += 1
                medium = a.get('asset_type') == 'independently_authored_medium' or prior[2].get('asset_type') == 'independently_authored_medium'
                threshold = 10 if medium else 5
                if delta > threshold:
                    errors['noncut_root_jumps'].append({'frame': index, 'shot': sid, 'who': who, 'distance_px': delta, 'threshold_px': threshold, 'from_action': prior[2].get('action'), 'to_action': a.get('action'), 'from': prior[2]['world_root'], 'to': a['world_root']})
            feet = a.get('feet')
            if not isinstance(feet, dict) or not feet:
                add_count(gaps['actor_frames_no_feet'], key)
            else:
                for foot, point in feet.items():
                    if not isinstance(point, dict) or not vector(point.get('world_point')) or not isinstance(point.get('contact'), bool):
                        add_count(gaps['foot_entries_missing_world_or_contact'], key + ':' + foot)
                        continue
                    prev_foot = prior[2].get('feet', {}).get(foot, {}) if consecutive else {}
                    if point['contact'] and prev_foot.get('contact') is True and vector(prev_foot.get('world_point')):
                        delta = math.dist(point['world_point'], prev_foot['world_point'])
                        foot_deltas.append(delta)
                        feet_measured += 1
                        stat['measured_contact_pairs'] += 1
                        if delta >= 1:
                            errors['foot_contact_slips'].append({'frame': index, 'shot': sid, 'who': who, 'anatomical_foot': foot, 'distance_px': delta, 'from': prev_foot['world_point'], 'to': point['world_point'], 'from_action': prior[2].get('action'), 'to_action': a.get('action')})
            targets = a.get('hand_target_errors')
            if not isinstance(targets, dict) or not targets:
                add_count(gaps['actor_frames_no_hand_error_field'], key)
            else:
                for hand, value in targets.items():
                    if finite_number(value):
                        target_errors.append(abs(value))
                        hands_measured += 1
                        stat['measured_hand_targets'] += 1
                    if not finite_number(value) or abs(value) > 1e-9:
                        errors['hand_target_errors'].append({'frame': index, 'shot': sid, 'who': who, 'hand': hand, 'error_px': value})
            previous_actors[who] = (index, sid, a)

        image = base = None
        try:
            with Image.open(resolve(natives[index])) as source:
                image = source.convert('RGB')
            if image.size != (384, 216):
                errors['native_size'].append({'frame': index, 'size': list(image.size)})
                image = None
        except Exception as error:
            errors['native_load'].append({'frame': index, 'error': f'{type(error).__name__}: {error}'})
        try:
            with Image.open(resolve(bases[index])) as source:
                base = source.convert('RGB')
            if base.size != (384, 216):
                errors['base_size'].append({'frame': index, 'size': list(base.size)})
                base = None
        except Exception as error:
            errors['base_load'].append({'frame': index, 'error': f'{type(error).__name__}: {error}'})
        if base is not None:
            stat['base_hashes'].add(hashlib.sha256(base.tobytes()).hexdigest())
        if image is None:
            continue
        array = np.asarray(image)
        raw_hash = hashlib.sha256(image.tobytes()).hexdigest()
        stat['native_hashes'].add(raw_hash)
        if m.get('native_sha256') != raw_hash:
            errors['metadata_native_hash'].append({'frame': index, 'recorded': m.get('native_sha256'), 'actual': raw_hash})
        packed = (array[:, :, 0].astype(np.uint32) << 16) | (array[:, :, 1].astype(np.uint32) << 8) | array[:, :, 2]
        bad = ~lookup[packed]
        if np.any(bad):
            bad_colors = np.unique(packed[bad])
            errors['palette'].append({'frame': index, 'pixel_count': int(bad.sum()), 'colors': [f'#{int(c):06x}' for c in bad_colors[:100]], 'unique_invalid_colors': len(bad_colors)})
        if previous_rgb_hash != raw_hash:
            if index - run_start > 30:
                repeated_runs.append({'start_frame': run_start, 'end_frame': index - 1, 'length': index - run_start, 'seconds': (index - run_start) / FPS})
            max_run = max(max_run, index - run_start)
            run_start = index
        previous_rgb_hash = raw_hash
        if index in [0, EXPECTED_FRAMES - 1]:
            values = array.max(axis=2).astype(float) / 255
            first_last[str(index)] = {'exact_rgb_black': bool(np.all(array == 0)), 'mean_v': float(values.mean()), 'v_below_008_fraction': float((values <= .08).mean()), 'near_black': bool(values.mean() <= .02 and (values <= .08).mean() >= .98)}
        if index % 15 == 0:
            color_rows.append(color_row(image, index))

        sub = m.get('subtitle', {})
        visible = bool(sub.get('visible'))
        if visible:
            visible_caption_frames += 1
            placements.add(str(sub.get('placement', 'MISSING')))
        if base is not None:
            if visible and engine is None:
                gaps['visible_caption_frames_missing_measurements'].append(index)
            else:
                try:
                    layer, mask = caption_mask(engine, timing, m)
                    expected = base.copy()
                    if layer is not None:
                        expected.paste(layer, (0, 0), layer)
                    if expected.tobytes() != image.tobytes():
                        errors['caption_image_mismatch'].append({'frame': index, 'shot': sid, 'visible': visible, 'different_pixels': int(np.any(np.asarray(expected) != array, axis=2).sum())})
                    if visible:
                        masks_measured += 1
                        faces, face_union, malformed_face = boxes_collision(mask, m.get('face_boxes', []))
                        critical, critical_union, malformed_critical = boxes_collision(mask, m.get('critical_boxes', []))
                        if malformed_face or malformed_critical:
                            errors['malformed_boxes'].append({'frame': index, 'face_boxes': malformed_face, 'critical_boxes': malformed_critical})
                        if faces != sub.get('face_overlap_pixels') or critical != sub.get('critical_overlap_pixels'):
                            errors['caption_metadata_counts'].append({'frame': index, 'shot': sid, 'measured_face_sum': faces, 'recorded_face_sum': sub.get('face_overlap_pixels'), 'measured_critical_sum': critical, 'recorded_critical_sum': sub.get('critical_overlap_pixels')})
                        if face_union:
                            errors['face_collision'].append({'frame': index, 'shot': sid, 'line_id': sub.get('line_id'), 'overlap_pixels_union': face_union, 'per_box_sum': faces})
                        if critical_union:
                            errors['critical_collision'].append({'frame': index, 'shot': sid, 'line_id': sub.get('line_id'), 'overlap_pixels_union': critical_union, 'per_box_sum': critical})
                except Exception as error:
                    errors['caption_mask'].append({'frame': index, 'shot': sid, 'error': f'{type(error).__name__}: {error}'})
                    if visible:
                        gaps['visible_caption_frames_missing_measurements'].append(index)
        elif visible:
            gaps['visible_caption_frames_missing_measurements'].append(index)

    if len(rows) - run_start > 30:
        repeated_runs.append({'start_frame': run_start, 'end_frame': len(rows) - 1, 'length': len(rows) - run_start, 'seconds': (len(rows) - run_start) / FPS})
    max_run = max(max_run, len(rows) - run_start)
    for run in repeated_runs:
        run['shot_ids'] = sorted({m.get('shot_id', 'UNKNOWN') for m in rows[run['start_frame']:run['end_frame'] + 1]})
        run['disposition'] = 'Review candidate; no automatic claim that a long hold is narratively justified'
    per_shot = []
    for sid, stat in shot_stats.items():
        per_shot.append({'shot_id': sid, **{k: v for k, v in stat.items() if k not in ['native_hashes', 'base_hashes', 'actor_state_signatures']}, 'distinct_final_RGB_frames': len(stat['native_hashes']), 'distinct_base_RGB_frames': len(stat['base_hashes']), 'distinct_reported_actor_states': len(stat['actor_state_signatures']), 'limits': 'RGB variation may be environmental; phase/action labels and actor states are metadata, not independent artistic proof.'})
    n = len(color_rows)
    categories = Counter(x['category'] for x in color_rows)
    warm_pct = 100 * categories['warm'] / n if n else None
    cool_pct = 100 * categories['cool'] / n if n else None
    bright_pct = 100 * sum(x['mean_v'] > .45 for x in color_rows) / n if n else None
    colors_report = {'created_utc': datetime.now(timezone.utc).isoformat(), 'source': 'Actual final native PNG frames, subtitles included; pre-H264', 'method': 'P1 HSV rule on full 384x216 picture; PIL HSV 8-bit. Warm H<=70 or H>=330; cool 150<=H<=300; S weighting where V>0.08; dominant iff share>=0.5 and lead>=0.1. Bright iff full-frame mean V>0.45, not perceptual luminance.', 'sample_rule': 'Exactly index=15*k, 30fps. Transition extra samples excluded from color proportions.', 'sample_count': n, 'expected_sample_count': len(range(0, EXPECTED_FRAMES, 15)), 'warm_dominant_pct': warm_pct, 'cool_dominant_pct': cool_pct, 'mixed_pct': 100 * categories['mixed'] / n if n else None, 'bright_meanV_above045_pct': bright_pct, 'mean_v': sum(x['mean_v'] for x in color_rows) / n if n else None, 'mean_s': sum(x['mean_s'] for x in color_rows) / n if n else None, 'targets': {'warm_pct_min': 30, 'cool_pct_max': 55, 'bright_pct_min': 30}, 'frames': color_rows}
    checks.update({
        'all_global_times_match_30fps': not errors['time'],
        'all_final_native_files_load_384x216': not errors['native_load'] and not errors['native_size'] and len(natives) == EXPECTED_FRAMES,
        'all_base_native_files_load_384x216': not errors['base_load'] and not errors['base_size'] and len(bases) == EXPECTED_FRAMES,
        'all_native_frames_in_approved_palette': not errors['palette'],
        'native_RGB_hashes_match_metadata': not errors['metadata_native_hash'],
        'noncut_measured_roots_within_5_or10px': roots_measured > 0 and not errors['noncut_root_jumps'],
        'measured_same_anatomical_contact_feet_below1px': feet_measured > 0 and not errors['foot_contact_slips'],
        'measured_hand_target_errors_exact': hands_measured > 0 and not errors['hand_target_errors'],
        'camera_integer_xy_zoom1': not errors['camera'],
        'first_last_present_and_not_black': len(first_last) == 2 and all(not x['exact_rgb_black'] and not x['near_black'] for x in first_last.values()),
        'no_unreviewed_exact_RGB_hold_over30frames': not repeated_runs,
        'visible_caption_masks_all_measured': visible_caption_frames > 0 and masks_measured == visible_caption_frames and not errors['caption_mask'] and not gaps['visible_caption_frames_missing_measurements'],
        'caption_reconstruction_matches_actual_PNG': not errors['caption_image_mismatch'],
        'caption_actual_mask_counts_match_metadata': not errors['caption_metadata_counts'],
        'caption_masks_do_not_touch_faces': masks_measured > 0 and not errors['face_collision'],
        'caption_masks_do_not_touch_critical_actions': masks_measured > 0 and not errors['critical_collision'],
        'caption_boxes_well_formed': not errors['malformed_boxes'],
        'caption_placements_at_most3_approved': 0 < len(placements) <= 3 and placements <= {'upper', 'lower', 'side'},
        'all28_planned_shots_present': len(expected_shots) == 28 and set(shot_stats) == set(expected_shots),
        'each_shot_more_than_one_base_RGB_drawing': len(per_shot) == 28 and all(x['distinct_base_RGB_frames'] > 1 for x in per_shot),
        '412_fixed_stride_color_samples': n == len(range(0, EXPECTED_FRAMES, 15)),
        'warm_dominant_share_at_least30pct': warm_pct is not None and warm_pct >= 30,
        'cool_dominant_share_at_most55pct': cool_pct is not None and cool_pct <= 55,
        'bright_share_at_least30pct': bright_pct is not None and bright_pct >= 30,
    })
    report = {'client_date': '2026-11-05', 'created_utc': datetime.now(timezone.utc).isoformat(), 'scope': 'Actual native frame/motion/caption-mask/color measurements for P5, not GATE-3 or artistic approval', 'all_pass': all(checks.values()), 'checks': checks, 'thresholds': {'full_actor_root_noncut_max_px': 5, 'independent_medium_root_noncut_max_px': 10, 'same_anatomical_planted_foot_strictly_below_px': 1, 'hand_target_exact_tolerance_px': 1e-9, 'exact_RGB_long_hold_frames': 30}, 'inputs': [{'path': str(path), 'sha256': sha(path)} for path in [receipt_path, metadata_path, native_index_path, base_index_path, palette_path, ROOT / 'scripts/p5_engine.py', ROOT / 'analysis/word-timing.json']], 'measurement_coverage': {'metadata_frames': len(rows), 'root_consecutive_pairs_measured': roots_measured, 'planted_foot_consecutive_pairs_measured': feet_measured, 'hand_target_values_measured': hands_measured, 'visible_caption_frames': visible_caption_frames, 'reconstructed_visible_caption_masks': masks_measured, 'max_measured_root_delta_px': peak_or_none(root_deltas), 'max_measured_contact_foot_slip_px': peak_or_none(foot_deltas), 'max_measured_hand_target_error_px': peak_or_none(target_errors), 'max_exact_RGB_run_frames': max_run, 'unmeasured_information': gaps, 'missing_data_is_not_zero_error': True}, 'caption': {'placements_used': sorted(placements), 'mask_source': 'Reconstructed native caption alpha including glyph edges/shadow/ornaments and binary reveal; verifies composited pixel identity against actual final vs base PNG', 'mask_engine_error': mask_engine_error, 'face_overlap_pixels_union_all_violating_frames': sum(x['overlap_pixels_union'] for x in errors['face_collision']), 'critical_overlap_pixels_union_all_violating_frames': sum(x['overlap_pixels_union'] for x in errors['critical_collision'])}, 'first_last': first_last, 'violations': errors, 'long_exact_RGB_holds': repeated_runs, 'per_shot': per_shot, 'transition_extra_samples': [{'index': i, 'file': natives.get(i), 'included_in_color_proportions': False} for i in sorted(transition_extra_frames)], 'color_summary': {k: v for k, v in colors_report.items() if k != 'frames'}, 'gate3_approved': False, 'limits': ['Missing actor feet or target fields are explicitly unmeasured; measured checks apply only to observed pairs/targets', 'Actor/phase labels do not establish natural movement or narrative readability', 'A detected jump or long hold is reported without asserting an exception is reasonable', 'Palette measured before lossy video encoding; media codec/audio checks are separate']}
    return report, colors_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--current', default='render/p5-r1/current.json')
    args = parser.parse_args()
    current = resolve(args.current)
    if not current.is_file():
        print(json.dumps({'status': 'waiting_for_input', 'all_pass': False, 'reports_written': False, 'reason': 'P5 current receipt does not exist yet'}))
        return 2
    report, colors = check_current(current)
    out = ROOT / 'analysis/p5-review'
    out.mkdir(parents=True, exist_ok=True)
    for name, data in [('motion.json', report), ('color-series.json', colors)]:
        (out / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', 'utf-8')
    print(json.dumps({'all_pass': report['all_pass'], 'checks': len(report['checks']), 'failed': [k for k, value in report['checks'].items() if not value], 'frames_checked': report['measurement_coverage']['metadata_frames'], 'root_jump_findings': len(report['violations']['noncut_root_jumps']), 'foot_slip_findings': len(report['violations']['foot_contact_slips']), 'caption_collision_frames': len(report['violations']['face_collision']) + len(report['violations']['critical_collision']), 'fixed_color_samples': colors['sample_count'], 'warm_pct': colors['warm_dominant_pct'], 'cool_pct': colors['cool_dominant_pct'], 'bright_pct': colors['bright_meanV_above045_pct']}, ensure_ascii=False))
    return 0 if report['all_pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
