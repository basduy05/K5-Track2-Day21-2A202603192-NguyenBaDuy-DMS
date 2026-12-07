"""Unit & seeded-error evaluation tests for Bonus B (Temporal Auto-QC)."""
from __future__ import annotations

from pathlib import Path

from dms_lab.config import load_config
from dms_lab.student_extensions import Extension, ExtensionContext
from submission.bonus.ext_temporal import EXTENSION

CFG = load_config()


def _make_states(n: int = 80, clip_id: str = "g01-c1", driver_id: str = "drv-g01") -> list[dict]:
    rows = []
    for f in range(n):
        rows.append(
            {
                "clip_id": clip_id,
                "driver_id": driver_id,
                "task_frame": str(f),
                "source_frame": str(f),
                "visible_track": "true",
                "eye_left": "open",
                "eye_right": "open",
                "eye": "open",
                "mouth": "closed",
                "head": "front",
                "gaze": "road",
                "review_reason": "none",
                "can_review": "false",
                "yawn_event": "false",
                "eyes_closed_event": "false",
                "phone_event": "false",
            }
        )
    return rows


def _run(states: list[dict]):
    ctx = ExtensionContext(Path("."), CFG, states, [], [], [])
    return EXTENSION.run(ctx)


def test_implements_protocol():
    assert isinstance(EXTENSION, Extension)
    assert all(r.startswith("X_") for r in EXTENSION.rule_ids)


def test_valid_normal_blink_and_clean_events_no_false_positives():
    """Valid 4-frame blink + clean 20-frame eyes_closed event should emit 0 flags."""
    st = _make_states(100)
    # Natural 4-frame blink (frames 10..13): eye=closed, event=false
    for f in range(10, 14):
        st[f]["eye"] = "closed"
    # Clean 20-frame eyes_closed event (frames 40..59, well above 16f threshold)
    for f in range(40, 60):
        st[f]["eye"] = "closed"
        st[f]["eyes_closed_event"] = "true"
    issues = _run(st)
    assert issues == []


def test_valid_partial_event_at_border_not_flagged_as_near_threshold():
    """15-frame eyes_closed touching frame 0 is a valid partial_event, not near-threshold noise."""
    st = _make_states(60)
    for f in range(0, 15):
        st[f]["eye"] = "closed"
        st[f]["eyes_closed_event"] = "true"
        st[f]["review_reason"] = "partial_event"
    issues = _run(st)
    assert not any(i.rule_id == "X_TEMP_NEAR_THRESHOLD" for i in issues)


def test_seeded_flicker_detected():
    """1-frame head jump and 2-frame yawn blip should trigger X_TEMP_FLICKER."""
    st = _make_states(60)
    st[20]["head"] = "left"
    st[40]["mouth"] = "yawn"
    st[41]["mouth"] = "yawn"
    issues = _run(st)
    flickers = [i for i in issues if i.rule_id == "X_TEMP_FLICKER"]
    assert len(flickers) == 2
    assert {i.field for i in flickers} == {"head", "mouth"}


def test_seeded_near_threshold_15_and_16_frames_detected():
    """15-frame and 16-frame eye=closed runs should trigger X_TEMP_NEAR_THRESHOLD."""
    st = _make_states(90)
    # 15 frames (frames 10..24)
    for f in range(10, 25):
        st[f]["eye"] = "closed"
    # 16 frames (frames 50..65)
    for f in range(50, 66):
        st[f]["eye"] = "closed"
        st[f]["eyes_closed_event"] = "true"
    issues = _run(st)
    near = [i for i in issues if i.rule_id == "X_TEMP_NEAR_THRESHOLD"]
    assert len(near) == 2


def test_seeded_event_split_detected():
    """Two eyes_closed_event runs separated by a 2-frame gap should trigger X_TEMP_EVENT_SPLIT."""
    st = _make_states(100)
    for f in range(10, 30):
        st[f]["eye"] = "closed"
        st[f]["eyes_closed_event"] = "true"
    for f in range(32, 52):
        st[f]["eye"] = "closed"
        st[f]["eyes_closed_event"] = "true"
    issues = _run(st)
    splits = [i for i in issues if i.rule_id == "X_TEMP_EVENT_SPLIT"]
    assert len(splits) == 1
    assert splits[0].source_frame_start == 30
    assert splits[0].source_frame_end == 31


def test_seeded_boundary_drift_detected():
    """Off-by-one event end (forgetting end+1 rule) should trigger X_TEMP_STATE_EVENT_DRIFT."""
    st = _make_states(80)
    for f in range(20, 40):
        st[f]["eye"] = "closed"
    # Event stops 1 frame early (20..38 instead of 20..39)
    for f in range(20, 39):
        st[f]["eyes_closed_event"] = "true"
    issues = _run(st)
    drifts = [i for i in issues if i.rule_id == "X_TEMP_STATE_EVENT_DRIFT"]
    assert len(drifts) == 1
    assert "d_end=-1" in drifts[0].observed
