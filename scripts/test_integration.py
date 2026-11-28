#!/usr/bin/env python3
"""Self-tests for bundled reading skill and the event->diagram interoperability."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READ = ROOT / 'subskills' / 'ai-infra-read'
sys.path.insert(0, str(ROOT / 'scripts'))
from trace_to_diagram import BridgeError, convert  # noqa: E402
from render import validate  # noqa: E402


def run(args, cwd=None):
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True)
    if result.returncode:
        raise AssertionError(f'command failed: {args}\n{result.stdout}\n{result.stderr}')
    return result


def skill_name(path: Path) -> str:
    text = (path / 'SKILL.md').read_text(encoding='utf-8')
    m = re.search(r'^name:\s*(\S+)\s*$', text, re.MULTILINE)
    assert m and m.group(1) == path.name, f'skill name / dirname mismatch: {path}'
    return m.group(1)


def main() -> None:
    assert skill_name(ROOT) == 'ai-infra-visual'
    assert skill_name(READ) == 'ai-infra-read'
    run([sys.executable, str(READ / 'scripts/audit_skill.py')])
    run([sys.executable, str(READ / 'scripts/test_validators.py')])
    run([sys.executable, str(READ / 'scripts/check_trace.py'), str(READ / 'examples/small-trace.json')])
    run([sys.executable, str(READ / 'scripts/audit_html.py'), str(READ / 'examples/pipeline-schedules-v1.6.html')])
    run([sys.executable, str(ROOT / 'scripts/check_backends.py')])  # optional = missing is fine
    registry = json.loads((ROOT / 'third_party/skills/registry.json').read_text(encoding='utf-8'))
    assert len(registry['skills']) == 5
    trace = json.loads((READ / 'examples/small-trace.json').read_text(encoding='utf-8'))
    result = convert(trace)
    validate(result['figures'])
    assert len(result['figures'][0]['events']) == 8
    assert len(result['figures'][0]['dependencies']) >= 1
    assert '未单独验证真实 GPU' in result['figures'][0]['evidence'][0]

    bad = json.loads(json.dumps(trace))
    bad['events'][1]['start'] = 0.5  # same resource overlap
    try:
        convert(bad)
    except BridgeError as ex:
        assert 'overlap' in str(ex)
    else:
        raise AssertionError('overlapping resource events were accepted')

    shifted = json.loads(json.dumps(trace))
    for event in shifted['events']:
        event['start'] -= 5
        event['end'] -= 5
    normalized = convert(shifted)
    validate(normalized['figures'])
    assert normalized['figures'][0]['events'][0]['start'] == 0
    assert len(normalized['figures'][0]['evidence']) == 2

    with tempfile.TemporaryDirectory() as temp:
        t = Path(temp)
        source = t / 'converted.json'
        run([sys.executable, str(ROOT / 'scripts/trace_to_diagram.py'),
             str(READ / 'examples/small-trace.json'), '--out', str(source)])
        output = t / 'svg'
        run([sys.executable, str(ROOT / 'scripts/render.py'), str(source), '--out', str(output)])
        assert (output / 'fig-execution.svg').read_text(encoding='utf-8').startswith('<svg')
        assert '<html' in (output / 'index.html').read_text(encoding='utf-8')
        assert 'F · m0' in (output / 'fig-execution.svg').read_text(encoding='utf-8')
        svg = (output / 'fig-execution.svg').read_text(encoding='utf-8')
        assert svg.count('class="dependency"') == len(result['figures'][0]['dependencies'])
        assert svg.count('marker-end="url(#arrow)"') == len(result['figures'][0]['dependencies'])

        # Ensure original HTML remains untouched after inserting diagram anchor.
        template = t / 'article.html'
        template.write_text('<!doctype html><html><h1>Test</h1><!-- ai-infra-visual:fig-execution --></html>', encoding='utf8')
        original = template.read_bytes()
        article_out = t / 'article.visual.html'
        run([sys.executable, str(ROOT / 'scripts/render.py'), str(source), '--out', str(output),
             '--article', str(template), '--article-out', str(article_out)])
        assert template.read_bytes() == original
        assert '<figure' in article_out.read_text(encoding='utf8')

        gallery_collision = t / 'same-dir'
        gallery_collision.mkdir()
        existing_index = gallery_collision / 'index.html'
        existing_index.write_bytes(original)
        command = [sys.executable, str(ROOT / 'scripts/render.py'), str(source),
                   '--out', str(gallery_collision), '--article', str(existing_index),
                   '--article-out', str(gallery_collision / 'published.html')]
        failure = subprocess.run(command, capture_output=True, text=True)
        assert failure.returncode == 2 and 'refusing to overwrite input file' in failure.stderr
        assert list(gallery_collision.iterdir()) == [existing_index]
        assert existing_index.read_bytes() == original

        # Re-rendering from the retained IR should not rewrite that IR.
        gallery_ir = output / 'diagrams.json'
        gallery_input = gallery_ir.read_bytes()
        run([sys.executable, str(ROOT / 'scripts/render.py'), str(gallery_ir), '--out', str(output)])
        assert gallery_ir.read_bytes() == gallery_input
    print('PASS: integrated skill names, validators, event bridge, SVG and HTML integration')


if __name__ == '__main__':
    main()
