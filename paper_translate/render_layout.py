# -*- coding: utf-8 -*-
"""C：原版式对照 PDF 渲染（左原文页 / 右译文页，公式矢量原位贴回）。"""
import os
import re
from collections import Counter

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from . import classify, extract
from .formula import FORMULA_MARK_RE, accepted_translation, to_sentinels
from .models import CJK, LAT, NO_LINE_START, NO_LINE_END
from .translate.base import bad_translation
from .translate.cache import make_key

FONT_CANDIDATES = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc",
                   r"C:\Windows\Fonts\simhei.ttf"]


def _pick_font():
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def _plain_units(text, fs, font_obj):
    units = []
    token_re = re.compile(
        r'[A-Za-z0-9]+(?:[./_-][A-Za-z0-9]+)*|[ \t\r\n]+|.')
    for part in token_re.findall(text):
        if part.isspace():
            units.append({'kind': 'space', 'text': ' ',
                          'width': font_obj.text_length(' ', fontsize=fs)})
        else:
            units.append({
                'kind': 'text', 'text': part,
                'width': font_obj.text_length(part, fontsize=fs),
            })
    return units


def _rich_units(text, token_map, fs, orig_fs, font_obj):
    """把含 [[Fn]] 的译文拆成文本/公式单元；公式 token 缺失返回 None。"""
    units, pos = [], 0
    for m in FORMULA_MARK_RE.finditer(text):
        if m.start() > pos:
            units.extend(_plain_units(text[pos:m.start()], fs, font_obj))
        name = f'F{m.group(1)}'
        src_rect = token_map.get(name)
        if src_rect is None:
            return None
        src_rect = pymupdf.Rect(src_rect)
        scale = fs / max(orig_fs, 1.0)
        pad = max(0.60, fs * 0.10)
        units.append({
            'kind': 'formula', 'name': name, 'src': src_rect,
            'width': src_rect.width * scale + pad * 2,
            'height': src_rect.height * scale, 'pad': pad,
        })
        pos = m.end()
    if pos < len(text):
        units.extend(_plain_units(text[pos:], fs, font_obj))

    compact = []
    for i, u in enumerate(units):
        if u['kind'] == 'space':
            prev_is_formula = i > 0 and units[i - 1]['kind'] == 'formula'
            next_is_formula = i + 1 < len(units) and units[i + 1]['kind'] == 'formula'
            if prev_is_formula or next_is_formula:
                # 公式本身已有小量内边距，这里保留更窄的间隔，避免与文字挤在一起
                u['width'] = max(0.5, fs * 0.11)
        compact.append(u)
    return compact


def _trim_line_spaces(line):
    while line and line[0]['kind'] == 'space':
        line.pop(0)
    while line and line[-1]['kind'] == 'space':
        line.pop()
    return line


def _line_width(line):
    return sum(u['width'] for u in line)


def _wrap_rich_units(units, max_width):
    """按宽度折行，处理避头尾；单个单元超宽返回 None。"""
    lines, cur = [], []
    for u in units:
        if u['kind'] == 'space':
            if cur:
                cur.append(u)
            continue
        if u['width'] > max_width + 0.5:
            return None

        cur = _trim_line_spaces(cur)
        if cur and _line_width(cur) + u['width'] > max_width + 0.35:
            moved = []
            is_no_start = (u['kind'] == 'text' and len(u['text']) == 1
                           and u['text'] in NO_LINE_START)
            if is_no_start and len(cur) > 1:
                moved.insert(0, cur.pop())
                cur = _trim_line_spaces(cur)
            elif cur and cur[-1]['kind'] == 'text' and cur[-1]['text'] in NO_LINE_END:
                moved.insert(0, cur.pop())
                cur = _trim_line_spaces(cur)
            if cur:
                lines.append(cur)
            cur = moved + [u]
        else:
            cur.append(u)
    cur = _trim_line_spaces(cur)
    if cur:
        lines.append(cur)
    return lines


def _plan_rich_layout(text, token_map, width, height, base_fs, orig_fs, font_obj):
    """从 base_fs 逐步缩小到 4.8，找到能排入宽高的方案；不行返回 None。"""
    start = min(max(base_fs * 0.96, 5.0), 36.0)
    fs = start
    while fs >= 4.8:
        units = _rich_units(text, token_map, fs, orig_fs, font_obj)
        if units is not None:
            lines = _wrap_rich_units(units, max(2.0, width - 1.0))
            leading = max(fs * 1.18, fs + 1.9)
            if lines is not None and len(lines) * leading <= height + 0.5:
                return {'fs': fs, 'leading': leading, 'lines': lines}
        fs -= 0.25
    return None


def _draw_rich_layout(pg, rect, plan, doc, pno, orig_fs, fontname):
    fs = plan['fs']
    leading = plan['leading']
    y = rect.y0 + 0.2
    for line in plan['lines']:
        x = rect.x0 + 0.4
        baseline = y + (leading - fs) / 2 + fs * 0.86
        for u in line:
            if u['kind'] == 'space':
                x += u['width']
                continue
            if u['kind'] == 'text':
                pg.insert_text((x, baseline), u['text'], fontsize=fs,
                               fontname=fontname, color=(0, 0, 0), overlay=True)
                x += u['width']
                continue

            scale = fs / max(orig_fs, 1.0)
            src = u['src']
            core_w = src.width * scale
            core_h = src.height * scale
            dx = x + u['pad']
            dst = pymupdf.Rect(
                dx,
                y + (leading - core_h) / 2,
                dx + core_w,
                y + (leading - core_h) / 2 + core_h,
            )
            pg.show_pdf_page(dst, doc, pno, clip=src,
                             keep_proportion=False, overlay=True)
            x += u['width']
        y += leading


def _is_ref_head(pi, b, region):
    """判断是否参考文献标题块本身（旧 id(b) != ref_id 守卫语义）。"""
    ref_id = region.get('ref_block_id')
    if ref_id is None:
        return False
    if id(b) == ref_id:
        return True
    ref_page = region.get('ref_page')
    ref_bbox = region.get('ref_bbox')
    if (ref_page is not None and ref_bbox is not None
            and pi == ref_page and tuple(b.get('bbox', ())) == tuple(ref_bbox)):
        return True
    return False


def layout_translate(doc, cache, out_path, *, engine, apply_terms) -> bool:
    """原版式对照：每页左=原文页，右=同版式译文页（图表原样保留，英文块原位替换）。"""
    font = _pick_font()
    if not font:
        print("  原版式对照失败：未找到中文字体")
        return False

    pages_blocks, freq = [], Counter()
    for pno in range(doc.page_count):
        blks, page_freq = extract.extract_page_blocks(doc[pno])
        pages_blocks.append(blks)
        freq.update(page_freq)

    thr = max(3, int(doc.page_count * 0.4))
    headers = {k for k, v in freq.items() if v >= thr}

    region = classify.locate_ref_region_blocks(
        pages_blocks, [doc[i].rect.width for i in range(doc.page_count)])

    pending, seen = [], set()
    for pi, blks in enumerate(pages_blocks):
        page_h = doc[pi].rect.height
        page_w = doc[pi].rect.width
        for b in blks:
            b['skip'] = True
            k = re.sub(r'\s+', '', b['text'])
            t = extract.join_block_text(b['text'])
            rich = b.get('rich_text') or t
            use_formula_tokens = bool(b.get('formula_tokens'))
            if use_formula_tokens:
                rich = extract.join_block_text(rich)
            is_running_margin = extract.is_running_margin(
                b['bbox'], b.get('size', 10.0), page_h)
            is_head = _is_ref_head(pi, b, region)
            if not is_head and (classify.in_ref_block(pi, b, region, page_w)
                                or classify.looks_like_ref(t)):
                continue                              # 参考文献条目
            if not is_head and is_running_margin:
                continue                              # 页眉、页脚和页码
            if not is_head and b.get('table_like'):
                continue                              # 表格单元保持原版式
            if not is_head and (k in headers or len(t) < 2 or b.get('rot')):
                continue
            if re.match(r'^\[?\d{1,2}[\]\.]?$', t):
                continue
            # 编号公式、算法伪代码不机翻
            if not is_head and (classify.looks_like_equation(t)
                                or classify.is_pseudocode(t)):
                continue
            # 独立公式的碎片块保留原文；带矢量行内公式的正文仍走占位符翻译
            if b.get('formula_like') and not use_formula_tokens:
                continue
            # 旧安全网：检测到行内空洞但没成功抽出任何公式时，禁止硬翻
            if b.get('holes') and not use_formula_tokens:
                continue
            first = b['text'].split('\n')[0].strip()
            if classify.HEAD_LINE.match(first):        # 去掉误并入的孤立字母（首字下沉）
                b['text'] = first
                t = first
            c, l = len(CJK.findall(t)), len(LAT.findall(t))
            if c and c / (c + l) > 0.15:          # 原文已是中文 → 不覆盖
                continue
            plain_prose = FORMULA_MARK_RE.sub(' ', rich)
            if use_formula_tokens and len(LAT.findall(plain_prose)) < 10:
                continue
            if l < 3 or classify.is_formula_junk(t) or classify.is_formula_junk(b['text']):
                continue
            if not use_formula_tokens and classify.mathy(t):
                continue
            # 符号开头是公式碎片；小写开头且很短是断句碎片 → 保留原文
            if t[0] in '+−-=∈∑≈≤≥×·^_':
                continue
            if not use_formula_tokens and t[0].islower() and len(t) < 60:
                continue
            b['skip'] = False
            src_text = to_sentinels(rich) if use_formula_tokens else t
            b['translate_src'] = src_text
            h = make_key(src_text, engine.provider)
            b['key'] = h
            if bad_translation(cache.get(h)):
                cache.pop(h, None)
            if h not in cache and h not in seen:
                seen.add(h)
                pending.append((h, src_text))

    print(f"  原版式对照：{doc.page_count} 页，文本块待译 {len(pending)} 个")
    if pending:
        results = engine.translate_pending(pending)
        fail = sum(1 for v in results.values() if not v)
        if fail:
            print(f"    有 {fail} 块未译成（保留英文原文）")

    out = pymupdf.open()
    font_obj = pymupdf.Font(fontfile=font)
    unfit = invalid_formula = 0
    try:
        for pno in range(doc.page_count):
            src = doc[pno]
            w, h = src.rect.width, src.rect.height
            pg = out.new_page(width=w * 2, height=h)
            pg.show_pdf_page(pymupdf.Rect(0, 0, w, h), doc, pno)
            pg.show_pdf_page(pymupdf.Rect(w, 0, w * 2, h), doc, pno)
            pg.insert_font(fontname="hzcjk", fontfile=font)
            pg.draw_line(pymupdf.Point(w, 0), pymupdf.Point(w, h),
                         color=(0.72, 0.72, 0.72), width=0.8)
            for b in pages_blocks[pno]:
                if b.get('skip'):
                    continue
                txt = cache.get(b.get('key'), '')
                if not txt:
                    continue
                x0, y0, x1, y1 = b['bbox']
                r = pymupdf.Rect(x0 + w - 1, y0 - 1, x1 + w + 1, y1 + 1.5)
                token_map = dict(b.get('formula_tokens') or [])
                if token_map:
                    txt = accepted_translation(
                        to_sentinels(b.get('rich_text', '')),
                        to_sentinels(txt))
                    if not txt:
                        invalid_formula += 1
                        continue
                txt = apply_terms(txt)
                plan = _plan_rich_layout(
                    txt, token_map, r.width, r.height,
                    b['size'], b['size'], font_obj)
                if plan is None:
                    unfit += 1
                    continue
                pg.draw_rect(r, color=None, fill=(1, 1, 1), overlay=True)
                _draw_rich_layout(pg, r, plan, doc, pno, b['size'], "hzcjk")
        if invalid_formula:
            print(f"    有 {invalid_formula} 块译文未通过公式占位符校验，保留英文原文")
        if unfit:
            print(f"    有 {unfit} 块因空间不足无法排入原位，保留英文原文")
        # 源 PDF 的 CMap 可能不完整，子集化时关掉 mupdf 错误输出避免误报
        old_errors = pymupdf.TOOLS.mupdf_display_errors()
        try:
            pymupdf.TOOLS.mupdf_display_errors(False)
            out.subset_fonts()
        finally:
            pymupdf.TOOLS.mupdf_display_errors(old_errors)
        out.save(out_path, garbage=3, deflate=True)
    finally:
        out.close()
    return True
