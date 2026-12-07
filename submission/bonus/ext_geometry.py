"""Bonus A — Read-only Geometry Auto-QC checker for 50-point facial landmarks.

Rules emitted (all prefixed with X_GEOM_):
  - X_GEOM_CROSSING: Proper self-intersection of non-adjacent edges inside a
    closed cluster (mattrai, matphai, moingoai, moitrong). Touching endpoints
    and collinear overlaps (e.g. closed eyes or closed lips) are NOT flagged.
  - X_GEOM_INNER_OUTSIDE_OUTER: Inner lip (moitrong, IDs 42-49) point lying
    strictly outside the outer lip polygon (moingoai, IDs 30-41) beyond a
    scale-normalized tolerance.
  - X_GEOM_OPEN_CHAIN_ORDER: Reversed or inverted point ordering along an open
    chain (longmaytrai 0->4, longmayphai 5->9, songmui 10->13), measured along
    the face-aligned canonical axis with a scale-normalized tolerance.

All tolerances are normalized by Inter-Ocular Distance (IOD, p14-p26) or
cluster span so the checker works consistently across small and large faces.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable

from dms_lab.report import Issue
from dms_lab.student_extensions.protocol import ExtensionContext

Point = tuple[float, float]


def _dist(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _cross(o: Point, a: Point, b: Point) -> float:
    """2D cross product (OA x OB)."""
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _point_to_segment_dist(p: Point, a: Point, b: Point) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    seg_len_sq = dx * dx + dy * dy
    if seg_len_sq <= 1e-12:
        return _dist(p, a)
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / seg_len_sq
    t = max(0.0, min(1.0, t))
    proj = (a[0] + t * dx, a[1] + t * dy)
    return _dist(p, proj)


def _proper_segment_intersect(a: Point, b: Point, c: Point, d: Point, eps_perp: float) -> bool:
    """Return True iff segments AB and CD strictly cross in their interiors.

    Touching endpoints, zero-length segments, and collinear/coincident overlaps
    (such as closed eyes or closed lips) return False.
    """
    len_ab = _dist(a, b)
    len_cd = _dist(c, d)
    if len_ab <= eps_perp or len_cd <= eps_perp:
        return False

    # Signed perpendicular distances from C, D to line AB and from A, B to line CD.
    d_c = _cross(a, b, c) / len_ab
    d_d = _cross(a, b, d) / len_ab
    d_a = _cross(c, d, a) / len_cd
    d_b = _cross(c, d, b) / len_cd

    # Strict opposite sides beyond numerical/scale tolerance.
    ab_straddles = (d_c > eps_perp and d_d < -eps_perp) or (d_c < -eps_perp and d_d > eps_perp)
    cd_straddles = (d_a > eps_perp and d_b < -eps_perp) or (d_a < -eps_perp and d_b > eps_perp)
    return ab_straddles and cd_straddles


def _point_in_polygon(p: Point, poly: list[Point]) -> bool:
    """Standard ray-casting point-in-polygon test."""
    n = len(poly)
    if n < 3:
        return False
    inside = False
    px, py = p
    x1, y1 = poly[-1]
    for x2, y2 in poly:
        if (y1 > py) != (y2 > py):
            x_int = x1 + (py - y1) * (x2 - x1) / (y2 - y1)
            if px < x_int:
                inside = not inside
        x1, y1 = x2, y2
    return inside


def _cluster_span(pts: Iterable[Point]) -> float:
    pts_list = list(pts)
    if len(pts_list) < 2:
        return 0.0
    xs = [p[0] for p in pts_list]
    ys = [p[1] for p in pts_list]
    return math.hypot(max(xs) - min(xs), max(ys) - min(ys))


def _face_scale(pts_by_id: dict[int, Point]) -> float:
    """Estimate face scale normalized by IOD (p14-p26), with graceful fallbacks."""
    if 14 in pts_by_id and 26 in pts_by_id:
        iod = _dist(pts_by_id[14], pts_by_id[26])
        if iod > 1e-3:
            return iod
    if 18 in pts_by_id and 22 in pts_by_id:
        inner = _dist(pts_by_id[18], pts_by_id[22])
        if inner > 1e-3:
            return inner * 2.5
    span = _cluster_span(pts_by_id.values())
    return span if span > 1e-3 else 1.0


def _face_axes(pts_by_id: dict[int, Point]) -> tuple[Point, Point]:
    """Return unit (left_to_right, top_to_bottom) axes aligned to the face."""
    if 14 in pts_by_id and 26 in pts_by_id:
        dx = pts_by_id[26][0] - pts_by_id[14][0]
        dy = pts_by_id[26][1] - pts_by_id[14][1]
        norm = math.hypot(dx, dy)
        if norm > 1e-3:
            lr = (dx / norm, dy / norm)
            tb = (-lr[1], lr[0])  # image y points downward: rotate +90 deg
            return lr, tb
    return (1.0, 0.0), (0.0, 1.0)


def _parse_float(val: object) -> float | None:
    if val is None or val == "":
        return None
    try:
        v = float(val)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _parse_int(val: object) -> int | str:
    if val is None or val == "":
        return ""
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return str(val)


class GeometryExtension:
    """Read-only geometry checker implementing student_extensions.Extension."""

    name = "geometry_auto_qc"
    rule_ids = (
        "X_GEOM_CROSSING",
        "X_GEOM_INNER_OUTSIDE_OUTER",
        "X_GEOM_OPEN_CHAIN_ORDER",
    )

    def run(self, ctx: ExtensionContext) -> list[Issue]:
        issues: list[Issue] = []

        # Group observable landmark points by (clip_id, source_frame, face_uid, group_id)
        grouped: dict[tuple[str, int | str, str, str], dict[int, Point]] = defaultdict(dict)
        meta: dict[tuple[str, int | str, str, str], dict[str, str]] = {}

        for row in ctx.landmarks:
            vis = (row.get("visibility") or "").strip().lower()
            if vis not in ("visible", "occluded"):
                continue
            x = _parse_float(row.get("x"))
            y = _parse_float(row.get("y"))
            if x is None or y is None:
                continue
            pid_raw = row.get("point_id")
            try:
                pid = int(pid_raw)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                continue

            clip_id = str(row.get("clip_id") or "")
            frame = _parse_int(row.get("source_frame"))
            face_uid = str(row.get("face_uid") or "")
            group_id = str(row.get("group_id") or "")
            key = (clip_id, frame, face_uid, group_id)
            grouped[key][pid] = (x, y)
            if key not in meta:
                meta[key] = {
                    "image_name": str(row.get("image_name") or ""),
                    "task_id": str(row.get("task_id") or ""),
                }

        for key, pts_by_id in sorted(grouped.items()):
            clip_id, frame, face_uid, group_id = key
            ev_prefix = f"{meta[key]['image_name']} group {group_id}".strip()
            scale = _face_scale(pts_by_id)
            lr_axis, tb_axis = _face_axes(pts_by_id)

            # 1) X_GEOM_CROSSING on closed clusters
            for skel_name, skel_spec in ctx.cfg.skeletons.items():
                if not skel_spec.closed:
                    continue
                ids = list(skel_spec.ids)
                edges: list[tuple[int, int]] = []
                for idx in range(len(ids)):
                    u = ids[idx]
                    v = ids[(idx + 1) % len(ids)]
                    if u in pts_by_id and v in pts_by_id:
                        edges.append((u, v))
                if len(edges) < 4:
                    continue

                cluster_pts = [pts_by_id[i] for i in ids if i in pts_by_id]
                c_span = _cluster_span(cluster_pts)
                eps_perp = max(0.005 * c_span, 0.002 * scale, 1e-4)

                found_pairs: list[tuple[tuple[int, int], tuple[int, int]]] = []
                for i in range(len(edges)):
                    e1 = edges[i]
                    for j in range(i + 1, len(edges)):
                        e2 = edges[j]
                        # Skip adjacent edges that share a vertex
                        if e1[0] in e2 or e1[1] in e2:
                            continue
                        if _proper_segment_intersect(
                            pts_by_id[e1[0]], pts_by_id[e1[1]],
                            pts_by_id[e2[0]], pts_by_id[e2[1]],
                            eps_perp=eps_perp,
                        ):
                            found_pairs.append((e1, e2))

                if found_pairs:
                    pair_desc = "; ".join(
                        f"({a}-{b})x({c}-{d})" for (a, b), (c, d) in found_pairs[:3]
                    )
                    issues.append(
                        Issue(
                            rule_id="X_GEOM_CROSSING",
                            severity="error",
                            clip_id=clip_id,
                            source_frame_start=frame,
                            source_frame_end=frame,
                            face_uid=face_uid,
                            point_id=found_pairs[0][0][0],
                            field=skel_name,
                            observed=f"{len(found_pairs)} crossing edge pair(s): {pair_desc}",
                            expected="simple non-self-intersecting closed contour",
                            evidence_ref=f"{ev_prefix} {skel_name}",
                        )
                    )

            # 2) X_GEOM_INNER_OUTSIDE_OUTER: moitrong (42..49) inside/on moingoai (30..41)
            outer_spec = ctx.cfg.skeletons.get("moingoai")
            inner_spec = ctx.cfg.skeletons.get("moitrong")
            if outer_spec and inner_spec:
                outer_poly = [pts_by_id[i] for i in outer_spec.ids if i in pts_by_id]
                inner_ids = [i for i in inner_spec.ids if i in pts_by_id]
                if len(outer_poly) >= 6 and inner_ids:
                    lip_span = _cluster_span(outer_poly)
                    tol = max(0.02 * lip_span, 0.008 * scale, 1e-3)
                    n_outer = len(outer_poly)
                    for pid in inner_ids:
                        q = pts_by_id[pid]
                        if _point_in_polygon(q, outer_poly):
                            continue
                        d_edge = min(
                            _point_to_segment_dist(q, outer_poly[k], outer_poly[(k + 1) % n_outer])
                            for k in range(n_outer)
                        )
                        if d_edge > tol:
                            ratio = d_edge / max(lip_span, 1e-6)
                            issues.append(
                                Issue(
                                    rule_id="X_GEOM_INNER_OUTSIDE_OUTER",
                                    severity="error",
                                    clip_id=clip_id,
                                    source_frame_start=frame,
                                    source_frame_end=frame,
                                    face_uid=face_uid,
                                    point_id=pid,
                                    field="moitrong",
                                    observed=f"p{pid} outside moingoai by {d_edge:.1f}px ({ratio:.1%} lip_span)",
                                    expected="moitrong point inside or on moingoai contour",
                                    evidence_ref=f"{ev_prefix} moitrong p{pid}",
                                )
                            )

            # 3) X_GEOM_OPEN_CHAIN_ORDER: longmaytrai (0..4), longmayphai (5..9), songmui (10..13)
            open_axes: dict[str, Point] = {
                "longmaytrai": lr_axis,
                "longmayphai": lr_axis,
                "songmui": tb_axis,
            }
            for skel_name, axis in open_axes.items():
                skel_spec = ctx.cfg.skeletons.get(skel_name)
                if not skel_spec:
                    continue
                present = [i for i in skel_spec.ids if i in pts_by_id]
                if len(present) < 2:
                    continue
                c_span = _cluster_span(pts_by_id[i] for i in present)
                tol_back = max(0.05 * c_span, 0.015 * scale, 1e-3)

                inversions: list[str] = []
                for idx in range(len(present) - 1):
                    u, v = present[idx], present[idx + 1]
                    pu, pv = pts_by_id[u], pts_by_id[v]
                    step = (pv[0] - pu[0]) * axis[0] + (pv[1] - pu[1]) * axis[1]
                    if step < -tol_back:
                        inversions.append(f"p{u}->p{v} (step={step:.1f}px)")

                if inversions:
                    issues.append(
                        Issue(
                            rule_id="X_GEOM_OPEN_CHAIN_ORDER",
                            severity="error",
                            clip_id=clip_id,
                            source_frame_start=frame,
                            source_frame_end=frame,
                            face_uid=face_uid,
                            point_id=present[0],
                            field=skel_name,
                            observed=f"order reversal: {', '.join(inversions[:3])}",
                            expected=f"monotonic order along {skel_name} ({skel_spec.ids[0]}->{skel_spec.ids[-1]})",
                            evidence_ref=f"{ev_prefix} {skel_name}",
                        )
                    )

        return issues


EXTENSION = GeometryExtension()
