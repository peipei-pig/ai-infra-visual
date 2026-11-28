#!/usr/bin/env python3
"""Render a small, auditable AI-infra diagram IR to standalone SVG and HTML.

Python 3.9+, standard library only. Does not download anything or overwrite source HTML.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
from html import escape as html_escape

COLORS = {
    "compute": ("#dfeef8", "#276c91"),
    "memory": ("#e4f0df", "#47774a"),
    "comm": ("#faead2", "#96642f"),
    "input": ("#e8e7f6", "#6c61a1"),
    "output": ("#e8e7f6", "#6c61a1"),
    "forward": ("#dceef8", "#216c93"),
    "backward": ("#fce7df", "#a85e40"),
    "default": ("#eaf0f4", "#607483"),
}
SAFE_ID = re.compile(r"^[a-z][a-z0-9-]*$")


class DiagramError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise DiagramError(message)


def attr(s):
    return xml_escape(str(s), {'"': '&quot;', "'": '&apos;'})


def txt(s):
    return xml_escape(str(s))


def colors(kind):
    return COLORS.get(kind, COLORS["default"])


def svg_header(w, h, title, desc):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{attr(title)}">',
        f'<title>{txt(title)}</title><desc>{txt(desc)}</desc>',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#7a8996"/></marker></defs>',
        f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
        '<style>text{font-family:Inter,"Noto Sans CJK SC","Microsoft YaHei",Arial,sans-serif;fill:#253447} .heading{font-size:21px;font-weight:700}.sub{font-size:13px;fill:#617080}.label{font-size:14px;font-weight:600}.tiny{font-size:12px;fill:#617080}.axis{font-size:12px;fill:#64748b}</style>',
    ]


def header_label(parts, fig, w):
    title = fig["caption"]
    parts.append(f'<text x="26" y="35" class="heading">{txt(title)}</text>')
    parts.append(f'<text x="26" y="62" class="sub">{txt(fig["question"])}</text>')
    parts.append(f'<line x1="26" y1="78" x2="{w-26}" y2="78" stroke="#e6ecf0"/>')


def lines_label(x, y, label, cls="label", anchor="middle", step=19):
    lines = label.split("\n")
    offset = -(len(lines)-1)*step/2
    out = [f'<text x="{x}" y="{y+offset:.1f}" text-anchor="{anchor}" class="{cls}">']
    for i, line in enumerate(lines):
        out.append(f'<tspan x="{x}" dy="{0 if i==0 else step}">{txt(line)}</tspan>')
    out.append('</text>')
    return "".join(out)


def validate(figures):
    ids = set()
    for idx, f in enumerate(figures):
        prefix = f"figure #{idx+1}"
        for key in ("id", "type", "question", "caption", "evidence"):
            need(key in f, f"{prefix}: required field '{key}' missing")
        fid = f["id"]
        need(isinstance(fid, str) and SAFE_ID.fullmatch(fid), f"{prefix}: id must match {SAFE_ID.pattern}")
        need(fid not in ids, f"{prefix}: duplicate id '{fid}'")
        ids.add(fid)
        need(isinstance(f["question"], str) and f["question"].strip(), f"{fid}: question is empty")
        need(isinstance(f["caption"], str) and f["caption"].strip(), f"{fid}: caption is empty")
        need(isinstance(f["evidence"], list) and all(isinstance(e, str) and e.strip() for e in f["evidence"]) and f["evidence"], f"{fid}: nonempty evidence list required")
        kind = f["type"]
        if kind == "flow":
            nodes, edges = f.get("nodes"), f.get("edges")
            need(isinstance(nodes, list) and nodes, f"{fid}: nodes must be a nonempty list")
            need(isinstance(edges, list), f"{fid}: edges must be list")
            node_ids = set()
            for n in nodes:
                need(isinstance(n, dict) and isinstance(n.get("id"), str) and isinstance(n.get("label"), str), f"{fid}: node needs id and label")
                need(n["id"] not in node_ids, f"{fid}: duplicate node id {n['id']}")
                node_ids.add(n["id"])
            for e in edges:
                need(isinstance(e, dict) and e.get("from") in node_ids and e.get("to") in node_ids, f"{fid}: edge endpoints must exist")
            flow_layers(f)
        elif kind == "timeline":
            lanes = f.get("lanes")
            events = f.get("events")
            need(isinstance(lanes, list) and lanes and len(lanes)==len(set(lanes)), f"{fid}: lanes must be nonempty and unique")
            need(isinstance(events, list) and events, f"{fid}: events must be nonempty")
            starts = {}
            per_lane = {lane: [] for lane in lanes}
            for ev in events:
                need(isinstance(ev, dict), f"{fid}: invalid event")
                eid, lane = ev.get("id"), ev.get("lane")
                need(isinstance(eid, str) and eid and eid not in starts, f"{fid}: duplicate or missing event id")
                need(lane in per_lane, f"{fid}: event {eid} has unknown lane {lane}")
                a, d = ev.get("start"), ev.get("duration")
                need(isinstance(a,(int,float)) and not isinstance(a,bool) and math.isfinite(a) and a >= 0, f"{fid}: invalid start for {eid}")
                need(isinstance(d,(int,float)) and not isinstance(d,bool) and math.isfinite(d) and d > 0, f"{fid}: invalid duration for {eid}")
                need(isinstance(ev.get("label"), str) and ev["label"].strip(), f"{fid}: missing label for {eid}")
                starts[eid] = (float(a), float(a+d))
                per_lane[lane].append((a, a+d, eid))
            for lane, le in per_lane.items():
                le.sort()
                for first, second in zip(le, le[1:]):
                    need(first[1] <= second[0]+1e-9, f"{fid}: overlapping events on {lane}: {first[2]} / {second[2]}")
            deps = f.get("dependencies", [])
            need(isinstance(deps, list), f"{fid}: dependencies must be list")
            for dep in deps:
                need(isinstance(dep, dict) and dep.get("from") in starts and dep.get("to") in starts, f"{fid}: invalid dependency endpoint")
                need(starts[dep["from"]][1] <= starts[dep["to"]][0]+1e-9, f"{fid}: dependency violation: {dep['from']} finishes after {dep['to']} starts")
        elif kind == "memory":
            steps = f.get("steps")
            need(isinstance(steps, list) and steps, f"{fid}: steps must be nonempty")
            for i, step in enumerate(steps):
                need(isinstance(step, dict) and isinstance(step.get("name"),str), f"{fid}: step {i} needs name")
                need(isinstance(step.get("items"), list), f"{fid}: step {i} needs items array")
                keys = set()
                for item in step["items"]:
                    need(isinstance(item, dict) and isinstance(item.get("key"),str) and isinstance(item.get("label"),str), f"{fid}: invalid memory item")
                    need(item["key"] not in keys, f"{fid}: duplicate memory item {item['key']} in step {i}")
                    keys.add(item["key"])
        else:
            raise DiagramError(f"{fid}: unsupported type {kind!r}")


def flow_layers(fig):
    nodes = fig["nodes"]
    explicit = ["layer" in n for n in nodes]
    if any(explicit):
        need(all(explicit), f"{fig['id']}: specify layer on all nodes or none")
        layers = {}
        for n in nodes:
            v = n["layer"]
            need(type(v) is int and 0 <= v <= 30, f"{fig['id']}: layer must be integer 0..30")
            layers[n["id"]] = v
        for e in fig["edges"]:
            need(layers[e["from"]] < layers[e["to"]], f"{fig['id']}: edges must go to a higher explicit layer")
        return layers
    adj = {n["id"]: [] for n in nodes}
    indeg = {k: 0 for k in adj}
    for e in fig["edges"]:
        adj[e["from"]].append(e["to"])
        indeg[e["to"]] += 1
    queue = [nid for nid in adj if indeg[nid] == 0]
    levels = {nid: 0 for nid in queue}
    count = 0
    while queue:
        nid = queue.pop(0)
        count += 1
        for dest in adj[nid]:
            levels[dest] = max(levels.get(dest,0), levels[nid]+1)
            indeg[dest] -= 1
            if indeg[dest] == 0:
                queue.append(dest)
    need(count == len(nodes), f"{fig['id']}: flow contains cycle; expand loop into steps first")
    return levels


def render_flow(fig):
    lv = flow_layers(fig)
    cols = max(lv.values())+1
    counts = {level: sum(v == level for v in lv.values()) for level in range(cols)}
    row_count = max(counts.values())
    box_w, box_h, col_w, row_h = 190, 76, 250, 134
    width = max(760, cols*col_w + 100)
    height = max(300, 126 + row_count*row_h)
    p = svg_header(width, height, fig["caption"], fig["question"])
    header_label(p, fig, width)
    positions = {}
    for level in range(cols):
        ordered = [n for n in fig["nodes"] if lv[n["id"]] == level]
        extra = ((row_count-len(ordered))*row_h)/2
        for j,n in enumerate(ordered):
            x = 52+col_w*level
            y = 115+extra+j*row_h
            positions[n["id"]] = (x,y)
    for e in fig["edges"]:
        x1,y1 = positions[e["from"]]
        x2,y2 = positions[e["to"]]
        sx,sy = x1+box_w, y1+box_h/2
        ex,ey = x2-9, y2+box_h/2
        bend = (sx+ex)/2
        if lv[e["to"]]-lv[e["from"]] > 1:
            # Avoid intermediate boxes by travelling above the node grid.
            left, right, over = sx+22, ex-22, 94
            path = f"M {sx:.1f} {sy:.1f} L {left:.1f} {sy:.1f} L {left:.1f} {over} L {right:.1f} {over} L {right:.1f} {ey:.1f} L {ex:.1f} {ey:.1f}"
            label_x, label_y = (left+right)/2, over-5
        else:
            path = f"M {sx:.1f} {sy:.1f} L {bend:.1f} {sy:.1f} L {bend:.1f} {ey:.1f} L {ex:.1f} {ey:.1f}"
            label_x, label_y = bend, (sy+ey)/2-7
        p.append(f'<path d="{path}" fill="none" stroke="#7a8996" stroke-width="1.7" marker-end="url(#arrow)"/>')
        if e.get("label"):
            p.append(f'<rect x="{label_x-29:.1f}" y="{label_y-14:.1f}" width="58" height="18" rx="5" fill="white"/>')
            p.append(f'<text x="{label_x:.1f}" y="{label_y:.1f}" text-anchor="middle" class="tiny">{txt(e["label"])}</text>')
    for n in fig["nodes"]:
        x,y = positions[n["id"]]
        fill, stroke = colors(n.get("kind", "default"))
        p.append(f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="11" fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>')
        p.append(lines_label(x+box_w/2, y+box_h/2+5, n["label"]))
    p.append('</svg>')
    return ''.join(p)


def tick_value(x):
    return str(round(x, 3)).rstrip('0').rstrip('.') if '.' in str(round(x,3)) else str(int(x))


def render_timeline(fig):
    lanes, evs = fig["lanes"], fig["events"]
    max_t = max(e["start"]+e["duration"] for e in evs)
    width = 1120
    x0, usable = 190, 880
    scale = usable/max_t
    row_h = 94
    height = 166+len(lanes)*row_h
    p = svg_header(width,height,fig["caption"],fig["question"])
    header_label(p, fig, width)
    dependencies = fig.get("dependencies", [])
    legend = ' · 虚线箭头表示显式依赖' if dependencies else ''
    p.append(f'<text x="{x0}" y="105" class="tiny">{txt(fig.get("unit","抽象时间"))} · F: Forward · B: Backward{legend}</text>')
    nticks = min(14, max(2, math.ceil(max_t)))
    for i in range(nticks+1):
        tick = max_t*i/nticks
        x = x0+tick*scale
        p.append(f'<line x1="{x:.1f}" y1="127" x2="{x:.1f}" y2="{134+len(lanes)*row_h}" stroke="#e6ebef"/>')
        p.append(f'<text x="{x:.1f}" y="123" text-anchor="middle" class="axis">{tick_value(tick)}</text>')
    for row,lane in enumerate(lanes):
        y=145+row*row_h
        p.append(f'<text x="22" y="{y+35}" class="label">{txt(lane)}</text>')
        p.append(f'<rect x="{x0}" y="{y}" width="{usable}" height="60" rx="8" fill="{("#f5f8fb" if row%2==0 else "#fbfcfd")}"/>')
    lane_rows = {lane: i for i, lane in enumerate(lanes)}
    positions = {
        event["id"]: (
            x0 + event["start"] * scale + 1,
            152 + lane_rows[event["lane"]] * row_h,
            max(3, event["duration"] * scale - 2),
        )
        for event in evs
    }
    for dep in dependencies:
        source, target = dep["from"], dep["to"]
        x, y, width = positions[source]
        target_x, target_y, target_width = positions[target]
        start_x = x + width - min(12, width / 3)
        end_x = target_x + min(12, target_width / 3)
        if y == target_y:
            start_y = end_y = y
            arc_y = y - min(27, 12 + abs(end_x - start_x) / 15)
            route = f'C {start_x:.1f} {arc_y:.1f}, {end_x:.1f} {arc_y:.1f}, {end_x:.1f} {end_y}'
        else:
            start_y, end_y = (y + 46, target_y) if y < target_y else (y, target_y + 46)
            middle_y = (start_y + end_y) / 2
            route = f'C {start_x:.1f} {middle_y:.1f}, {end_x:.1f} {middle_y:.1f}, {end_x:.1f} {end_y}'
        p.append(
            f'<path class="dependency" d="M {start_x:.1f} {start_y} {route}" '
            f'fill="none" stroke="#7a8996" stroke-width="1.4" stroke-dasharray="4 3" '
            f'marker-end="url(#arrow)"><title>{txt(source)} → {txt(target)}</title></path>'
        )
    for e in evs:
        x, y, w = positions[e["id"]]
        fill,stroke=colors(e.get("kind","default"))
        p.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="46" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')
        if w > 34:
            p.append(f'<text x="{x+w/2:.1f}" y="{y+29}" class="label" text-anchor="middle">{txt(e["label"])}</text>')
    p.append('</svg>')
    return ''.join(p)


def render_memory(fig):
    steps=fig["steps"]
    max_items=max(len(s["items"]) for s in steps)
    cell_w, cell_h, gap = 120, 55, 12
    width=max(760, 180+max_items*(cell_w+gap)+32)
    height=156+len(steps)*92
    p=svg_header(width,height,fig["caption"],fig["question"])
    header_label(p,fig,width)
    first_step={}
    for i, step in enumerate(steps):
        y=112+i*92
        p.append(f'<text x="25" y="{y+34}" class="label">{txt(step["name"])}</text>')
        p.append(f'<line x1="145" y1="{y+64}" x2="{width-25}" y2="{y+64}" stroke="#edf2f5"/>')
        for j, item in enumerate(step["items"]):
            key=item["key"]
            if key not in first_step: first_step[key]=i
            fill, stroke=colors("comm" if first_step[key]==i else "memory")
            x=155+j*(cell_w+gap)
            p.append(f'<rect x="{x}" y="{y}" width="{cell_w}" height="{cell_h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
            p.append(f'<text x="{x+cell_w/2}" y="{y+33}" text-anchor="middle" class="label">{txt(item["label"])}</text>')
    p.append(f'<text x="25" y="{height-20}" class="tiny">橙色：该快照首次出现 · 绿色：上一步已存在；格子不代表实际字节数</text>')
    p.append('</svg>')
    return ''.join(p)


def figure_html(fig, svg_rel):
    question=html_escape(fig['question'])
    caption=html_escape(fig['caption'])
    source='；'.join(html_escape(v) for v in fig["evidence"])
    return (f'<figure class="aiv-figure" id="{fig["id"]}">'
            f'<img src="{html_escape(svg_rel, quote=True)}" alt="{question}" loading="lazy" '
            f'style="display:block;width:100%;max-width:100%;height:auto;border:1px solid #e5ebf0;border-radius:12px"/>'
            f'<figcaption style="font-size:.88rem;color:#526071;margin:8px 0 0">{caption} · 依据：{source}</figcaption>'
            '</figure>')


def build_gallery(title, figures):
    chunks=[f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html_escape(title)}</title>',
            '<style>body{font:16px/1.7 system-ui,"Microsoft YaHei",sans-serif;background:#f7f9fb;color:#263341;margin:0}.wrap{max-width:1100px;margin:38px auto;padding:0 20px}h1{font-size:27px}section{background:#fff;border:1px solid #e5ebf0;border-radius:16px;padding:22px;margin:22px 0}h2{font-size:19px;margin:0 0 12px}figcaption{line-height:1.65}figure{margin:0}p{color:#526071}</style></head><body><main class="wrap">',
            f'<h1>{html_escape(title)}</h1><p>图例来自可复核的 JSON 定义。此页面为离线静态预览，不是原始论文的性能证据。</p>']
    for f in figures:
        chunks.append(f'<section><h2>{html_escape(f["id"])} · {html_escape(f["question"])}</h2>')
        chunks.append(figure_html(f, f["id"]+'.svg'))
        chunks.append('</section>')
    chunks.append('</main></body></html>')
    return '\n'.join(chunks)


def main():
    parser=argparse.ArgumentParser(description="Render AI infrastructure figure JSON to SVGs + offline HTML")
    parser.add_argument("source", type=Path, help="UTF-8 JSON file")
    parser.add_argument("--out", type=Path, required=True, help="generated outputs directory")
    parser.add_argument("--article", type=Path, help="existing HTML containing <!-- ai-infra-visual:fig-01 --> anchors")
    parser.add_argument("--article-out", type=Path, help="new HTML path, must differ from --article")
    args=parser.parse_args()
    try:
        data=json.loads(args.source.read_text(encoding='utf-8'))
        need(isinstance(data,dict) and isinstance(data.get('figures'),list) and data['figures'], "JSON needs nonempty figures array")
        title=data.get('title','AI Infra Visual')
        need(isinstance(title,str),"title must be a string")
        figures=data['figures']
        validate(figures)
        article_html=None
        if args.article or args.article_out:
            need(args.article and args.article_out,"--article and --article-out must be supplied together")
            article_html=args.article.read_text(encoding='utf-8')
            hits=sum(f'<!-- ai-infra-visual:{f["id"]} -->' in article_html for f in figures)
            need(hits>0,"no matching ai-infra-visual anchors found; original article unchanged")
        gallery = args.out / 'index.html'
        diagram_copy = args.out / 'diagrams.json'
        figure_targets = [args.out / (f['id'] + '.svg') for f in figures]
        outputs = [gallery, *figure_targets]
        copy_source = args.source.resolve() != diagram_copy.resolve()
        if copy_source:
            outputs.append(diagram_copy)
        if args.article_out:
            outputs.append(args.article_out)
        protected = [args.source, args.article] if args.article else [args.source]
        for target in outputs:
            for source in protected:
                aliases_source = (
                    target.resolve() == source.resolve()
                    or (target.exists() and target.samefile(source))
                )
                need(not aliases_source, f"refusing to overwrite input file with output: {target}")
        resolved_outputs = {target.resolve() for target in outputs}
        need(len(resolved_outputs) == len(outputs), "multiple outputs use the same path")
        args.out.mkdir(parents=True,exist_ok=True)
        renderers={'flow':render_flow,'timeline':render_timeline,'memory':render_memory}
        for f, target in zip(figures, figure_targets):
            target.write_text(renderers[f['type']](f),encoding='utf-8')
            print('wrote',target)
        gallery.write_text(build_gallery(title,figures),encoding='utf-8')
        if copy_source:
            shutil.copyfile(args.source, diagram_copy)
        if article_html is not None:
            out_html=args.article_out
            out_html.parent.mkdir(parents=True,exist_ok=True)
            for f in figures:
                marker=f'<!-- ai-infra-visual:{f["id"]} -->'
                img_path=args.out/(f['id']+'.svg')
                rel=os.path.relpath(img_path,out_html.parent).replace(os.sep,'/')
                article_html=article_html.replace(marker,figure_html(f,rel))
            out_html.write_text(article_html,encoding='utf-8')
            print('wrote',out_html)
        print('Done:',len(figures),'figures')
    except (DiagramError, OSError, json.JSONDecodeError, KeyError, TypeError) as ex:
        print('ERROR:',ex,file=sys.stderr)
        sys.exit(2)


if __name__=='__main__':
    main()
