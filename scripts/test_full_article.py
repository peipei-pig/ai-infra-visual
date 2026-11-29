#!/usr/bin/env python3
"""Test the full-article-visual *packaging* contract, not autonomous paper reading."""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path
import re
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

def require_failure(article: Path, manifest: Path, out: Path, text: str, **options):
    try:
        assemble(article, manifest, out, **options)
    except AssembleError as exc:
        assert text in str(exc), (text, str(exc))
    else:
        raise AssertionError(f'expected failure: {text}')


def verify_browser(browser, article, figure_count, *, click_check=False):
    with tempfile.TemporaryDirectory(prefix='aiv-offline-') as temp:
        isolated = Path(temp)
        host_file = isolated / 'check.html'
        content = article.read_text(encoding='utf8')
        policy = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                  'img-src data:; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'">')
        content = content.replace('<head>', '<head>' + policy, 1)
        action = '''
document.getElementById("toggle").click();
document.body.dataset.interaction = document.getElementById("state").textContent;
''' if click_check else ''
        check = "<script>" + action + """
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
        if click_check:
            assert 'data-interaction="ready"' in result.stdout, 'untouched article interaction failed'


def verify_local_update(directory, browser):
    path = directory / 'existing.html'
    output = directory / 'updated.html'
    manifest = directory / 'update.json'
    entry = {
        'id': 'fig-01', 'target_id': 'overview', 'path': 'figures/fig-01.svg',
        'alt': 'Updated diagram', 'question': 'What changes?', 'caption': 'Updated caption',
        'evidence': ['Fixture'],
    }
    manifest.write_text(json.dumps({'figures': [entry]}), encoding='utf-8')
    prefix = ('<!doctype html>\r\n<html><head><title>Existing</title></head><body>\r\n'
              '<h1>Existing article</h1><nav><a href="#overview">Overview</a></nav>\r\n'
              '<figure id="overview" class="existing-theme">')
    old_figure = '<p id="old-inner">Old graphic</p><figcaption>Old caption</figcaption>'
    suffix = ('</figure>\r\n<figure id="fig-02"><p>Keep this figure</p></figure>\r\n'
              '<p id="notes">Keep this paragraph.</p><button id="toggle">Run</button>'
              '<output id="state">waiting</output><script>'
              'document.getElementById("toggle").onclick = () => '
              'document.getElementById("state").textContent = "ready";</script>\r\n'
              '<!-- ai-infra-visual:fig-03 -->\r\n</body></html>')
    original = (prefix + old_figure + suffix).encode('utf-8')
    path.write_bytes(original)
    result, count = assemble(path, manifest, output, update_figures=True)
    assert count == 1 and result.startswith(prefix) and result.endswith(suffix)
    assert output.read_bytes() == result.encode('utf-8') and path.read_bytes() == original
    assert 'Updated caption' in result
    if browser:
        verify_browser(browser, output, 1, click_check=True)

    linked = prefix.replace('Overview</a>', 'Overview</a><a href="#old-inner">Original label</a>')
    path.write_bytes((linked + old_figure + suffix).encode('utf-8'))
    require_failure(path, manifest, output, 'would break existing references', update_figures=True)
    assert output.read_bytes() == result.encode('utf-8')
    path.write_bytes(original)
    entry.pop('target_id')
    entry['id'] = 'fig-03'
    manifest.write_text(json.dumps({'figures': [entry]}), encoding='utf-8')
    added, count = assemble(path, manifest, output, update_figures=True)
    assert count == 1 and added.startswith(prefix + old_figure + '</figure>')
    assert '<figure class="aiv-figure" id="fig-03"' in added


def article_metrics(content):
    matches = re.findall(r'<span data-metric="([\w-]+)">([^<]+)</span>', content)
    metrics = dict(matches)
    assert len(metrics) == len(matches), 'duplicate article metric'
    return metrics


def pipeline_metrics(trace):
    events = json.loads(trace.read_text(encoding='utf-8'))['events']
    batches = {event['object'] for event in events}
    by_identity = {(e['resource'], e['op'], e['object']): e for e in events}
    assert len(by_identity) == len(events)
    horizon = max(e['end'] for e in events) - min(e['start'] for e in events)
    peaks = []
    occupied = 0
    for stage in ('Stage 0', 'Stage 1'):
        intervals = []
        for batch in batches:
            fwd, bwd = (by_identity[stage, op, batch] for op in ('F', 'B'))
            assert fwd['end'] <= bwd['start']
            intervals.append((fwd['end'], bwd['end']))
            occupied += sum(e['end'] - e['start'] for e in (fwd, bwd))
        peaks.append(max(sum(start <= t < end for start, end in intervals) for t, _ in intervals))
    for batch in batches:
        chain = [by_identity[stage, op, batch] for stage, op in
                 [('Stage 0', 'F'), ('Stage 1', 'F'), ('Stage 1', 'B'), ('Stage 0', 'B')]]
        for parent, child in zip(chain, chain[1:]):
            assert parent['id'] in child['depends_on'] and parent['end'] <= child['start']
    vacant = 2 * horizon - occupied
    return {'idle-share': f'{vacant / (2 * horizon):.0%}', 'idle-vs-work': f'{vacant / occupied:.0%}',
            'stage-0-peak': str(peaks[0]), 'stage-1-peak': str(peaks[1])}


def paged_metrics(ir_path):
    figures = json.loads(ir_path.read_text(encoding='utf-8'))['figures']
    memory = next(f for f in figures if f['type'] == 'memory')
    blocks = [re.fullmatch(r'P\d+ · (\d+)/(\d+) · r(\d+)', item['label']).groups()
              for item in memory['steps'][-1]['items']]
    assert len({capacity for _, capacity, _ in blocks}) == 1
    shared = sum(int(capacity) for _, capacity, _ in blocks)
    exclusive = sum(int(capacity) * int(refs) for _, capacity, refs in blocks)
    return {'capacity-saving': f'{(exclusive - shared) / exclusive:.0%}'}


def verify_paper_example(name, browser):
    source = ROOT / 'examples' / name
    with tempfile.TemporaryDirectory(prefix='aiv-paper-') as temp:
        copy = Path(temp)
        (copy / 'paper-analysis').mkdir()
        for relative in ('article.draft.html', 'figure-manifest.json', 'paper-analysis/claim-ledger.csv'):
            shutil.copyfile(source / relative, copy / relative)
        ir = copy / 'diagram-ir.json'
        if name == 'pipeline-1f1b':
            trace = copy / 'execution-trace.json'
            shutil.copyfile(source / trace.name, trace)
            subprocess.run([sys.executable, str(ROOT / 'scripts/trace_to_diagram.py'), str(trace),
                            '--out', str(ir), '--id', 'fig-01',
                            '--question', '一个 microbatch 怎样穿过两级流水？',
                            '--caption', '普通 1F1B 的两级流水时间线',
                            '--evidence', 'PP-01 · Megatron-LM §2.2.1；PP-02 · 教学事件表',
                            '--unit', '抽象时间槽'], check=True, capture_output=True)
            expected = pipeline_metrics(trace)
        else:
            shutil.copyfile(source / ir.name, ir)
            expected = paged_metrics(ir)
        subprocess.run([sys.executable, str(ROOT / 'scripts/render.py'), str(ir),
                        '--out', str(copy / 'figures')], check=True, capture_output=True)
        output = copy / 'article.visual.html'
        html, count = assemble(copy / 'article.draft.html', copy / 'figure-manifest.json', output)
        assert article_metrics(html) == expected, f'{name}: article metrics differ from the example data'
        assert '出处与适用条件' in html and 'https://arxiv.org/' in html
        assert output.read_text(encoding='utf8') == (source / output.name).read_text(encoding='utf8'), f'{name}: generated HTML is out of date'
        for svg in (copy / 'figures').glob('*.svg'):
            assert svg.read_text(encoding='utf8') == (source / 'figures' / svg.name).read_text(encoding='utf8'), f'{svg.name} is out of date'
        if browser:
            verify_browser(browser, output, count)
        print(f'PASS: {name} article rebuilt, metrics and evidence checked')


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
        verify_local_update(t, args.browser)
        ms['figures'][0]['claim_ids'] = ['MISSING']
        manifest.write_text(json.dumps(ms, ensure_ascii=False), encoding='utf8')
        draft.write_bytes(original)
        require_failure(draft, manifest, final, 'claim_ids require a claim_ledger')
        claims = t / 'claims.csv'
        claims.write_text('id,claim,source_type,source_locator,verification_status\nC1,Test,PAPER,Section 1,source-reviewed\n',
                          encoding='utf8')
        ms['claim_ledger'] = claims.name
        manifest.write_text(json.dumps(ms, ensure_ascii=False), encoding='utf8')
        require_failure(draft, manifest, final, 'unknown claim IDs')
        print('PASS: full-article-visual packaging, offline images, and input protection')

    for example in ('pagedattention', 'pipeline-1f1b'):
        verify_paper_example(example, args.browser)

if __name__ == '__main__':
    main()
