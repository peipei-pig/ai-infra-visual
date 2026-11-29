#!/usr/bin/env python3
"""Offline structural/language audit of HTML. This is not visual or physics validation."""
from __future__ import annotations
import argparse
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

META_PHRASES = [
    '先看清', '我们把镜头拉近', '接下来我们', '这样就能理解', '这样更好理解',
    '如果只记住一句话', '本节将介绍', '阅读完这一节', '让我们', '理解了以上',
]

class AuditParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.hrefs, self.img_issues, self.scripts, self.links, self.texts = [], [], [], [], [], []
        self.hidden = 0
        self.noscript = 0
        self.in_visible = 0
        self.blocks = 0
        self.title_seen = False
        self.svg_without_viewbox = 0

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if 'id' in d:
            self.ids.append(d['id'])
        if tag == 'a' and d.get('href','').startswith('#'):
            self.hrefs.append(d['href'][1:])
        if tag == 'img' and not d.get('alt'):
            self.img_issues.append('img without nonempty alt')
        if tag == 'svg' and not (d.get('viewbox') or '').strip():
            self.svg_without_viewbox += 1
        if tag == 'script':
            self.scripts.append(d.get('src'))
            self.hidden += 1
        if tag == 'style':
            self.hidden += 1
        if tag == 'link':
            self.links.append(d.get('href'))
        if tag in ('p','h1','h2','h3','li','figcaption'):
            self.blocks += 1
        if tag == 'h1':
            self.title_seen = True

    def handle_endtag(self, tag):
        if tag in ('script','style') and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.texts.append(data)


def audit(path: Path):
    raw = path.read_text(encoding='utf-8')
    p = AuditParser()
    p.feed(raw)
    problems, warnings = [], []
    if not p.title_seen:
        problems.append('missing H1')
    seen = set()
    for key in p.ids:
        if key in seen:
            problems.append(f'duplicate id: {key}')
        seen.add(key)
    for anchor in p.hrefs:
        if anchor and anchor not in seen:
            problems.append(f'broken local anchor: #{anchor}')
    problems.extend(p.img_issues)
    for src in p.scripts:
        if src and re.match(r'^https?://', src):
            warnings.append(f'external script: {src}')
    for href in p.links:
        if href and re.match(r'^https?://', href):
            warnings.append(f'external stylesheet/resource: {href}')
    # External URLs in anchors can be references; they do not impact offline rendering.
    visible = ' '.join(p.texts)
    for phrase in META_PHRASES:
        count = visible.count(phrase)
        if count:
            warnings.append(f'possible meta-talk ({count}): {phrase}')
    if p.svg_without_viewbox:
        warnings.append(f'{p.svg_without_viewbox} SVG element(s) without viewBox; mobile scaling may suffer')
    if p.blocks < 5:
        warnings.append('very short HTML article; verify that mechanisms are sufficiently explained')
    return problems, warnings, len(visible)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('html', type=Path)
    args = ap.parse_args()
    try:
        problems, warnings, length = audit(args.html)
    except Exception as e:
        print('ERROR:', e)
        return 2
    for x in problems:
        print('FAIL:', x)
    for x in warnings:
        print('WARN:', x)
    print(f'Visible text chars (rough): {length}; errors={len(problems)}; warnings={len(warnings)}')
    print('NOTE: manually inspect rendered figures, controls, numerical correctness and citations.')
    return int(bool(problems))

if __name__ == '__main__':
    sys.exit(main())
