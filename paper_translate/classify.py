# -*- coding: utf-8 -*-
"""A：语言/公式/参考文献区判定。"""
import re

from .models import CJK, LAT, Block, Page, Paragraph, RefInfo

REF_ITEM = re.compile(r'^\s*\[\d{1,3}\]')
REF_TITLE = re.compile(r'^(参考文献|REFERENCES?|Bibliography)$', re.I)
REF_MARK = re.compile(r'\[(J|M|R|C|D|N|S|P|Z|G|A|EB/OL|J/OL|C/OL|M/OL|DB/OL)\]')
DOIISH = re.compile(r'(kns\.cnki\.net|doi\.org|10\.\d{4,}/)')
DOI_LEAD = re.compile(r'^(doi\s*[:：]\s*|https?://(?:dx\.)?doi\.org/|10\.\d{4,}/)', re.I)
BIO_HINT = re.compile(
    r'\b(received the|received his|received her|was born in)\b', re.I)
MATHISH = re.compile(r'[∈∑∏∫∞≈≤≥→←↦∂∇√±×^_{}|]')
EQ_END = re.compile(r'\(\d{1,2}\)\s*$')
ALGO_HEAD = re.compile(r'^(Algorithm\s*\d|算法\s*\d)', re.I)
PSEUDO_LINE = re.compile(r'^\d+\s*:\s')
HEAD_LINE = re.compile(r'^(?:[IVXLC]{1,5}|[A-Z])\.\s+[A-Z][A-Za-z\- ]{2,}$')
REF_ENTRY = re.compile(r'^\[\d{1,2}\]')
REF_HEAD = ('REFERENCES', 'REFERENCE', 'BIBLIOGRAPHY', '参考文献')
REF_HEAD_START = re.compile(
    r'^(?:REFERENCES?|BIBLIOGRAPHY|参考文献)(?=$|[\s(:：])', re.I)


def kind_of(t: str) -> str:
    """段落语言判定：返回 'zh'、'en' 或 'skip'。"""
    c = len(CJK.findall(t))
    l = len(LAT.findall(t))
    if c + l < 12:
        return 'skip'
    if c > 0 and c / (c + l) > 0.15:
        return 'zh'
    if l < 15:
        return 'skip'
    if len(re.findall(r'[A-Za-z]{3,}', t)) < 5 and not re.search(r'[.,;:]', t):
        return 'skip'
    return 'en'


def looks_like_ref(t: str) -> bool:
    """单段特征判定：像参考文献条目。"""
    s = t.strip()
    if REF_ITEM.match(s):
        return True
    if REF_MARK.search(s):
        return True
    # 只在短小且以 DOI/链接开头时按文献条目保护，避免整段误判
    return bool(DOIISH.search(s) and len(s) <= 180 and DOI_LEAD.match(s))


def is_formula_junk(t: str) -> bool:
    """判断是否为 PDF 公式被拆成单字符后的碎片块。"""
    s = re.sub(r'\s+', ' ', t).strip()
    if len(s) < 4:
        return True
    if len(CJK.findall(s)) >= 4:      # 有足够中文，是正文
        return False
    toks = s.split()
    if len(toks) < 3:
        return False
    # 参考文献里作者缩写多，短词占比也可能很高；长块不能按公式碎片丢弃。
    if len(s) > 120 and len(toks) >= 8:
        return False
    short = sum(1 for x in toks if len(x) <= 2)
    return short / len(toks) > 0.55


def looks_like_equation(s: str) -> bool:
    """独立公式（以 (n) 结尾）或等式块。"""
    s = re.sub(r'\s+', ' ', s).strip()
    if not s:
        return False
    if EQ_END.search(s) and len(s) < 200:
        return True
    if '=' in s and len(s) < 160 and not re.search(r'[.!?]\s', s + ' '):
        return True
    return False


def is_pseudocode(s: str) -> bool:
    """算法标题行、带行号的伪代码、nIterations/nStars 变量说明。"""
    return bool(ALGO_HEAD.match(s) or PSEUDO_LINE.match(s)
                or re.match(r'^\s*(?:nIterations|nStars)\s*[:=]', s))


def mathy(t: str) -> bool:
    """公式/数学符号密度高的块。"""
    s = re.sub(r'\s+', '', t)
    if len(s) < 10:
        return False
    m = len(MATHISH.findall(t))
    if m < 2:
        return False
    # 只看真正的数学运算符号，不能把年份、项目号、DOI 里的数字当公式。
    return m / len(s) > 0.06 and (m >= 3 or len(s) < 80)


def locate_ref_region_paras(pages: list[Page]) -> RefInfo:
    """段落级定位参考文献区与作者简介区，返回 {'ref_pos','ref_bbox','bio_page','bio_bbox'}。"""
    ref_pos = ref_bbox = None
    for pg in pages:
        for idx, para in enumerate(pg['paras']):
            t = para['text']
            if (REF_TITLE.match(re.sub(r'\s+', '', t))
                    or REF_HEAD_START.match(t.strip())):
                ref_pos = (pg['no'], idx)
                ref_bbox = para.get('bbox')
                break
        if ref_pos is not None:
            break

    if ref_pos is None:
        for pg in reversed(pages):
            if not pg['paras']:
                continue
            hits = sum(1 for para in pg['paras']
                       if looks_like_ref(para['display']))
            if hits >= max(3, len(pg['paras']) * 0.5):
                ref_pos = (pg['no'], 0)
            else:
                break

    # 参考文献后的作者简介应恢复翻译。
    bio_page = bio_bbox = None
    if ref_pos is not None:
        for pg in pages[ref_pos[0]:]:
            for idx, para in enumerate(pg['paras']):
                if pg['no'] == ref_pos[0] and idx == ref_pos[1]:
                    continue
                t = para['text']
                if (not REF_ENTRY.match(t) and not looks_like_ref(t)
                        and BIO_HINT.search(t)):
                    bio_page, bio_bbox = pg['no'], para.get('bbox')
                    break
            if bio_page is not None:
                break
    return {'ref_pos': ref_pos, 'ref_bbox': ref_bbox,
            'bio_page': bio_page, 'bio_bbox': bio_bbox}


def in_ref_para(pg: Page, idx: int, para: Paragraph, ref_info: RefInfo) -> bool:
    """判断段落是否属于参考文献区（作者简介区返回 False）。"""
    ref_pos = ref_info.get('ref_pos')
    if ref_pos is None:
        return False
    ref_bbox = ref_info.get('ref_bbox')
    bio_page = ref_info.get('bio_page')
    bio_bbox = ref_info.get('bio_bbox')
    bbox = para.get('bbox')
    if bio_page is not None:
        if pg['no'] > bio_page:
            return False
        if pg['no'] == bio_page and bbox and bio_bbox:
            same_side = not (bbox[2] < bio_bbox[0] - 5
                             or bbox[0] > bio_bbox[2] + 5)
            if same_side and bbox[1] >= bio_bbox[1] - 1:
                return False
    if pg['no'] < ref_pos[0]:
        return False
    if pg['no'] > ref_pos[0]:
        return True
    if not bbox or not ref_bbox:
        return idx >= ref_pos[1]
    half = pg['width'] * 0.5
    same_side = not (bbox[2] < ref_bbox[0] - 5
                     or bbox[0] > ref_bbox[2] + 5)
    if same_side and bbox[1] >= ref_bbox[1] - 1:
        return True
    # 双栏论文先左后右；若参考文献标题在左栏底部，右栏全部属于文献区。
    return (ref_bbox[0] + ref_bbox[2]) / 2 < half <= bbox[0]


def locate_ref_region_blocks(pages_blocks: list[list[Block]], page_widths: list[float]) -> RefInfo:
    """块级定位参考文献区，返回 {'ref_page','ref_bbox','ref_block_id','bio_page','bio_bbox'}。"""
    from .extract import join_block_text
    ref_page = ref_bbox = ref_id = None
    for pi, blks in enumerate(pages_blocks):
        for b in blks:
            head_txt = join_block_text(b['text']).strip()
            head_compact = re.sub(r'\s+', '', b['text']).upper()
            if head_compact in REF_HEAD or REF_HEAD_START.match(head_txt):
                ref_page, ref_bbox, ref_id = pi, b['bbox'], id(b)
                break
        if ref_page is not None:
            break

    # 参考文献结束后常有作者简介；作者简介应恢复翻译，不能跟着参考文献一起跳过。
    bio_page = bio_bbox = None
    if ref_page is not None:
        for pi in range(ref_page, len(pages_blocks)):
            for b in pages_blocks[pi]:
                if pi == ref_page and id(b) == ref_id:
                    continue
                t = join_block_text(b['text'])
                if (not REF_ENTRY.match(t) and not looks_like_ref(t)
                        and BIO_HINT.search(t)):
                    bio_page, bio_bbox = pi, b['bbox']
                    break
            if bio_page is not None:
                break
    return {'ref_page': ref_page, 'ref_bbox': ref_bbox, 'ref_block_id': ref_id,
            'bio_page': bio_page, 'bio_bbox': bio_bbox}


def in_ref_block(pi: int, block: Block, region: RefInfo, page_width: float) -> bool:
    """块级判断：参考文献条目（含 REF_ENTRY 匹配）且非标题块本身为 True。"""
    from .extract import join_block_text
    ref_id = region.get('ref_block_id')
    if ref_id is not None and id(block) == ref_id:
        return False
    t = join_block_text(block['text'])
    ref_page = region.get('ref_page')
    if ref_page is None:
        return bool(REF_ENTRY.match(t))
    bbox = block['bbox']
    if region.get('bio_page') is not None:
        bio_page = region['bio_page']
        bio_bbox = region['bio_bbox']
        if pi > bio_page:
            return False
        if pi == bio_page:
            same_side = not (bbox[2] < bio_bbox[0] - 5
                             or bbox[0] > bio_bbox[2] + 5)
            if same_side and bbox[1] >= bio_bbox[1] - 1:
                return False
    if pi > ref_page:
        return True
    if pi < ref_page:
        return False
    ref_bbox = region['ref_bbox']
    same_side = not (bbox[2] < ref_bbox[0] - 5
                     or bbox[0] > ref_bbox[2] + 5)
    if same_side and bbox[1] >= ref_bbox[1] - 1:
        return True
    half = page_width * 0.5
    in_region = (ref_bbox[0] + ref_bbox[2]) / 2 < half <= bbox[0]
    return in_region or bool(REF_ENTRY.match(t))
