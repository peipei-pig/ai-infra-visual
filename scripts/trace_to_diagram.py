#!/usr/bin/env python3
"""Convert validated ai-infra-read events to ai-infra-visual timeline JSON.

Only explicit resource / ordering invariants are checked. This is NOT a pipeline
simulator, source-code verifier, or profiler importer. Python 3.9+ stdlib.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READ_SCRIPTS = ROOT / 'subskills' / 'ai-infra-read' / 'scripts'
sys.path.insert(0, str(READ_SCRIPTS))
from check_trace import validate  # noqa: E402  -- bundled validator


class BridgeError(ValueError):
    pass


def event_kind(op: str) -> str:
    op = op.strip().lower()
    if op in ('f', 'fwd', 'forward'):
        return 'forward'
    if op in ('b', 'bwd', 'backward'):
        return 'backward'
    if op in ('p2p', 'send', 'recv', 'transfer', 'kv-transfer',
              'rdma', 'allreduce', 'all-reduce', 'alltoall', 'all-to-all'):
        return 'comm'
    return 'compute'


def convert(trace: dict, *, figure_id: str = 'fig-execution',
            question: str = '事件在各资源上如何安排与依赖？',
            caption: str = '根据显式事件表绘制的资源时间线',
            evidence: str = '输入事件表；未单独验证真实 GPU 执行',
            unit: str = '抽象时间单位（未标定为实测毫秒）') -> dict:
    problems = validate(trace)
    if problems:
        raise BridgeError('invalid trace:\n  - ' + '\n  - '.join(problems))
    if not re.fullmatch(r'[a-z][a-z0-9-]*', figure_id):
        raise BridgeError('figure id must match [a-z][a-z0-9-]*')
    if not all(isinstance(s, str) and s.strip() for s in (question, caption, evidence, unit)):
        raise BridgeError('question, caption, evidence and unit must be nonempty strings')

    events = trace['events']
    # Normalize to zero to comply with renderer's nonnegative start contract.
    zero = min(float(ev['start']) for ev in events)
    lanes = list(dict.fromkeys(ev['resource'] for ev in events))
    output_events = []
    deps = []
    for ev in events:
        op = str(ev['op'])
        obj = str(ev['object'])
        output_events.append({
            'id': ev['id'],
            'lane': ev['resource'],
            'label': f'{op} · {obj}',
            'start': float(ev['start']) - zero,
            'duration': float(ev['end']) - float(ev['start']),
            'kind': event_kind(op),
        })
        for before in ev.get('depends_on', []):
            deps.append({'from': before, 'to': ev['id']})
    used_evidence = [evidence]
    if zero != 0:
        used_evidence.append(f'展示时间已整体平移 {-zero:g} 个原始时间单位')
    return {
        'title': 'AI Infra Execution Timeline',
        'figures': [{
            'id': figure_id,
            'type': 'timeline',
            'question': question,
            'caption': caption,
            'evidence': used_evidence,
            'unit': unit,
            'lanes': lanes,
            'events': output_events,
            'dependencies': deps,
        }],
    }


def main() -> int:
    p = argparse.ArgumentParser(description='ai-infra-read trace -> ai-infra-visual Timeline JSON')
    p.add_argument('trace', type=Path, help='ai-infra-read JSON with events array')
    p.add_argument('--out', type=Path, required=True, help='output figure JSON')
    p.add_argument('--id', default='fig-execution', help='figure ID')
    p.add_argument('--question', default='事件在各资源上如何安排与依赖？')
    p.add_argument('--caption', default='根据显式事件表绘制的资源时间线')
    p.add_argument('--evidence', default='输入事件表；未单独验证真实 GPU 执行')
    p.add_argument('--unit', default='抽象时间单位（未标定为实测毫秒）')
    args = p.parse_args()
    try:
        if args.trace.resolve() == args.out.resolve():
            raise BridgeError('refusing to overwrite source trace')
        data = json.loads(args.trace.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise BridgeError('trace root must be a JSON object')
        result = convert(data, figure_id=args.id, question=args.question,
                         caption=args.caption, evidence=args.evidence, unit=args.unit)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        print(f'PASS: {len(data["events"])} trace events -> {args.out} (not a semantic/GPU verification)')
        return 0
    except (OSError, json.JSONDecodeError, BridgeError, KeyError, TypeError, ValueError) as ex:
        print('ERROR:', ex, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
