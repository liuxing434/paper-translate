# -*- coding: utf-8 -*-
"""A：PDF 文本块抽取（含行内矢量公式占位符、表格/公式标记、页边频率）。"""
import re
from collections import Counter

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from . import classify
from .formula import FORMULA_MARK_RE
from .models import NO_LINE_START, NO_LINE_END, Block, BBox, Page


def join_block_text(raw: str) -> str:
    """合并文本块内的断行：去软连字符、英文断词、折叠空白。"""
    t = raw.replace('\u00ad', '')
    t = re.sub(r'-\s*\n\s*(?=[a-z])', '', t)
    t = re.sub(r'\s*\n\s*', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def is_running_margin(bbox: BBox, size: float, page_h: float) -> bool:
    """判断块是否整块位于页眉/页脚保留带内。"""
    if size > 10.5:
        return False
    # ICLR/NeurIPS 等模板页眉底边可到 73 pt 左右；按页高留出约 10% 顶部区域。
    top_limit = min(84.0, page_h * 0.10)
    in_top = bbox[3] <= top_limit
    in_bottom = bbox[1] >= page_h - 60 and bbox[3] >= page_h - 28
    return in_top or in_bottom


def _is_math_fragment_line(s: str) -> bool:
    """短行是否像公式碎片，而不是普通关键词或断行后的短词。"""
    s = s.strip()
    if not s:
        return False
    if re.search(r'[0-9\u0370-\u03ff\ue000-\uf8ff∈∑∏∫∞≈≤≥→←↦∂∇√±×^_{}|/]', s):
        return True
    return bool(re.fullmatch(r'[A-Z][A-Za-z0-9]{0,5}', s)
                or re.fullmatch(r'[a-z]', s))


def _drawing_rects(page):
    """返回页面中可见的矢量路径 bbox；忽略白底等不可见路径。"""
    rects = []
    try:
        drawings = page.get_drawings()
    except Exception:
        return rects
    for d in drawings:
        try:
            r = pymupdf.Rect(d['rect'])
        except Exception:
            continue
        if r.is_empty or r.is_infinite or r.width <= 0 or r.height <= 0:
            continue
        fill = d.get('fill')
        color = d.get('color')
        white_fill = (fill is not None and len(fill) >= 3
                      and min(fill[:3]) > 0.97)
        white_stroke = (color is not None and len(color) >= 3
                        and min(color[:3]) > 0.97)
        if (fill is None or white_fill) and (color is None or white_stroke):
            continue
        rects.append(r)
    return rects


def _same_rect(a, b, tol=0.35):
    return (abs(a.x0 - b.x0) <= tol and abs(a.y0 - b.y0) <= tol
            and abs(a.x1 - b.x1) <= tol and abs(a.y1 - b.y1) <= tol)


def _dedupe_rects(rects):
    out = []
    for r in rects:
        if not any(_same_rect(r, q) for q in out):
            out.append(pymupdf.Rect(r))
    return out


def _block_spans(block):
    spans = []
    for ln in block.get('lines', []):
        for sp in ln.get('spans', []):
            tx = sp.get('text', '')
            if tx.strip():
                spans.append((pymupdf.Rect(sp['bbox']), tx))
    return spans


def _looks_like_table_block(block, fs):
    """根据同一视觉行内的大间距列单元识别无边框/半无边框表格块。"""
    spans = _block_spans(block)
    if len(spans) < 4:
        return False
    rows = []
    for r, tx in sorted(spans, key=lambda z: (z[0].y0, z[0].x0)):
        cy = (r.y0 + r.y1) / 2
        row = None
        for cand in rows:
            if abs(cy - cand['cy']) < fs * 0.68:
                row = cand
                break
        if row is None:
            row = {'cy': cy, 'spans': []}
            rows.append(row)
        row['spans'].append((r, tx))

    wide_rows = 0
    max_gap = 0.0
    for row in rows:
        cells = sorted(row['spans'], key=lambda z: z[0].x0)
        gaps = [b.x0 - a.x1 for (a, _), (b, _) in zip(cells, cells[1:])]
        row_max = max(gaps, default=0.0)
        max_gap = max(max_gap, row_max)
        if row_max > fs * 3.0:
            wide_rows += 1
    return wide_rows >= 2 and max_gap > fs * 3.2


def _mark_formula_regions(blocks, page_w):
    """给公式块及邻近碎片块加保护标记。"""
    for b in blocks:
        t = join_block_text(b['text'])
        b['formula_anchor'] = bool(
            b.get('formula_tokens')
            or re.search(r'[\ue000-\uf8ff]', t)
            or classify.looks_like_equation(t)
            or classify.is_pseudocode(t)
            or classify.mathy(t)
        )

    anchors = [b for b in blocks if b.get('formula_anchor')]
    mid = page_w / 2
    left_col = sum(1 for b in blocks
                   if (b['bbox'][0] + b['bbox'][2]) / 2 < page_w * 0.45)
    right_col = sum(1 for b in blocks
                    if (b['bbox'][0] + b['bbox'][2]) / 2 > page_w * 0.55)
    two_col = left_col >= 4 and right_col >= 4

    def side(rect):
        if rect.x0 < mid < rect.x1:
            return 0
        return -1 if (rect.x0 + rect.x1) / 2 < mid else 1

    for b in blocks:
        if b.get('formula_anchor'):
            b['formula_like'] = True
            continue
        t = join_block_text(b['text']).strip()
        if not t or len(t) > 48 or re.search(r'[.!?。！？]\s*\S', t):
            continue
        br = pymupdf.Rect(b['bbox'])
        fs = max(b.get('size', 10.0), 1.0)
        for a in anchors:
            ar = pymupdf.Rect(a['bbox'])
            ygap = max(0.0, ar.y0 - br.y1, br.y0 - ar.y1)
            xgap = max(0.0, ar.x0 - br.x1, br.x0 - ar.x1)
            same_col = (not two_col or side(br) == 0 or side(ar) == 0
                        or side(br) == side(ar))
            if (same_col and ygap <= max(12.0, fs * 1.9)
                    and xgap <= page_w * 0.25):
                b['formula_like'] = True
                break


def _is_formula_affix(tx):
    """判断紧贴数学字形的短文本是否属于同一个行内公式片段。"""
    if not tx or tx[0].isspace():
        return False
    s = tx.strip()
    if not s or s[0] in "'’":
        return False
    return (len(s) <= 14
            and bool(re.fullmatch(r'[a-z][A-Za-z0-9,]*', s)))


def _inline_formula_parts(block, fs, page_drawings):
    """把文本块中的矢量数学字形按视觉行和位置分组，返回占位符文本与 token。"""
    spans = []
    for ln in block.get('lines', []):
        for sp in ln.get('spans', []):
            tx = sp.get('text', '')
            if tx:
                spans.append((pymupdf.Rect(sp['bbox']), tx))
    if not spans:
        return '', []

    bb = pymupdf.Rect(block['bbox'])
    draws = []
    for r in page_drawings:
        if r.width > max(26.0, fs * 3.0) or r.height > max(17.0, fs * 2.0):
            continue
        if r.x1 < bb.x0 - 2 or r.x0 > bb.x1 + 2:
            continue
        if r.y1 < bb.y0 - 2 or r.y0 > bb.y1 + 2:
            continue
        draws.append(r)

    # PDF 可能把一条视觉行拆成多个 line/span，先按纵向中心重新归并。
    rows = []
    for r, tx in sorted(spans, key=lambda z: (z[0].y0, z[0].x0)):
        cy = (r.y0 + r.y1) / 2
        row = None
        best = 1e9
        for cand in rows:
            dy = abs(cy - cand['cy'])
            if dy < fs * 0.68 and dy < best:
                row, best = cand, dy
        if row is None:
            row = {'cy': cy, 'spans': [], 'draws': []}
            rows.append(row)
        row['spans'].append((r, tx))
        weights = [(q.y0 + q.y1) * 0.5 * (len(t) + 1) for q, t in row['spans']]
        total = sum(len(t) + 1 for _, t in row['spans'])
        row['cy'] = sum(weights) / total
    rows.sort(key=lambda x: x['cy'])

    if not rows:
        return '', []
    for r in draws:
        cy = (r.y0 + r.y1) / 2
        row = min(rows, key=lambda x: abs(x['cy'] - cy))
        if abs(row['cy'] - cy) <= fs * 1.12:
            row['draws'].append(r)

    lines = []
    tokens = []
    token_no = 0
    for row in rows:
        elems = ([{'kind': 'text', 'rect': r, 'text': tx}
                  for r, tx in row['spans']]
                 + [{'kind': 'draw', 'rect': r} for r in row['draws']])
        elems.sort(key=lambda x: (x['rect'].x0, x['rect'].y0))

        seq, run = [], []

        def flush_run():
            nonlocal run
            if not run:
                return
            r = pymupdf.Rect(run[0])
            for q in run[1:]:
                r |= q
            seq.append({'kind': 'formula', 'rect': r})
            run = []

        for e in elems:
            if e['kind'] == 'draw':
                if run and e['rect'].x0 - max(q.x1 for q in run) > max(3.0, fs * 0.9):
                    flush_run()
                run.append(e['rect'])
            else:
                flush_run()
                seq.append(e)
        flush_run()

        # 把公式前后紧贴且无空格的变量名/下标并入同一公式片段。
        i = 0
        while i + 1 < len(seq):
            a, b = seq[i], seq[i + 1]
            gap = b['rect'].x0 - a['rect'].x1
            if (a['kind'] == 'text' and b['kind'] == 'formula'
                    and gap <= fs * 0.28 and _is_formula_affix(a['text'])):
                b['rect'] |= a['rect']
                seq.pop(i)
                if i:
                    i -= 1
                continue
            if (a['kind'] == 'formula' and b['kind'] == 'text'
                    and gap <= fs * 0.28 and _is_formula_affix(b['text'])):
                a['rect'] |= b['rect']
                seq.pop(i + 1)
                continue
            i += 1

        out = ''
        last = None
        last_kind = None
        for it in seq:
            r = it['rect']
            next_text = it.get('text', '') if it['kind'] == 'text' else ''
            if out and not out[-1].isspace() and last is not None:
                gap = r.x0 - last.x1
                if (gap > max(1.0, fs * 0.12)
                        and (not next_text or next_text[0] not in NO_LINE_START)
                        and out[-1] not in NO_LINE_END):
                    out += ' '
            if it['kind'] == 'formula':
                token_no += 1
                name = f'F{token_no}'
                out += f'[[{name}]]'
                tokens.append((name, pymupdf.Rect(r)))
                last_kind = 'formula'
            else:
                if (last_kind == 'formula'
                        and re.match(r'^(?:st|nd|rd|th)\b', it['text'], re.I)):
                    out += '-'
                out += it['text']
                last_kind = 'text'
            last = r
        out = re.sub(r'\s+', ' ', out).strip()
        out = re.sub(r'\s+([,.;:!?])', r'\1', out)
        if out:
            lines.append(out)
    return '\n'.join(lines), tokens


def _merge_title_blocks(blks, page_w):
    """把页面顶部居中、被拆成多行的大字号标题合并成一个块整句翻译。"""
    if not blks:
        return blks
    sizes = sorted(b['size'] for b in blks)
    med = sizes[len(sizes) // 2]
    big = [b for b in blks
           if b['size'] >= max(14.0, med * 1.5)
           and abs((b['bbox'][0] + b['bbox'][2]) / 2 - page_w / 2) < page_w * 0.12]
    if len(big) < 2:
        return blks
    big.sort(key=lambda b: b['bbox'][1])
    big_ids = {id(b) for b in big}
    out = [b for b in blks if id(b) not in big_ids]
    groups = []
    for b in big:
        if groups and b['bbox'][1] - groups[-1][-1]['bbox'][3] < 8:
            groups[-1].append(b)
        else:
            groups.append([b])
    for g in groups:
        if len(g) == 1:
            out.append(g[0])
            continue
        out.append({
            'bbox': (min(x['bbox'][0] for x in g), min(x['bbox'][1] for x in g),
                     max(x['bbox'][2] for x in g), max(x['bbox'][3] for x in g)),
            'text': ' '.join(x['text'].strip() for x in g),
            'size': max(x['size'] for x in g), 'rot': False,
            'rich_text': ' '.join(x['text'].strip() for x in g),
            'formula_tokens': [], 'holes': False, 'table_like': False,
        })
    return out


def extract_page_blocks(page) -> tuple[list[Block], Counter]:
    """抽取一页的富文本块（含行内公式占位符、表格/公式/页眉标记）并返回页边块频率。"""
    page_drawings = _dedupe_rects(_drawing_rects(page))
    blks, freq = [], Counter()
    for block in page.get_text("dict").get("blocks", []):
        if block.get("type") != 0:
            continue
        lines = block.get("lines", [])
        txt = "\n".join(
            "".join(s.get("text", "") for s in ln.get("spans", []))
            for ln in lines)
        if not txt.strip():
            continue
        sizes = [s.get("size", 10) for ln in lines
                 for s in ln.get("spans", []) if s.get("text", "").strip()]
        fs = sum(sizes) / len(sizes) if sizes else 10.0
        rot = any(abs(ln.get("dir", (1, 0))[0] - 1) > 0.05 for ln in lines)
        line_texts = [
            "".join(s.get("text", "") for s in ln.get("spans", [])).strip()
            for ln in lines
        ]
        short_lines = [x for x in line_texts[:-1] if 0 < len(x) <= 13]
        holes = (len(short_lines) >= 2
                 and any(_is_math_fragment_line(x) for x in short_lines))
        rich_text, formula_tokens = _inline_formula_parts(
            block, fs, page_drawings)
        blks.append({
            'bbox': tuple(block['bbox']), 'text': txt, 'size': fs,
            'rot': rot, 'holes': holes, 'rich_text': rich_text,
            'formula_tokens': formula_tokens,
            'table_like': (not formula_tokens
                           and _looks_like_table_block(block, fs)),
        })

    _mark_formula_regions(blks, page.rect.width)
    blks = _merge_title_blocks(blks, page.rect.width)
    for block in blks:
        block['running_margin'] = is_running_margin(
            block['bbox'], block.get('size', 10.0), page.rect.height)
        key = re.sub(r'\s+', '', block['text'])
        # 页眉页脚频率只能统计页边块；正文中重复出现的短词不是页眉。
        if block['running_margin'] and 0 < len(key) <= 160:
            freq[key] += 1
    return blks, freq


def extract(doc) -> list[Page]:
    """抽取整篇 PDF，返回 {'no','w','h','blocks'} 列表，剔除跨页重复页眉页脚。"""
    raw_pages, freq = [], Counter()
    for pno in range(doc.page_count):
        page = doc[pno]
        blks, page_freq = extract_page_blocks(page)
        raw_pages.append((pno, page, blks))
        freq.update(page_freq)

    thr = max(3, int(doc.page_count * 0.4))
    headers = {k for k, v in freq.items() if v >= thr}
    if headers:
        print(f"  剔除页眉页脚 {len(headers)} 种：{'、'.join(list(headers)[:5])}")

    out = []
    for pno, page, blks in raw_pages:
        keep = [b for b in blks
                if not (b.get('running_margin')
                        and re.sub(r'\s+', '', b['text']) in headers)]
        out.append({'no': pno, 'w': page.rect.width,
                    'h': page.rect.height, 'blocks': keep})
    return out
