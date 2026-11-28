#!/usr/bin/env python3
"""Validate an explicit resource/event timeline. Does not prove algorithm semantics.

JSON schema: {"events": [{"id":str,"resource":str,"start":number,
 "end":number,"op":str,"object":str,"depends_on":[event IDs]}],
 "expected_event_count": optional int}

Example: python scripts/check_trace.py examples/small-trace.json
"""
from __future__ import annotations
import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path


def validate(data: dict) -> list[str]:
    errors = []
    events = data.get('events')
    if not isinstance(events, list) or not events:
        return ['events must be a non-empty list']
    ids = {}
    lanes = defaultdict(list)
    for idx, ev in enumerate(events):
        if not isinstance(ev, dict):
            errors.append(f'event {idx}: not an object')
            continue
        eid = ev.get('id')
        resource = ev.get('resource')
        if not isinstance(eid, str) or not eid:
            errors.append(f'event {idx}: missing id')
            continue
        if eid in ids:
            errors.append(f'duplicate event id: {eid}')
        ids[eid] = ev
        if not isinstance(resource, str) or not resource:
            errors.append(f'{eid}: missing resource')
            continue
        start, end = ev.get('start'), ev.get('end')
        if (isinstance(start, bool) or isinstance(end, bool) or
                not isinstance(start, (int, float)) or not isinstance(end, (int, float)) or
                not math.isfinite(start) or not math.isfinite(end) or start >= end):
            errors.append(f'{eid}: invalid start/end interval')
            continue
        lanes[resource].append((start, end, eid))
        if not isinstance(ev.get('depends_on', []), list):
            errors.append(f'{eid}: depends_on must be a list')
        if not ev.get('op') or not ev.get('object'):
            errors.append(f'{eid}: missing op/object')
    for resource, timeline in lanes.items():
        timeline.sort(key=lambda x: (x[0], x[1]))
        for prev, now in zip(timeline, timeline[1:]):
            if now[0] < prev[1] - 1e-9:
                errors.append(f'{resource}: events {prev[2]} and {now[2]} overlap')
    for eid, ev in ids.items():
        deps = ev.get('depends_on', [])
        if not isinstance(deps, list):
            continue
        if len(deps) != len(set(map(str, deps))):
            errors.append(f'{eid}: duplicate dependencies')
        for dep in deps:
            if dep not in ids:
                errors.append(f'{eid}: dependency {dep} not found')
            elif dep == eid:
                errors.append(f'{eid}: self dependency')
            elif isinstance(ev.get('start'), (int, float)) and isinstance(ids[dep].get('end'), (int, float)):
                if ids[dep]['end'] > ev['start'] + 1e-9:
                    errors.append(f'{eid}: starts before dependency {dep} finishes')
    expected = data.get('expected_event_count')
    if expected is not None and len(events) != expected:
        errors.append(f'event count mismatch: {len(events)} != {expected}')
    return errors


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument('trace', type=Path)
    args = p.parse_args()
    try:
        data = json.loads(args.trace.read_text(encoding='utf-8'))
    except Exception as ex:
        print(f'ERROR: cannot parse trace: {ex}')
        return 2
    errors = validate(data)
    if errors:
        for msg in errors:
            print('FAIL:', msg)
        print(f'{len(errors)} issue(s). Not valid as an explicit schedule.')
        return 1
    print(f'PASS: {len(data["events"])} events; dependencies and exclusive resource intervals checked.')
    print('NOTE: implicit F/B semantics, Tensor Layout, and physical resource overlap need separate verification.')
    return 0

if __name__ == '__main__':
    sys.exit(main())
