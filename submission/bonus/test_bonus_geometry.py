"""Unit tests for Bonus A — Geometry Auto-QC (valid, edge, and seeded-invalid cases)."""
from __future__ import annotations

import math
from pathlib import Path

from dms_lab.config import load_config
from dms_lab.student_extensions.protocol import Extension, ExtensionContext
from submission.bonus.ext_geometry import EXTENSION

CFG = load_config()


def _base_face_points() -> dict[int, tuple[float, float]]:
    """Return a clean, anatomically valid 50-point face (IOD ~= 120 px)."""
    pts: dict[int, tuple[float, float]] = {
        # longmaytrai (0..4): left -> right
        0: (240.0, 206.0), 1: (254.0, 200.0), 2: (269.0, 199.0), 3: (285.0, 201.0), 4: (299.0, 206.0),
        # longmayphai (5..9): left -> right
        5: (342.0, 206.0), 6: (356.0, 201.0), 7: (372.0, 199.0), 8: (387.0, 201.0), 9: (401.0, 206.0),
        # songmui (10..13): top -> bottom
        10: (320.0, 235.0), 11: (320.0, 253.0), 12: (320.0, 269.0), 13: (320.0, 286.0),
        # mattrai (14..21): 14 outer, 15-17 upper, 18 inner, 19-21 lower
        14: (256.0, 238.0), 15: (265.0, 231.0), 16: (275.0, 230.0), 17: (286.0, 232.0),
        18: (294.0, 238.0), 19: (286.0, 243.0), 20: (275.0, 245.0), 21: (265.0, 243.0),
        # matphai (22..29): 22 inner, 23-25 upper, 26 outer, 27-29 lower
        22: (347.0, 238.0), 23: (356.0, 232.0), 24: (367.0, 230.0), 25: (377.0, 231.0),
        26: (386.0, 238.0), 27: (377.0, 243.0), 28: (367.0, 245.0), 29: (356.0, 243.0),
        # moingoai (30..41): 30 left corner, 31-35 upper, 36 right corner, 37-41 lower
        30: (284.0, 325.0), 31: (296.0, 317.0), 32: (308.0, 313.0), 33: (320.0, 315.0),
        34: (332.0, 313.0), 35: (344.0, 317.0), 36: (356.0, 325.0), 37: (344.0, 336.0),
        38: (332.0, 342.0), 39: (320.0, 344.0), 40: (308.0, 342.0), 41: (296.0, 336.0),
        # moitrong (42..49): strictly inside moingoai
        42: (294.0, 325.0), 43: (307.0, 321.0), 44: (320.0, 320.0), 45: (333.0, 321.0),
        46: (346.0, 325.0), 47: (333.0, 331.0), 48: (320.0, 333.0), 49: (307.0, 331.0),
    }
    return pts


def _pid_to_skeleton(pid: int) -> str:
    for name, spec in CFG.skeletons.items():
        if pid in spec.ids:
            return name
    raise KeyError(pid)


def _make_ctx(
    pts: dict[int, tuple[float, float] | None],
    *,
    outside_ids: set[int] | None = None,
    clip_id: str = "g01-c3",
    frame: int = 10,
) -> ExtensionContext:
    outside_ids = outside_ids or set()
    rows = []
    for pid in range(50):
        skel = _pid_to_skeleton(pid)
        if pid in outside_ids or pts.get(pid) is None:
            rows.append({
                "clip_id": clip_id, "source_frame": str(frame), "face_uid": f"{clip_id}-drv",
                "role": "driver", "group_id": "1", "skeleton": skel, "point_id": str(pid),
                "x": "", "y": "", "visibility": "outside", "visibility_reason": "mask",
                "image_name": f"{clip_id}_f{frame:05d}.png", "task_id": "68",
            })
        else:
            x, y = pts[pid]  # type: ignore[misc]
            rows.append({
                "clip_id": clip_id, "source_frame": str(frame), "face_uid": f"{clip_id}-drv",
                "role": "driver", "group_id": "1", "skeleton": skel, "point_id": str(pid),
                "x": f"{x:.2f}", "y": f"{y:.2f}", "visibility": "visible", "visibility_reason": "none",
                "image_name": f"{clip_id}_f{frame:05d}.png", "task_id": "68",
            })
    return ExtensionContext(Path("."), CFG, [], rows, [], [])


def test_extension_protocol():
    assert isinstance(EXTENSION, Extension)
    assert all(r.startswith("X_") for r in EXTENSION.rule_ids)


def test_clean_face_zero_flags():
    ctx = _make_ctx(_base_face_points())
    assert EXTENSION.run(ctx) == []


def test_t06_closed_eye_and_closed_lips_no_false_positive():
    """T06: Upper/lower eyelid and upper/lower lip coinciding MUST NOT flag."""
    pts = _base_face_points()
    # Close left eye: lower lid coincides with upper lid along y=238
    for pid in (15, 16, 17, 19, 20, 21):
        pts[pid] = (pts[pid][0], 238.0)
    # Close lips completely: outer and inner lips collapse onto y=325
    for pid in range(30, 50):
        pts[pid] = (pts[pid][0], 325.0)
    issues = EXTENSION.run(_make_ctx(pts))
    assert issues == []


def test_t07_swapped_eye_ids_flags_crossing():
    """T07: Swapping upper/lower eye IDs (15 <-> 21) must trigger X_GEOM_CROSSING."""
    pts = _base_face_points()
    pts[15], pts[21] = pts[21], pts[15]
    issues = EXTENSION.run(_make_ctx(pts))
    rules = [i.rule_id for i in issues]
    assert "X_GEOM_CROSSING" in rules
    assert any(i.field == "mattrai" for i in issues)


def test_t08_inner_lip_outside_outer_lip_flags():
    """T08: Inner lip point pulled outside outer lip must trigger X_GEOM_INNER_OUTSIDE_OUTER."""
    pts = _base_face_points()
    pts[44] = (320.0, 300.0)  # clearly above outer upper lip (y=315)
    issues = EXTENSION.run(_make_ctx(pts))
    rules = [i.rule_id for i in issues]
    assert "X_GEOM_INNER_OUTSIDE_OUTER" in rules
    assert any(i.point_id == 44 for i in issues)


def test_open_chain_order_inversion_flags():
    """Swapped eyebrow IDs and reversed nose bridge trigger X_GEOM_OPEN_CHAIN_ORDER."""
    pts = _base_face_points()
    pts[1], pts[3] = pts[3], pts[1]  # swap on longmaytrai
    pts[10], pts[13] = pts[13], pts[10]  # swap on songmui
    issues = EXTENSION.run(_make_ctx(pts))
    fields = {i.field for i in issues if i.rule_id == "X_GEOM_OPEN_CHAIN_ORDER"}
    assert "longmaytrai" in fields
    assert "songmui" in fields


def test_scale_invariance_tiny_and_large_faces():
    """Normalized thresholds behave identically at 0.25x and 3.0x face scales."""
    for factor in (0.25, 3.0):
        clean = {k: (v[0] * factor, v[1] * factor) for k, v in _base_face_points().items()}
        assert EXTENSION.run(_make_ctx(clean)) == []

        bad = dict(clean)
        bad[44] = (320.0 * factor, 300.0 * factor)
        issues = EXTENSION.run(_make_ctx(bad))
        assert any(i.rule_id == "X_GEOM_INNER_OUTSIDE_OUTER" for i in issues)


def test_rotated_head_valid_no_false_positive():
    """Valid face tilted by 25 degrees should not trigger open-chain or crossing flags."""
    angle = math.radians(25.0)
    ca, sa = math.cos(angle), math.sin(angle)
    cx, cy = 320.0, 260.0
    pts = {}
    for k, (x, y) in _base_face_points().items():
        dx, dy = x - cx, y - cy
        pts[k] = (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
    assert EXTENSION.run(_make_ctx(pts)) == []


def test_outside_points_ignored_safely():
    """Clusters marked outside (e.g. lips under mask) must not crash or false-positive."""
    pts = _base_face_points()
    outside = set(range(30, 50))
    assert EXTENSION.run(_make_ctx(pts, outside_ids=outside)) == []
