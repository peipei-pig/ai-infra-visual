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
from xml.etree import ElementTree

ID_PATTERN = re.compile(r"fig-[a-z0-9]+(?:-[a-z0-9]+)*\Z")
ANCHOR_PATTERN = re.compile(r"<!--\s*ai-infra-visual:(fig-[a-z0-9-]+)\s*-->")
SUPPORTED = {'.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}
PROVENANCE = {'paper', 'source', 'derived', 'simulation', 'measured', 'official-doc', 'unknown'}
CSS_URL = re.compile(r"""\burl\(\s*(?:"([^"]*)"|'([^']*)'|([^'")]*))\s*\)""", re.I)
INERT_TAGS = {'template', 'noscript', 'textarea', 'pre', 'code'}


class AssembleError(ValueError):
    pass


class OfflineAudit(HTMLParser):
    def __init__(self, document):
        super().__init__()
        self.document = document
        self.line_offsets = [0] + [match.end() for match in re.finditer('\n', document)]
        self.anchors = []
        self.in_body = False
        self.inert = []
        self.in_style = False
        self.noninline_assets = []
        self.h1 = 0
        self.html = 0
        self.body = 0
        self.ids = []
        self.img_alt_missing = 0

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        if tag == 'html': self.html += 1
        if tag == 'body':
            self.body += 1
            self.in_body = True
        if tag in INERT_TAGS:
            self.inert.append(tag)
        if tag == 'style':
            self.in_style = True
        if props.get('style'):
            self.noninline_assets.extend(noninline_css(props['style']))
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

    def handle_endtag(self, tag):
        if tag == 'body':
            self.in_body = False
        if tag == 'style':
            self.in_style = False
        if self.inert and self.inert[-1] == tag:
            self.inert.pop()

    def handle_data(self, data):
        if self.in_style:
            self.noninline_assets.extend(noninline_css(data))

    def handle_comment(self, data):
        if self.in_body and not self.inert:
            line, column = self.getpos()
            marker = ANCHOR_PATTERN.match(self.document, self.line_offsets[line - 1] + column)
            if marker:
                self.anchors.append((marker.group(1), marker.start(), marker.end()))


def noninline_css(css):
    references = ['CSS @import'] if re.search(r'@import\b', css, re.I) else []
    for match in CSS_URL.finditer(css):
        value = next(group for group in match.groups() if group is not None).strip()
        if value and not value.lower().startswith(('data:', '#')):
            references.append(f'CSS url({value[:80]})')
    return references


def parse_html(document):
    audit = OfflineAudit(document)
    audit.feed(document)
    audit.close()
    return audit


def ensure(value, msg):
    if not value:
        raise AssembleError(msg)


def protect_input(output, source, name):
    same_path = output.resolve() == source.resolve()
    same_file = output.exists() and source.exists() and output.samefile(source)
    ensure(not (same_path or same_file), f'refusing to overwrite {name}: {source}')


def validate_media(payload, ext, fid):
    if ext == '.svg':
        try:
            root = ElementTree.fromstring(payload)
        except ElementTree.ParseError as exc:
            raise AssembleError(f'{fid}: invalid SVG: {exc}') from exc
        ensure(root.tag == '{http://www.w3.org/2000/svg}svg', f'{fid}: invalid SVG root')
        for element in root.iter():
            tag = element.tag.rsplit('}', 1)[-1].lower()
            active = tag in {'script', 'iframe', 'object', 'embed'}
            external_css = tag == 'style' and noninline_css(''.join(element.itertext()))
            ensure(not (active or external_css), f'{fid}: active or external SVG content')
            for key, value in element.attrib.items():
                key = key.rsplit('}', 1)[-1].lower()
                reference = value.strip().lower()
                external_link = (
                    key in {'href', 'src', 'srcset'} and reference
                    and not reference.startswith(('data:', '#'))
                )
                external_style = key == 'style' and noninline_css(value)
                ensure(not (key.startswith('on') or external_link or external_style),
                       f'{fid}: active or external SVG content')
        return

    if ext == '.png':
        valid = (
            payload.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR')
            and payload.endswith(b'\x00\x00\x00\x00IEND\xaeB`\x82')
        )
    elif ext in ('.jpg', '.jpeg'):
        valid = payload.startswith(b'\xff\xd8\xff') and payload.find(b'\xff\xd9', 4) != -1
    else:
        valid = (
            len(payload) >= 20
            and payload.startswith(b'RIFF')
            and payload[8:16] in (b'WEBPVP8 ', b'WEBPVP8L', b'WEBPVP8X')
            and int.from_bytes(payload[4:8], 'little') == len(payload) - 8
        )
    ensure(valid, f'{fid}: invalid {ext[1:].upper()} image container')


def assemble(article_path: Path, manifest_path: Path, output_path: Path) -> tuple[str, int]:
    protect_input(output_path, article_path, 'article draft')
    protect_input(output_path, manifest_path, 'manifest')
    draft = article_path.read_text(encoding='utf-8')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    ensure(isinstance(manifest, dict) and isinstance(manifest.get('figures'), list) and manifest['figures'], 'manifest must contain a nonempty figures array')
    slots = parse_html(draft).anchors
    anchors = [fid for fid, _, _ in slots]
    ensure(anchors, 'article contains no ai-infra-visual figure anchors in display content')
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

    figures = {}
    for f in manifest['figures']:
        fid = f['id']
        src = Path(f['path'])
        ensure(not src.is_absolute(), f'{fid}: path must be relative to manifest')
        target = (manifest_path.parent / src).resolve()
        root = manifest_path.parent.resolve()
        ensure(target.is_relative_to(root), f'{fid}: path escapes manifest directory')
        ensure(target.is_file(), f'{fid}: figure file not found: {target}')
        protect_input(output_path, target, 'figure source')
        ext = target.suffix.lower()
        ensure(ext in SUPPORTED, f'{fid}: unsupported media extension {ext}')
        payload = target.read_bytes()
        ensure(payload, f'{fid}: empty figure file')
        validate_media(payload, ext, fid)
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
                  f'<div class="aiv-figure-scroller" role="region" tabindex="0" aria-label="{escape(f["question"], quote=True)}" '
                  'style="width:100%;max-width:100%;overflow-x:auto;overscroll-behavior-inline:contain">'
                  f'<img src="{data_uri}" alt="{escape(f["alt"], quote=True)}" loading="lazy" '
                  f'style="display:block;width:100%;min-width:{min_width};height:auto"/>'
                  '</div>'
                  f'<figcaption style="font-size:.9em;line-height:1.55;margin-top:.55em;color:inherit">'
                  f'{label}{escape(f["caption"])} · {source_tag}</figcaption>'
                  '</figure>')
        figures[fid] = figure
    for fid, start, end in reversed(slots):
        draft = draft[:start] + figures[fid] + draft[end:]
    audit = parse_html(draft)
    ensure(not audit.anchors, 'unresolved figure anchors')
    ensure(audit.html and audit.body and audit.h1, 'article must have html, body and h1')
    ensure(len(audit.ids) == len(set(audit.ids)), 'HTML contains duplicate ids')
    ensure(not audit.img_alt_missing, 'article contains image without alt text')
    ensure(not audit.noninline_assets, f'non-inline assets prevent single-file display: {audit.noninline_assets}')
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
