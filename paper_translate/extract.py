# -*- coding: utf-8 -*-
"""A：PDF 文本块抽取。桩文件，由 A 实现。"""
from collections import Counter

from .models import Block, BBox, Page


def join_block_text(raw: str) -> str:
    """合并文本块内的断行：去软连字符、英文断词、折叠空白。"""
    raise NotImplementedError


def is_running_margin(bbox: BBox, size: float, page_h: float) -> bool:
    """判断块是否整块位于页眉/页脚保留带内。"""
    raise NotImplementedError


def extract_page_blocks(page) -> tuple[list[Block], Counter]:
    """抽取一页的富文本块（含行内公式占位符、表格/公式/页眉标记）并返回页边块频率。"""
    raise NotImplementedError


def extract(doc) -> list[Page]:
    """抽取整篇 PDF，返回 {'no','w','h','blocks'} 列表，剔除跨页重复页眉页脚。"""
    raise NotImplementedError
