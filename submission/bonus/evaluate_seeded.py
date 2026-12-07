"""Evaluate the supplied, public toy fixtures. No group gold or images are used.

Run: python -m submission.bonus.evaluate_seeded
Matching unit: (rule_id, field) multiset per toy scenario, not a real-data error.
This is an evaluation harness, not a new checker or annotation generator.
"""
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path

from . import test_bonus_geometry as g
from . import test_bonus_temporal as t


def score(cases):
    rows = []
    totals = Counter(tp=0, fp=0, fn=0, tn_cases=0)
    for name, expected, actual in cases:
        want = Counter(expected)
        got = Counter((i.rule_id, i.field) for i in actual)
        tp = sum((want & got).values())
        fp = sum((got - want).values())
        fn = sum((want - got).values())
        totals.update(tp=tp, fp=fp, fn=fn, tn_cases=int(not want and not got))
        rows.append(dict(case=name, expected=[list(k) for k in want.elements()], predicted=[list(k) for k in got.elements()], tp=tp, fp=fp, fn=fn))
    p = totals['tp'] / (totals['tp'] + totals['fp']) if totals['tp'] + totals['fp'] else None
    r = totals['tp'] / (totals['tp'] + totals['fn']) if totals['tp'] + totals['fn'] else None
    f1 = 2 * p * r / (p + r) if p is not None and r is not None and p + r else None
    return dict(cases=len(rows), **totals, precision=p, recall=r, f1=f1, details=rows)


def geometry_cases():
    cases = []
    def add(name, pts, expected=(), outside=None):
        cases.append((name, expected, g.EXTENSION.run(g._make_ctx(pts, outside_ids=outside))))
    add('clean', g._base_face_points())
    pts = g._base_face_points()
    for pid in (15, 16, 17, 19, 20, 21):
        pts[pid] = (pts[pid][0], 238.0)
    for pid in range(30, 50):
        pts[pid] = (pts[pid][0], 325.0)
    add('closed_eye_and_lips', pts)
    pts = g._base_face_points()
    pts[15], pts[21] = pts[21], pts[15]
    add('swapped_eye', pts, [('X_GEOM_CROSSING', 'mattrai')])
    pts = g._base_face_points()
    pts[44] = (320.0, 300.0)
    add('inner_lip_outside', pts, [('X_GEOM_INNER_OUTSIDE_OUTER', 'moitrong')])
    pts = g._base_face_points()
    pts[1], pts[3] = pts[3], pts[1]
    pts[10], pts[13] = pts[13], pts[10]
    add('reversed_open_chains', pts, [('X_GEOM_OPEN_CHAIN_ORDER', 'longmaytrai'), ('X_GEOM_OPEN_CHAIN_ORDER', 'songmui')])
    for factor in (0.25, 3.0):
        pts = {k:(v[0] * factor, v[1] * factor) for k,v in g._base_face_points().items()}
        add(f'scaled_clean_{factor}', pts)
        bad = deepcopy(pts)
        bad[44] = (320.0 * factor, 300.0 * factor)
        add(f'scaled_bad_{factor}', bad, [('X_GEOM_INNER_OUTSIDE_OUTER', 'moitrong')])
    a = math.radians(25)
    pts = {k:(320 + (x-320)*math.cos(a) - (y-260)*math.sin(a), 260 + (x-320)*math.sin(a) + (y-260)*math.cos(a)) for k,(x,y) in g._base_face_points().items()}
    add('rotated_clean', pts)
    add('outside_lips', g._base_face_points(), outside=set(range(30,50)))
    return cases


def temporal_cases():
    cases = []
    def add(name, rows, expected=()):
        cases.append((name, expected, t._run(rows)))
    rows = t._make_states(100)
    for f in range(10,14): rows[f]['eye'] = 'closed'
    for f in range(40,60): rows[f].update(eye='closed', eyes_closed_event='true')
    add('valid_blink_and_event', rows)
    rows = t._make_states(60)
    for f in range(15): rows[f].update(eye='closed', eyes_closed_event='true', review_reason='partial_event')
    add('valid_partial', rows)
    rows = t._make_states(60)
    rows[20]['head'] = 'left'
    rows[40]['mouth'] = rows[41]['mouth'] = 'yawn'
    add('flicker', rows, [('X_TEMP_FLICKER','head'),('X_TEMP_FLICKER','mouth')])
    rows = t._make_states(90)
    for f in range(10,25): rows[f]['eye'] = 'closed'
    for f in range(50,66): rows[f].update(eye='closed', eyes_closed_event='true')
    add('near_threshold', rows, [('X_TEMP_NEAR_THRESHOLD','eyes_closed_event')] * 2)
    rows = t._make_states(100)
    for start, end in ((10,30),(32,52)):
        for f in range(start,end): rows[f].update(eye='closed', eyes_closed_event='true')
    add('split', rows, [('X_TEMP_EVENT_SPLIT','eyes_closed_event')])
    rows = t._make_states(80)
    for f in range(20,40): rows[f]['eye'] = 'closed'
    for f in range(20,39): rows[f]['eyes_closed_event'] = 'true'
    add('drift', rows, [('X_TEMP_STATE_EVENT_DRIFT','eyes_closed_event')])
    return cases


def main():
    result = dict(scope='public toy fixtures from supplied unit tests only; not group-data precision or recall', matching='(rule_id, field) multiset within each scenario', geometry=score(geometry_cases()), temporal=score(temporal_cases()), group_data_metrics='not_evaluated: no fully adjudicated TP/FP/FN set received')
    out = Path(__file__).parent / 'eval/seeded_metrics.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k:{f:v for f,v in result[k].items() if f!='details'} for k in ('geometry','temporal')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
