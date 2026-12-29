# -*- coding: utf-8 -*-
"""A：栏序排列、段落重组、跨页续接。"""
import re
from collections import Counter

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from .classify import REF_ITEM, is_formula_junk, looks_like_ref
from .extract import join_block_text
from .formula import FORMULA_MARK_RE, formula_refs_for_display
from .models import CJK, SENT_END, Block, Page, Paragraph

# 这些块天然是新段落的开头，遇到就强制断段
BLOCK_START = re.compile(
    r'^(摘\s*要\s*[：:]|【?Abstract】?|关键词\s*[：:]|【?Key\s*words】?|'
    r'DOI\s*[:：]|基金项目\s*[：:]|通信作者|中图分类号|收稿日期|文章编号|'
    r'图\s*\d|表\s*\d|Fig\s*\.|Table\s*\d)', re.I)
FLOAT_CAPTION = re.compile(r'^(图\s*\d|表\s*\d|Fig\s*\.|Table\s*\d)', re.I)
DOC_FOOTER = re.compile(
    r'^(基金项目|通信作者|E-?mail|收稿日期|修回日期|文章编号|网络首发|'
    r'作者简介|责任编辑|中图分类号)', re.I)


def smart_join(a: str, b: str) -> str:
    """拼接两段文本：中文直接连，英文加空格（连字符/斜杠结尾或标点开头不加）。"""
    if not a:
        return b
    if not b:
        return a
    ta, tb = a.rstrip(), b.lstrip()
    if not ta or not tb:
        return ta + tb
    if CJK.match(ta[-1]) or CJK.match(tb[0]):
        return ta + tb
    if ta.endswith(('-', '/')) or tb.startswith((',', '.', ')', ';', ':')):
        return ta + tb
    return ta + ' ' + tb


def order_blocks(blocks: list[Block], width: float, height: float | None = None) -> list[list[Block]]:
    """按栏序重排：通栏块在前，然后左栏、右栏；单栏页直接按 y。"""
    if not blocks:
        return []
    mid = width / 2
    page_h = height or max(b['bbox'][3] for b in blocks)
    center = lambda b: (b['bbox'][0] + b['bbox'][2]) / 2

    def span_like(b):
        x0, _, x1, _ = b['bbox']
        bw = x1 - x0
        crosses_mid = x0 < mid - 5 and x1 > mid + 5
        return bw > width * 0.55 or (crosses_mid and bw > width * 0.35)

    span = [b for b in blocks if span_like(b)]
    span_ids = {id(b) for b in span}
    rest = [b for b in blocks if id(b) not in span_ids]
    left_pre = [b for b in rest if center(b) < mid - 5]
    right_pre = [b for b in rest if center(b) > mid + 5]

    # 只有两侧都存在足够高的正文块，才视为真正的双栏页面。
    min_h = max(75.0, page_h * 0.09)
    tall_l = [b for b in left_pre
              if b['bbox'][3] - b['bbox'][1] >= min_h]
    tall_r = [b for b in right_pre
              if b['bbox'][3] - b['bbox'][1] >= min_h]
    two_col = bool(tall_l and tall_r)
    if not two_col:
        return [sorted(blocks, key=lambda b: (round(b['bbox'][1] / 6),
                                               b['bbox'][0]))]

    # 双栏页顶部居中的标题、作者和机构行属于通栏区，应排在正文两栏之前。
    body_top = min(b['bbox'][1] for b in tall_l + tall_r)
    promoted = [b for b in rest
                if abs(center(b) - mid) <= width * 0.09
                and b['bbox'][3] <= body_top + 6]
    promoted_ids = {id(b) for b in promoted}
    rest = [b for b in rest if id(b) not in promoted_ids]
    span.extend(promoted)

    left, right = [], []
    for b in rest:
        x0, y0, _, _ = b['bbox']
        # 只吸收垂直紧邻通栏块的居中/同左边界短尾行
        near_span = any(
            abs(x0 - s['bbox'][0]) < 8
            and y0 >= s['bbox'][1] - 2
            and y0 - s['bbox'][3] <= 18
            for s in span)
        if near_span:
            span.append(b)
        elif center(b) < mid:
            left.append(b)
        else:
            right.append(b)

    ky = lambda b: (b['bbox'][1], b['bbox'][0])
    return [sorted(span, key=ky), sorted(left, key=ky), sorted(right, key=ky)]


def _raw_para_from_block(block):
    source = join_block_text(block.get('rich_text') or block['text'])
    display = (formula_refs_for_display(source)
               if block.get('formula_tokens') else join_block_text(block['text']))
    return {'text': source, 'display': display, 'formula_tokens': {},
            'holes': bool(block.get('holes')), 'raw_only': True,
            'preserve': True, 'bbox': tuple(block['bbox']),
            'size': block.get('size', 10.0),
            'running_margin': bool(block.get('running_margin')),
            'table_like': bool(block.get('table_like')),
            'formula_like': bool(block.get('formula_like'))}


def _merge_para_blocks(blocks):
    source_parts, rich_parts = [], []
    tokens = {}
    unresolved = False
    bbox = (min(b['bbox'][0] for b in blocks),
            min(b['bbox'][1] for b in blocks),
            max(b['bbox'][2] for b in blocks),
            max(b['bbox'][3] for b in blocks))
    size = max((b.get('size', 10.0) for b in blocks), default=10.0)
    for block in blocks:
        source = join_block_text(block['text'])
        block_tokens = block.get('formula_tokens') or []
        source_parts.append(source)
        if block.get('holes') and not block_tokens:
            unresolved = True

        rich = join_block_text(block.get('rich_text') or source)
        if block_tokens:
            rename = {}
            for old_name, rect in block_tokens:
                new_name = f'F{len(tokens) + 1}'
                rename[old_name] = new_name
                tokens[new_name] = pymupdf.Rect(rect)
            rich = FORMULA_MARK_RE.sub(
                lambda m: f"[[{rename.get('F' + m.group(1), 'F' + m.group(1))}]]",
                rich)
        rich_parts.append(rich)

    source_all = source_parts[0] if source_parts else ''
    for part in source_parts[1:]:
        source_all = smart_join(source_all, part)

    if unresolved:
        return {'text': source_all, 'display': source_all, 'formula_tokens': {},
                'holes': True, 'raw_only': False, 'preserve': True,
                'bbox': bbox, 'size': size}

    if tokens:
        rich_all = rich_parts[0] if rich_parts else ''
        for part in rich_parts[1:]:
            rich_all = smart_join(rich_all, part)
        return {'text': rich_all, 'display': formula_refs_for_display(rich_all),
                'formula_tokens': tokens, 'holes': any(
                    b.get('holes') for b in blocks),
                'raw_only': False, 'preserve': False,
                'bbox': bbox, 'size': size}

    return {'text': source_all, 'display': source_all, 'formula_tokens': {},
            'holes': False, 'raw_only': False, 'preserve': False,
            'bbox': bbox, 'size': size}


def merge_paragraphs(col_blocks: list[Block], page_w: float | None = None) -> list[Paragraph]:
    """把一栏内的文本块拼成逻辑段落，同时合并公式占位符映射。"""
    if not col_blocks:
        return []
    # 栏左边界取 x0 的众数，避免个别越界块把基准带偏
    xs = Counter(round(b['bbox'][0]) for b in col_blocks)
    col_left = xs.most_common(1)[0][0]
    paras, cur = [], []

    def centered(block):
        if not page_w:
            return False
        return abs((block['bbox'][0] + block['bbox'][2]) / 2
                   - page_w / 2) <= page_w * 0.12

    def flush():
        if cur:
            paras.append(_merge_para_blocks(cur))
            cur.clear()

    for b in col_blocks:
        text = join_block_text(b['text'])
        if not text or is_formula_junk(b['text']):
            continue

        # 页眉页脚、表格单元和未识别的公式碎片单独保留，不能并入正文。
        if (b.get('running_margin') or b.get('table_like')
                or (b.get('formula_like') and not b.get('formula_tokens'))
                or (b.get('holes') and not b.get('formula_tokens'))):
            flush()
            paras.append(_raw_para_from_block(b))
            continue

        if not cur:
            cur.append(b)
            continue

        prev_block = cur[-1]
        prev = join_block_text(prev_block['text']).rstrip()
        centered_join = (
            centered(b) and centered(prev_block)
            and b['bbox'][1] - prev_block['bbox'][1]
            >= min(b.get('size', 10.0), prev_block.get('size', 10.0)) * 0.6
            and max(0.0, b['bbox'][1] - prev_block['bbox'][3])
            <= max(b.get('size', 10.0), prev_block.get('size', 10.0)) * 1.5)
        indented = (b['bbox'][0] - col_left) > 6 and not centered_join
        new_ref = bool(REF_ITEM.match(text))
        block_head = bool(BLOCK_START.match(text))
        prev_end = prev[-1] if prev else ''

        if new_ref or block_head or indented or prev_end in SENT_END:
            flush()
        cur.append(b)
    flush()
    return paras


def filter_short_paras(paras: list[Paragraph]) -> list[Paragraph]:
    """过滤公式碎片段落：展示文本去空白后少于 4 字符且不含中文的段落。"""
    return [x for x in paras
            if (len(re.sub(r'\s', '', x['display'])) >= 4
                or CJK.search(x['display']))]


def merge_cross_page(pages: list[Page]) -> None:
    """跨页续接：上页末段未完且本页首段非新段开头时合并（原地修改）。"""
    for i in range(1, len(pages)):
        prev_p, cur_p = pages[i - 1], pages[i]
        if not prev_p['paras'] or not cur_p['paras']:
            continue
        j = len(prev_p['paras']) - 1
        while j >= 0:
            tail_p = prev_p['paras'][j]
            tail_t = tail_p['text'].strip()
            if (tail_p.get('running_margin') or DOC_FOOTER.match(tail_t)
                    or FLOAT_CAPTION.match(tail_t)):
                j -= 1
                continue
            break
        if j < 0:
            continue
        tail_p = prev_p['paras'][j]
        # 段末的参考文献、表格、未抽全公式块都是硬边界，不能越过去拼接。
        if (tail_p.get('raw_only') or tail_p.get('preserve')
                or tail_p.get('formula_tokens') or tail_p.get('holes')
                or looks_like_ref(tail_t)):
            continue

        k = 0
        while k < len(cur_p['paras']):
            head_p = cur_p['paras'][k]
            head_t = head_p['text'].strip()
            if (head_p.get('running_margin') or DOC_FOOTER.match(head_t)
                    or FLOAT_CAPTION.match(head_t)):
                k += 1
                continue
            break
        if k >= len(cur_p['paras']):
            continue
        head_p = cur_p['paras'][k]
        if (head_p.get('raw_only') or head_p.get('preserve')
                or head_p.get('formula_tokens') or head_p.get('holes')
                or looks_like_ref(head_t) or BLOCK_START.match(head_t)):
            continue

        tail, head = tail_p['text'], head_p['text']
        if (len(tail) > 60 and tail[-1] not in SENT_END
                and not looks_like_ref(head)):
            joined = smart_join(tail, head)
            prev_p['paras'][j] = {
                'text': joined, 'display': joined, 'formula_tokens': {},
                'holes': False, 'raw_only': False, 'preserve': False,
                'bbox': tail_p.get('bbox'), 'size': tail_p.get('size', 10.0),
            }
            cur_p['paras'].pop(k)
