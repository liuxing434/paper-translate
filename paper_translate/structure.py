# -*- coding: utf-8 -*-
"""A：栏序排列、段落重组、跨页续接。桩文件，由 A 实现。"""
from .models import Block, Page, Paragraph


def smart_join(a: str, b: str) -> str:
    """拼接两段文本：中文直接连，英文加空格（连字符/斜杠结尾或标点开头不加）。"""
    raise NotImplementedError


def order_blocks(blocks: list[Block], width: float, height: float | None = None) -> list[list[Block]]:
    """按栏序重排：通栏块在前，然后左栏、右栏；单栏页直接按 y。"""
    raise NotImplementedError


def merge_paragraphs(col_blocks: list[Block], page_w: float | None = None) -> list[Paragraph]:
    """把一栏内的文本块拼成逻辑段落，同时合并公式占位符映射。"""
    raise NotImplementedError


def filter_short_paras(paras: list[Paragraph]) -> list[Paragraph]:
    """过滤公式碎片段落：展示文本去空白后少于 4 字符且不含中文的段落。"""
    raise NotImplementedError


def merge_cross_page(pages: list[Page]) -> None:
    """跨页续接：上页末段未完且本页首段非新段开头时合并（原地修改）。"""
    raise NotImplementedError
