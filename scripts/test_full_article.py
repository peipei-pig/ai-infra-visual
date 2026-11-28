#!/usr/bin/env python3
"""Test the full-article-visual *packaging* contract, not autonomous paper reading."""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from assemble_article import AssembleError, assemble

PNG_PIXEL = (
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8'
    '/x8AAwMCAO+jWjQAAAAASUVORK5CYII='
)

def require_failure(article: Path, manifest: Path, out: Path, text: str):
    try:
        assemble(article, manifest, out)
    except AssembleError as exc:
        assert text in str(exc), (text, str(exc))
    else:
        raise AssertionError(f'expected failure: {text}')


def verify_browser(browser, article, figure_count):
    with tempfile.TemporaryDirectory(prefix='aiv-offline-') as temp:
        isolated = Path(temp)
        host_file = isolated / 'check.html'
        content = article.read_text(encoding='utf8')
        policy = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                  'img-src data:; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">')
        content = content.replace('<head>', '<head>' + policy, 1)
        check = """<script>
const images = [...document.querySelectorAll("figure img")];
Promise.all(images.map(image => {
  image.loading = "eager";
  return image.decode();
})).then(() => {
  document.body.dataset.decoded = images.filter(image => image.naturalWidth > 0).length;
}).catch(() => {
  document.body.dataset.decoded = "failed";
});
</script>"""
        host_file.write_text(content.replace('</body>', check + '\n</body>', 1), encoding='utf8')
        command = [
            browser, '--headless', '--disable-gpu', '--no-first-run',
            '--disable-background-networking', '--virtual-time-budget=5000', '--dump-dom',
            f'--user-data-dir={isolated / "profile"}', host_file.as_uri(),
        ]
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf8', errors='replace', timeout=45)
        assert result.returncode == 0, result.stderr[-1500:]
        assert f'data-decoded="{figure_count}"' in result.stdout, 'offline images failed to decode'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--browser', help='Optional Chrome/Chromium executable for offline image decoding')
    args = parser.parse_args()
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
        isolated_article = isolated / 'article.visual.html'
        audit = subprocess.run([sys.executable, str(ROOT / 'subskills/ai-infra-read/scripts/audit_html.py'), str(isolated_article)], capture_output=True, text=True)
        assert audit.returncode == 0, audit.stdout + audit.stderr
        if args.browser:
            verify_browser(args.browser, isolated_article, 3)

        dup = draft.read_text(encoding='utf8').replace('</body>', '<!-- ai-infra-visual:fig-01 --></body>')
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
        figure_path = images / 'fig-01.svg'
        figure_bytes = figure_path.read_bytes()
        require_failure(draft, manifest, figure_path, 'refusing to overwrite figure source')
        assert figure_path.read_bytes() == figure_bytes

        fake_png = images / 'fig-01.png'
        fake_png.write_text('not an image', encoding='utf8')
        ms['figures'][0]['path'] = 'figures/fig-01.png'
        manifest.write_text(json.dumps(ms, ensure_ascii=False), encoding='utf8')
        saved_final = final.read_bytes()
        require_failure(draft, manifest, final, 'invalid PNG image container')
        assert final.read_bytes() == saved_final

        fake_png.write_bytes(base64.b64decode(PNG_PIXEL))
        doc = original.decode('utf8')
        css = f'<style>body {{ background-image: url("data:image/png;base64,{PNG_PIXEL}"); }}</style>'
        draft.write_text(doc.replace('</head>', css + '</head>'), encoding='utf8')
        raster_html, _ = assemble(draft, manifest, final)
        assert f'src="data:image/png;base64,{PNG_PIXEL}"' in raster_html
        if args.browser:
            verify_browser(args.browser, final, 3)

        inert = doc.replace('<!-- ai-infra-visual:fig-01 -->',
                            '<template><!-- ai-infra-visual:fig-01 --></template>')
        draft.write_text(inert, encoding='utf8')
        require_failure(draft, manifest, final, 'figure / anchor mismatch')
        print('PASS: full-article-visual packaging, offline images, and input protection')

    paper_example = ROOT / 'examples/pagedattention'
    with tempfile.TemporaryDirectory(prefix='aiv-paper-') as temp:
        paper_copy = Path(temp)
        shutil.copyfile(paper_example / 'diagram-ir.json', paper_copy / 'diagram-ir.json')
        for name in ('article.draft.html', 'figure-manifest.json'):
            shutil.copyfile(paper_example / name, paper_copy / name)
        subprocess.run([sys.executable, str(ROOT / 'scripts/render.py'),
                        str(paper_copy / 'diagram-ir.json'), '--out', str(paper_copy / 'figures')],
                       check=True, capture_output=True)
        paper_final = paper_copy / 'article.visual.html'
        _, count = assemble(paper_copy / 'article.draft.html', paper_copy / 'figure-manifest.json', paper_final)
        assert count == 2
        assert paper_final.read_text(encoding='utf8') == (paper_example / paper_final.name).read_text(encoding='utf8'), 'paper example HTML is out of date'
        for svg in (paper_copy / 'figures').glob('*.svg'):
            assert svg.read_text(encoding='utf8') == (paper_example / 'figures' / svg.name).read_text(encoding='utf8'), f'{svg.name} is out of date'
        if args.browser:
            verify_browser(args.browser, paper_final, count)
        print('PASS: PagedAttention example rebuilt from its draft, manifest, and diagram IR')

if __name__ == '__main__':
    main()
