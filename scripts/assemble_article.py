#!/usr/bin/env python3
"""Assemble one offline HTML article from an anchored draft + a static figure manifest.

Standard-library only. This is an integration/structural checker, not a paper verifier.
"""
from __future__ import annotations

import argparse
import base64
import csv
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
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
        self.figures = []
        self.figure_stack = []
        self.fragment_refs = set()
        self.claim_ids = set()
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
        if tag == 'figure':
            start = self.source_offset() + len(self.get_starttag_text())
            fid = props.get('id') if self.in_body and not self.inert else None
            self.figure_stack.append((fid, start))
        href = props.get('href') or ''
        if href.startswith('#') and href != '#':
            self.fragment_refs.add(unquote(href[1:]))
        for attr in ('aria-labelledby', 'aria-describedby'):
            self.fragment_refs.update((props.get(attr) or '').split())
        if self.in_body and not self.inert:
            self.claim_ids.update((props.get('data-claim-ids') or '').split())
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
        if tag == 'figure' and self.figure_stack:
            fid, start = self.figure_stack.pop()
            if fid:
                self.figures.append((fid, start, self.source_offset()))

    def handle_data(self, data):
        if self.in_style:
            self.noninline_assets.extend(noninline_css(data))

    def handle_comment(self, data):
        if self.in_body and not self.inert:
            marker = ANCHOR_PATTERN.match(self.document, self.source_offset())
            if marker:
                self.anchors.append((marker.group(1), marker.start(), marker.end()))

    def source_offset(self):
        line, column = self.getpos()
        return self.line_offsets[line - 1] + column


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


def manifest_file(root, name, label):
    path = Path(name)
    ensure(not path.is_absolute(), f'{label}: path must be relative to manifest')
    target = (root / path).resolve()
    ensure(target.is_relative_to(root), f'{label}: path escapes manifest directory')
    ensure(target.is_file(), f'{label}: file not found: {target}')
    return target


def read_claims(manifest, root, output):
    if 'claim_ledger' not in manifest:
        return {}
    name = manifest['claim_ledger']
    ensure(isinstance(name, str) and name.strip(), 'claim_ledger must be a relative CSV path')
    path = manifest_file(root, name, 'claim ledger')
    protect_input(output, path, 'claim ledger')
    required = {'id', 'claim', 'source_type', 'source_locator', 'verification_status'}
    claims = {}
    with path.open(encoding='utf-8-sig', newline='') as file:
        rows = csv.DictReader(file)
        ensure(required.issubset(rows.fieldnames or []), 'claim ledger is missing required columns')
        for row in rows:
            ensure(all((row.get(key) or '').strip() for key in required), 'claim ledger contains an incomplete row')
            cid = row['id'].strip()
            ensure(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', cid), f'invalid claim ID: {cid!r}')
            ensure(cid not in claims, f'duplicate claim ID: {cid}')
            claims[cid] = row
    ensure(claims, 'claim ledger has no claims')
    return claims


def claim_details(ids, claims):
    details = []
    for cid in ids:
        claim = claims[cid]
        locator = claim['source_locator'].strip()
        url = locator.split(maxsplit=1)[0]
        parsed = urlsplit(url)
        source = escape(locator)
        if parsed.scheme in {'http', 'https'} and parsed.netloc:
            source = f'<a href="{escape(url, quote=True)}">{source}</a>'
        note = (claim.get('assumptions') or '').strip()
        assumptions = f' · {escape(note)}' if note else ''
        details.append(
            f'<li><strong>{escape(cid)}</strong> {escape(claim["claim"])} · {source}'
            f' · {escape(claim["source_type"])} · {escape(claim["verification_status"])}{assumptions}</li>'
        )
    return '<details class="aiv-claims"><summary>出处与适用条件</summary><ul>' + ''.join(details) + '</ul></details>'


def assemble(article_path: Path, manifest_path: Path, output_path: Path, *,
             update_figures: bool = False) -> tuple[str, int]:
    protect_input(output_path, article_path, 'article draft')
    protect_input(output_path, manifest_path, 'manifest')
    draft = article_path.read_bytes().decode('utf-8')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    ensure(isinstance(manifest, dict) and isinstance(manifest.get('figures'), list) and manifest['figures'], 'manifest must contain a nonempty figures array')
    root = manifest_path.parent.resolve()
    claims = read_claims(manifest, root, output_path)
    original = parse_html(draft)
    if claims and not update_figures:
        unknown = original.claim_ids - claims.keys()
        ensure(not unknown, f'unknown claim IDs in draft: {sorted(unknown)}')
    fig_ids = set()
    replacement_ids = {}
    comment_ids = set()
    for f in manifest['figures']:
        ensure(isinstance(f, dict), 'each figure must be an object')
        fid = f.get('id')
        ensure(isinstance(fid, str) and ID_PATTERN.fullmatch(fid), f'invalid figure id: {fid!r}')
        ensure(fid not in fig_ids, f'duplicate figure id in manifest: {fid}')
        fig_ids.add(fid)
        target_id = f.get('target_id', fid)
        if 'target_id' in f:
            ensure(update_figures and isinstance(target_id, str) and re.fullmatch(r'[^\s#]+', target_id),
                   f'{fid}: target_id requires --update-figures and an existing figure ID')
        else:
            comment_ids.add(fid)
        if update_figures:
            ensure(target_id not in replacement_ids, f'duplicate replacement target: {target_id}')
            replacement_ids[target_id] = fid
        for key in ('path', 'question', 'caption', 'alt'):
            ensure(isinstance(f.get(key), str) and f[key].strip(), f'{fid}: {key} is required')
        evidence = f.get('evidence')
        ensure(isinstance(evidence, list) and evidence and all(isinstance(x, str) and x.strip() for x in evidence), f'{fid}: nonempty evidence list required')
        if 'provenance' in f:
            ensure(isinstance(f['provenance'], str) and f['provenance'] in PROVENANCE, f'{fid}: unsupported provenance')
        if claims or 'claim_ids' in f:
            ids = f.get('claim_ids')
            ensure(claims, f'{fid}: claim_ids require a claim_ledger')
            ensure(isinstance(ids, list) and ids and all(isinstance(cid, str) for cid in ids), f'{fid}: nonempty claim_ids list required')
            unknown = set(ids) - claims.keys()
            ensure(not unknown, f'{fid}: unknown claim IDs: {sorted(unknown)}')
            ensure(len(ids) == len(set(ids)), f'{fid}: duplicate claim IDs')

    slots = [(fid, start, end, False) for fid, start, end in original.anchors]
    if update_figures:
        if original.noninline_assets:
            ensure(article_path.resolve().parent == output_path.resolve().parent,
                   'write updated HTML beside the original to preserve its resource paths')
        slots = [slot for slot in slots if slot[0] in comment_ids]
        slots.extend((replacement_ids[fid], start, end, True)
                     for fid, start, end in original.figures if fid in replacement_ids)
    ensure(slots, 'article contains no selected figure slots in display content'
           if update_figures else 'article contains no ai-infra-visual figure anchors in display content')
    anchors = {fid for fid, _, _, _ in slots}
    ensure(len(anchors) == len(slots), 'duplicate figure slots in article' if update_figures else 'duplicate figure anchors in article')
    ensure(fig_ids == anchors, f'figure / anchor mismatch; missing figure entries={sorted(anchors-fig_ids)}; unused figure entries={sorted(fig_ids-anchors)}')
    slots.sort(key=lambda slot: slot[1])
    for left, right in zip(slots, slots[1:]):
        ensure(left[2] <= right[1], 'selected figure slots overlap')

    figures = {}
    for f in manifest['figures']:
        fid = f['id']
        target = manifest_file(root, f['path'], fid)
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
        ids = f.get('claim_ids', [])
        citations = claim_details(ids, claims) if ids else ''
        # On narrow screens, keep diagram labels legible by scrolling the figure
        # itself rather than shrinking a 1350px chart to a 390px screen.
        min_width = '900px' if ext == '.svg' else '640px'
        figure = (f'<div class="aiv-figure-scroller" role="region" tabindex="0" aria-label="{escape(f["question"], quote=True)}" '
                  'style="width:100%;max-width:100%;overflow-x:auto;overscroll-behavior-inline:contain">'
                  f'<img src="{data_uri}" alt="{escape(f["alt"], quote=True)}" loading="lazy" '
                  f'style="display:block;width:100%;min-width:{min_width};height:auto"/>'
                  '</div>'
                  f'<figcaption style="font-size:.9em;line-height:1.55;margin-top:.55em;color:inherit">'
                  f'{label}{escape(f["caption"])} · {source_tag}{citations}</figcaption>')
        figures[fid] = figure
    for fid, start, end, existing in reversed(slots):
        figure = figures[fid]
        if not existing:
            figure = f'<figure class="aiv-figure" id="{escape(fid, quote=True)}" style="max-width:100%;margin:1.2em 0">{figure}</figure>'
        draft = draft[:start] + figure + draft[end:]
    audit = parse_html(draft)
    ensure(audit.html and audit.body and audit.h1, 'article must have html, body and h1')
    ensure(len(audit.ids) == len(set(audit.ids)), 'HTML contains duplicate ids')
    if update_figures:
        broken = (set(original.ids) - set(audit.ids)) & audit.fragment_refs
        ensure(not broken, f'figure update would break existing references: {sorted(broken)}')
    else:
        ensure(not audit.anchors, 'unresolved figure anchors')
        ensure(not audit.img_alt_missing, 'article contains image without alt text')
        ensure(not audit.noninline_assets, f'non-inline assets prevent single-file display: {audit.noninline_assets}')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(draft.encode('utf-8'))
    return draft, len(fig_ids)


def main() -> int:
    p = argparse.ArgumentParser(description='Package a figure-anchored draft into a single offline HTML file')
    p.add_argument('--article', required=True, type=Path, help='HTML draft with ai-infra-visual anchors')
    p.add_argument('--manifest', required=True, type=Path, help='JSON manifest listing figure paths relative to manifest')
    p.add_argument('--out', required=True, type=Path, help='Output HTML; never overwrites the draft')
    p.add_argument('--update-figures', action='store_true', help='Only update the manifest figures in an existing article')
    a = p.parse_args()
    try:
        _, count = assemble(a.article, a.manifest, a.out, update_figures=a.update_figures)
        print(f'PASS: {count} figures embedded; wrote {a.out}')
        if a.update_figures:
            print('NOTE: selected figures updated; the original resource requirements still apply')
        else:
            print('NOTE: structural offline check only; visual, factual and semantic review still required')
        return 0
    except (ValueError, OSError, csv.Error, TypeError) as ex:
        print('FAIL:', ex, file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
