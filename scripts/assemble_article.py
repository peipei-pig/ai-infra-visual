#!/usr/bin/env python3
"""Assemble one offline HTML article from an anchored draft + a static figure manifest.

Standard-library only. This is an integration/structural checker, not a paper verifier.
"""
from __future__ import annotations

import argparse
import base64
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

ID_PATTERN = re.compile(r"fig-[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ANCHOR_PATTERN = re.compile(r"<!--\s*ai-infra-visual:(fig-[a-z0-9-]+)\s*-->")
SUPPORTED = {'.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}
PROVENANCE = {'paper', 'source', 'derived', 'simulation', 'measured', 'official-doc', 'unknown'}


class AssembleError(ValueError):
    pass


class OfflineAudit(HTMLParser):
    def __init__(self):
        super().__init__()
        self.noninline_assets = []
        self.h1 = 0
        self.html = 0
        self.body = 0
        self.ids = []
        self.img_alt_missing = 0

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == 'html': self.html += 1
        if tag == 'body': self.body += 1
        if tag == 'h1': self.h1 += 1
        if 'id' in props: self.ids.append(props['id'])
        if tag == 'img' and not props.get('alt'):
            self.img_alt_missing += 1
        # Single-file means *all* display resources must be inline, even local ones.
        if tag in ('img', 'script', 'source', 'video', 'audio', 'iframe', 'embed', 'object'):
            for attr in ('src', 'poster', 'data', 'srcset'):
                value = props.get(attr, '') or ''
                if value and not value.startswith(('data:', '#', 'about:')):
                    self.noninline_assets.append(f'{tag}[{attr}]={value[:80]}')
        if tag == 'link':
            rel = (props.get('rel') or '').lower()
            href = props.get('href', '') or ''
            if href and any(x in rel for x in ('stylesheet','preload','icon','manifest')) and not href.startswith('data:'):
                self.noninline_assets.append(f'link[href]={href[:80]}')


def ensure(value, msg):
    if not value:
        raise AssembleError(msg)


def assemble(article_path: Path, manifest_path: Path, output_path: Path) -> tuple[str, int]:
    ensure(article_path.resolve() != output_path.resolve(), 'refusing to overwrite article draft')
    ensure(manifest_path.resolve() != output_path.resolve(), 'refusing to overwrite manifest')
    draft = article_path.read_text(encoding='utf-8')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    ensure(isinstance(manifest, dict) and isinstance(manifest.get('figures'), list) and manifest['figures'], 'manifest must contain a nonempty figures array')
    anchors = ANCHOR_PATTERN.findall(draft)
    ensure(anchors, 'article contains no ai-infra-visual figure anchors')
    ensure(len(anchors) == len(set(anchors)), 'duplicate figure anchors in article')
    fig_ids = []
    for f in manifest['figures']:
        ensure(isinstance(f, dict), 'each figure must be an object')
        fid = f.get('id')
        ensure(isinstance(fid, str) and ID_PATTERN.fullmatch(fid), f'invalid figure id: {fid!r}')
        ensure(fid not in fig_ids, f'duplicate figure id in manifest: {fid}')
        fig_ids.append(fid)
        for key in ('path', 'question', 'caption', 'alt'):
            ensure(isinstance(f.get(key), str) and f[key].strip(), f'{fid}: {key} is required')
        evidence = f.get('evidence')
        ensure(isinstance(evidence, list) and evidence and all(isinstance(x, str) and x.strip() for x in evidence), f'{fid}: nonempty evidence list required')
        if 'provenance' in f:
            ensure(f['provenance'] in PROVENANCE, f'{fid}: unsupported provenance')
    ensure(set(fig_ids) == set(anchors), f'figure / anchor mismatch; missing figure entries={sorted(set(anchors)-set(fig_ids))}; unused figure entries={sorted(set(fig_ids)-set(anchors))}')

    for f in manifest['figures']:
        fid = f['id']
        src = Path(f['path'])
        ensure(not src.is_absolute(), f'{fid}: path must be relative to manifest')
        target = (manifest_path.parent / src).resolve()
        root = manifest_path.parent.resolve()
        ensure(target.is_relative_to(root), f'{fid}: path escapes manifest directory')
        ensure(target.is_file(), f'{fid}: figure file not found: {target}')
        ext = target.suffix.lower()
        ensure(ext in SUPPORTED, f'{fid}: unsupported media extension {ext}')
        payload = target.read_bytes()
        ensure(payload, f'{fid}: empty figure file')
        if ext == '.svg':
            source = payload.decode('utf-8-sig')
            ensure('<svg' in source, f'{fid}: invalid SVG')
            ensure(not re.search(r'<script\b|\bon\w+\s*=|(?:href|src)\s*=\s*["\'](?:https?://|//)', source, re.I), f'{fid}: potentially active/remote SVG content; export a static sanitized SVG')
        mime = SUPPORTED[ext]
        data_uri = f'data:{mime};base64,{base64.b64encode(payload).decode("ascii")}'
        evidence = '；'.join(f['evidence'])
        source_tag = f'<span class="aiv-source">依据：{escape(evidence)}</span>'
        provenance = f.get('provenance')
        label = '' if not provenance else f'<span class="aiv-provenance">[{escape(provenance)}]</span> '
        # On narrow screens, keep diagram labels legible by scrolling the figure
        # itself rather than shrinking a 1350px chart to a 390px screen.
        min_width = '900px' if ext == '.svg' else '640px'
        figure = (f'<figure class="aiv-figure" id="{escape(fid, quote=True)}" '
                  'style="max-width:100%;margin:1.2em 0">'
                  '<div class="aiv-figure-scroller" style="width:100%;max-width:100%;overflow-x:auto;overscroll-behavior-inline:contain">'
                  f'<img src="{data_uri}" alt="{escape(f["alt"], quote=True)}" loading="lazy" '
                  f'style="display:block;width:100%;min-width:{min_width};height:auto"/>'
                  '</div>'
                  f'<figcaption style="font-size:.9em;line-height:1.55;margin-top:.55em;color:inherit">'
                  f'{label}{escape(f["caption"])} · {source_tag}</figcaption>'
                  '</figure>')
        marker = re.compile(r'<!--\s*ai-infra-visual:' + re.escape(fid) + r'\s*-->')
        draft, n = marker.subn(lambda match: figure, draft)
        ensure(n == 1, f'{fid}: expected one anchor, got {n}')
    ensure(not ANCHOR_PATTERN.search(draft), 'unresolved figure anchors')
    audit = OfflineAudit()
    audit.feed(draft)
    ensure(audit.html and audit.body and audit.h1, 'article must have html, body and h1')
    ensure(len(audit.ids) == len(set(audit.ids)), 'HTML contains duplicate ids')
    ensure(not audit.img_alt_missing, 'article contains image without alt text')
    ensure(not audit.noninline_assets, f'non-inline assets prevent single-file display: {audit.noninline_assets}')
    # CSS url() resources need inlining; conservative validation.
    ensure(not re.search(r'@import\s+|url\(\s*["\']?(?!data:|#)', draft, re.I), 'non-inline CSS resource prevents single-file display')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(draft, encoding='utf-8')
    return draft, len(fig_ids)


def main() -> int:
    p = argparse.ArgumentParser(description='Package a figure-anchored draft into a single offline HTML file')
    p.add_argument('--article', required=True, type=Path, help='HTML draft with ai-infra-visual anchors')
    p.add_argument('--manifest', required=True, type=Path, help='JSON manifest listing figure paths relative to manifest')
    p.add_argument('--out', required=True, type=Path, help='Output HTML; never overwrites the draft')
    a = p.parse_args()
    try:
        _, count = assemble(a.article, a.manifest, a.out)
        print(f'PASS: {count} figures embedded; wrote {a.out}')
        print('NOTE: structural offline check only; visual, factual and semantic review still required')
        return 0
    except (AssembleError, OSError, UnicodeError, json.JSONDecodeError, TypeError) as ex:
        print('FAIL:', ex, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
