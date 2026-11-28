#!/usr/bin/env python3
"""Regression checks for the tiny validators: valid cases plus deliberate failures."""
from pathlib import Path
import json
import tempfile

from check_trace import validate
from audit_html import audit

root = Path(__file__).resolve().parents[1]
data = json.loads((root/'examples/small-trace.json').read_text(encoding='utf-8'))
assert validate(data) == [], 'positive trace must pass'

bad = json.loads(json.dumps(data))
bad['events'][2]['start'] = 0.5  # before input arrived
assert any('dependency' in msg or 'overlap' in msg for msg in validate(bad))

bad = json.loads(json.dumps(data))
bad['events'][1]['start'] = 0.5  # same GPU overlap
assert any('overlap' in msg for msg in validate(bad))

bad = json.loads(json.dumps(data))
bad['events'][3]['id'] = bad['events'][2]['id']
assert any('duplicate event id' in msg for msg in validate(bad))

with tempfile.TemporaryDirectory() as t:
    path = Path(t)/'audit.html'
    path.write_text('<html><h1>Test</h1><p>Test one</p><img src="foo.png"><p><a href="#missing">x</a></p></html>', encoding='utf-8')
    probs, _, _ = audit(path)
    assert any('alt' in issue for issue in probs)
    assert any('anchor' in issue for issue in probs)
    path.write_text('<html><h1>Test</h1><p>Example long text.</p><img src="foo.png" alt="x"><div id="ok"></div><a href="#ok">x</a></html>', encoding='utf-8')
    probs, _, _ = audit(path)
    assert not probs

print('PASS: 7 positive/negative validator assertions; HTML static checks are not semantic proofs.')
