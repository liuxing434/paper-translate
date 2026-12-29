# -*- coding: utf-8 -*-
"""共享常量与数据结构（TypedDict 字段名与旧脚本 dict 键一致）。"""
import re
from typing import Any, TypedDict

BBox = tuple[float, float, float, float]

CJK = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf]')
LAT = re.compile(r'[A-Za-z]')

CHUNK = 900

SENT_END = '。！？；.!?;:'
NO_LINE_START = set('，。；：！？、）》】」』）,.!?;:')
NO_LINE_END = set('（《【「『')


class Block(TypedDict, total=False):
    """抽取阶段的文本块。"""
    bbox: BBox
    text: str
    size: float
    rot: bool
    rich_text: str
    formula_tokens: list[tuple[str, Any]]
    holes: bool
    table_like: bool
    formula_like: bool
    formula_anchor: bool
    running_margin: bool
    skip: bool
    translate_src: str
    key: str


class Paragraph(TypedDict, total=False):
    """段落重组后的逻辑段落。"""
    text: str
    display: str
    formula_tokens: dict[str, Any]
    holes: bool
    raw_only: bool
    preserve: bool
    bbox: BBox
    size: float
    running_margin: bool
    table_like: bool
    formula_like: bool


class Page(TypedDict, total=False):
    """页面结构：抽取结果为 no/w/h/blocks，重组后为 no/width/paras/items。"""
    no: int
    w: float
    h: float
    blocks: list[Block]
    width: float
    paras: list[Paragraph]
    items: list[tuple[str, Any]]


class RefInfo(TypedDict, total=False):
    """参考文献区信息：段落级用 ref_pos/ref_bbox，块级用 ref_page/ref_block_id。"""
    ref_pos: tuple[int, int] | None
    ref_bbox: BBox | None
    bio_page: int | None
    bio_bbox: BBox | None
    ref_page: int | None
    ref_block_id: int | None
