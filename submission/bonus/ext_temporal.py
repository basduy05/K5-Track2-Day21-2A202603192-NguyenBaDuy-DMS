"""Bonus B — Temporal Auto-QC extension (read-only) for Day 21 DMS Lab.

Detects temporal anomalies in normalized `states.csv` that complement the 24 baseline QC rules:
  - X_TEMP_FLICKER: isolated 1-2 frame state spikes (A -> B -> A) on head/gaze/mouth (and 1-frame spikes on eye).
  - X_TEMP_NEAR_THRESHOLD: evidence runs at the exact threshold boundary (e.g. 15/16 frames for eyes_closed,
    29/30 frames for yawn/phone) where off-by-one `end+1` mistakes are most likely.
  - X_TEMP_EVENT_SPLIT: two same-type event=true runs separated by a tiny 1-3 frame gap (possible keyframe split).
  - X_TEMP_STATE_EVENT_DRIFT: boundary offset (1-3 frames) between an evidence run and its matching event=true run.

Usage:
    python -m dms_lab.student_extensions.run --module submission.bonus.ext_temporal --input work/after --out reports/x_temporal
"""
from __future__ import annotations

from collections import defaultdict

from dms_lab.events import UNOBSERVABLE, evidence_runs, runs
from dms_lab.report import Issue
from dms_lab.schema import event_defs
from dms_lab.student_extensions.protocol import ExtensionContext
from dms_lab.timeutil import min_frames, n_frames

# Fields checked for isolated temporal flickers and max spike length per field.
# Eye blinks naturally last 3-6 frames at 30 fps (and fast blinks can be 2 frames),
# so eye only flags 1-frame spikes to minimize false positives.
FLICKER_MAX_LEN: dict[str, int] = {
    "eye": 1,
    "mouth": 2,
    "head": 2,
    "gaze": 2,
}
MIN_CONTEXT_RUN = 3
MAX_SPLIT_GAP = 3
MAX_DRIFT_FRAMES = 3


def _src_frame(row: dict) -> int:
    sf = row.get("source_frame", "")
    return int(sf) if sf != "" else int(row["task_frame"])


def _group_by_track(states: list[dict]) -> dict[tuple[str, str], list[dict]]:
    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in states:
        grouped[(r.get("clip_id", ""), r.get("driver_id", ""))].append(r)
    for rows in grouped.values():
        rows.sort(key=lambda r: int(r["task_frame"]))
    return grouped


def _check_flicker(clip_id: str, driver_id: str, rows: list[dict]) -> list[Issue]:
    issues: list[Issue] = []
    for field, max_spike in FLICKER_MAX_LEN.items():
        # Compress consecutive identical values into (value, start_idx, end_idx)
        segs: list[tuple[str, int, int]] = []
        for idx, r in enumerate(rows):
            if r.get("visible_track", "true") == "false":
                val = "__OUTSIDE__"
            else:
                val = r.get(field, "unknown")
            if segs and segs[-1][0] == val:
                segs[-1] = (val, segs[-1][1], idx)
            else:
                segs.append((val, idx, idx))

        for k in range(1, len(segs) - 1):
            prev_val, ps, pe = segs[k - 1]
            cur_val, cs, ce = segs[k]
            next_val, ns, ne = segs[k + 1]
            if cur_val in UNOBSERVABLE or cur_val == "__OUTSIDE__":
                continue
            if prev_val in UNOBSERVABLE or prev_val == "__OUTSIDE__":
                continue
            if prev_val != next_val or cur_val == prev_val:
                continue
            spike_len = ce - cs + 1
            if spike_len <= max_spike and (pe - ps + 1) >= MIN_CONTEXT_RUN and (ne - ns + 1) >= MIN_CONTEXT_RUN:
                issues.append(
                    Issue(
                        rule_id="X_TEMP_FLICKER",
                        severity="review",
                        clip_id=clip_id,
                        source_frame_start=_src_frame(rows[cs]),
                        source_frame_end=_src_frame(rows[ce]),
                        face_uid=driver_id,
                        field=field,
                        observed=f"{prev_val}->{cur_val}({spike_len}f)->{next_val}",
                        expected=f"stable {prev_val} or verified >= {max_spike + 1}f transition",
                        evidence_ref=f"clip={clip_id} task_frames={rows[cs]['task_frame']}..{rows[ce]['task_frame']}",
                    )
                )
    return issues


def _check_near_threshold(
    clip_id: str, driver_id: str, rows: list[dict], ev_defs: dict, fps_num: int, fps_den: int
) -> list[Issue]:
    issues: list[Issue] = []
    last_idx = len(rows) - 1
    obs_states = [r if r.get("visible_track", "true") != "false" else None for r in rows]

    for ev_name, edef in ev_defs.items():
        ev_field = edef["evidence"]["field"]
        ev_val = edef["evidence"]["value"]
        rule = edef["rule"]
        thresh = min_frames(rule, fps_num, fps_den)
        attr = edef["attribute"]

        for s, e in evidence_runs(obs_states, ev_field, ev_val):
            # Boundary-touching runs are handled as partial_event
            if s == 0 or e == last_idx:
                continue
            length = n_frames(s, e)
            if thresh - 1 <= length <= thresh:
                ev_vals = {rows[i].get(attr, "unknown") for i in range(s, e + 1)}
                issues.append(
                    Issue(
                        rule_id="X_TEMP_NEAR_THRESHOLD",
                        severity="review",
                        clip_id=clip_id,
                        source_frame_start=_src_frame(rows[s]),
                        source_frame_end=_src_frame(rows[e]),
                        face_uid=driver_id,
                        field=attr,
                        observed=f"{ev_field}={ev_val} for {length}f ({attr}={sorted(ev_vals)})",
                        expected=f"verify exact boundary (threshold={thresh}f for {ev_name}, end+1 rule)",
                        evidence_ref=f"clip={clip_id} task_frames={rows[s]['task_frame']}..{rows[e]['task_frame']}",
                    )
                )
    return issues


def _check_event_split_and_drift(
    clip_id: str, driver_id: str, rows: list[dict], ev_defs: dict
) -> list[Issue]:
    issues: list[Issue] = []
    obs_states = [r if r.get("visible_track", "true") != "false" else None for r in rows]

    for ev_name, edef in ev_defs.items():
        attr = edef["attribute"]
        ev_field = edef["evidence"]["field"]
        ev_val = edef["evidence"]["value"]
        attr_vals = [
            r.get(attr, "unknown") if r.get("visible_track", "true") != "false" else None
            for r in rows
        ]
        true_runs = runs(attr_vals, lambda v: v == "true")

        # 1. Micro-gap split detection between consecutive true runs
        for i in range(len(true_runs) - 1):
            s1, e1 = true_runs[i]
            s2, e2 = true_runs[i + 1]
            gap = s2 - e1 - 1
            if 1 <= gap <= MAX_SPLIT_GAP:
                gap_states = [attr_vals[g] or "outside" for g in range(e1 + 1, s2)]
                issues.append(
                    Issue(
                        rule_id="X_TEMP_EVENT_SPLIT",
                        severity="review",
                        clip_id=clip_id,
                        source_frame_start=_src_frame(rows[e1 + 1]),
                        source_frame_end=_src_frame(rows[s2 - 1]),
                        face_uid=driver_id,
                        field=attr,
                        observed=f"{gap}f gap ({gap_states}) between [{rows[s1]['task_frame']}..{rows[e1]['task_frame']}] and [{rows[s2]['task_frame']}..{rows[e2]['task_frame']}]",
                        expected=f"verify whether {ev_name} was accidentally split by a missing keyframe",
                        evidence_ref=f"clip={clip_id} gap_frames={rows[e1 + 1]['task_frame']}..{rows[s2 - 1]['task_frame']}",
                    )
                )

        # 2. Boundary drift between evidence run and event=true run
        ev_runs = evidence_runs(obs_states, ev_field, ev_val)
        for es, ee in true_runs:
            overlapping = [(vs, ve) for vs, ve in ev_runs if vs <= ee and ve >= es]
            if len(overlapping) != 1:
                continue
            vs, ve = overlapping[0]
            start_diff = es - vs
            end_diff = ee - ve
            if (start_diff != 0 or end_diff != 0) and abs(start_diff) <= MAX_DRIFT_FRAMES and abs(end_diff) <= MAX_DRIFT_FRAMES:
                issues.append(
                    Issue(
                        rule_id="X_TEMP_STATE_EVENT_DRIFT",
                        severity="review",
                        clip_id=clip_id,
                        source_frame_start=_src_frame(rows[min(es, vs)]),
                        source_frame_end=_src_frame(rows[max(ee, ve)]),
                        face_uid=driver_id,
                        field=attr,
                        observed=f"event=[{rows[es]['task_frame']}..{rows[ee]['task_frame']}] vs evidence=[{rows[vs]['task_frame']}..{rows[ve]['task_frame']}] (d_start={start_diff:+d}, d_end={end_diff:+d})",
                        expected="event=true boundaries should align with evidence run (false at end+1)",
                        evidence_ref=f"clip={clip_id} event={ev_name}",
                    )
                )
    return issues


class TemporalAutoQCExtension:
    name = "temporal_auto_qc"
    rule_ids = (
        "X_TEMP_FLICKER",
        "X_TEMP_NEAR_THRESHOLD",
        "X_TEMP_EVENT_SPLIT",
        "X_TEMP_STATE_EVENT_DRIFT",
    )

    def run(self, ctx: ExtensionContext) -> list[Issue]:
        if not ctx.states:
            return []
        fps_num = int(ctx.cfg.fps_num)
        fps_den = int(ctx.cfg.fps_den)
        ev_defs = event_defs(ctx.cfg)

        issues: list[Issue] = []
        for (clip_id, driver_id), rows in _group_by_track(ctx.states).items():
            issues.extend(_check_flicker(clip_id, driver_id, rows))
            issues.extend(_check_near_threshold(clip_id, driver_id, rows, ev_defs, fps_num, fps_den))
            issues.extend(_check_event_split_and_drift(clip_id, driver_id, rows, ev_defs))
        return issues


EXTENSION = TemporalAutoQCExtension()
