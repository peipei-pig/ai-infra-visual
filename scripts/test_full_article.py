#!/usr/bin/env python3
"""Test the full-article-visual *packaging* contract, not autonomous paper reading."""
from __future__ import annotations
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from assemble_article import AssembleError, assemble


def require_failure(article: Path, manifest: Path, out: Path, text: str):
    try:
        assemble(article, manifest, out)
    except AssembleError as exc:
        assert text in str(exc), (text, str(exc))
    else:
        raise AssertionError(f'expected failure: {text}')


def main():
    skill = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
    read = (ROOT / 'subskills/ai-infra-read/SKILL.md').read_text(encoding='utf-8')
    assert 'full-article-visual' in skill
    assert 'article-draft' in read and 'analysis-only' in read and 'full-article' in read
    assert (ROOT / 'references/FULL_ARTICLE_VISUAL.md').is_file()

    with tempfile.TemporaryDirectory(prefix='aiv-full-') as temp:
        t = Path(temp)
        images = t / 'figures'
        subprocess.run([sys.executable, str(ROOT / 'scripts/render.py'), str(ROOT / 'examples/demo.json'), '--out', str(images)], check=True, capture_output=True, text=True)
        src_figs = json.loads((ROOT / 'examples/demo.json').read_text(encoding='utf8'))['figures']
        manifest = t / 'figure-manifest.json'
        ms = {'figures':[{'id': f['id'], 'path':f'figures/{f["id"]}.svg', 'question':f['question'], 'alt':f['question'], 'caption':f['caption'], 'evidence':f['evidence'], 'provenance':'simulation'} for f in src_figs]}
        manifest.write_text(json.dumps(ms, ensure_ascii=False, indent=2), encoding='utf8')
        draft = t / 'article.draft.html'
        draft.write_text((ROOT / 'examples/article-demo.html').read_text(encoding='utf8'), encoding='utf8')
        original = draft.read_bytes()
        final = t / 'article.visual.html'
        result = subprocess.run([sys.executable, str(ROOT / 'scripts/assemble_article.py'), '--article', str(draft), '--manifest', str(manifest), '--out', str(final)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        content = final.read_text(encoding='utf8')
        assert content.count('class="aiv-figure"') == 3
        assert content.count('data:image/svg+xml;base64,') == 3
        assert '<!-- ai-infra-visual:' not in content
        assert draft.read_bytes() == original
        # Standalone: move the resulting HTML into another empty directory, verify no relative src.
        isolated = t / 'isolated'
        isolated.mkdir()
        shutil.copyfile(final, isolated / 'article.visual.html')
        audit = subprocess.run([sys.executable, str(ROOT / 'subskills/ai-infra-read/scripts/audit_html.py'), str(final)], capture_output=True, text=True)
        assert audit.returncode == 0, audit.stdout + audit.stderr

        dup = draft.read_text(encoding='utf8') + '\n<!-- ai-infra-visual:fig-01 -->'
        draft.write_text(dup, encoding='utf8')
        require_failure(draft, manifest, final, 'duplicate figure anchors')
        draft.write_bytes(original)

        missing = json.loads(manifest.read_text(encoding='utf8'))
        missing['figures'].pop()
        manifest.write_text(json.dumps(missing, ensure_ascii=False), encoding='utf8')
        require_failure(draft, manifest, final, 'figure / anchor mismatch')
        ms['figures'][0]['path'] = '../outside.svg'
        manifest.write_text(json.dumps(ms, ensure_ascii=False), encoding='utf8')
        require_failure(draft, manifest, final, 'path escapes manifest directory')
        ms['figures'][0]['path'] = 'figures/fig-01.svg'
        manifest.write_text(json.dumps(ms, ensure_ascii=False), encoding='utf8')

        # External asset dependencies break the single-file requirement.
        draft.write_text(draft.read_text(encoding='utf8').replace('<h1>', '<img src="other.png" alt="other"><h1>'), encoding='utf8')
        require_failure(draft, manifest, final, 'non-inline assets')
        draft.write_bytes(original)

        # The draft is always protected, even with --out pointed at it.
        require_failure(draft, manifest, draft, 'refusing to overwrite')
        print('PASS: full-article-visual workflow contract, 3 figures, offline embedded HTML, integrity, negative tests')

if __name__ == '__main__':
    main()
