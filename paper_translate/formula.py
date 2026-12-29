# -*- coding: utf-8 -*-
"""行内公式占位符的桥接与校验（从旧脚本 port）。"""
import re
from collections import Counter

FORMULA_MARK_RE = re.compile(r'\[\[F(\d+)\]\]')
FORMULA_SENT_RE = re.compile(r'XFORMULA(\d+)X', re.I)


def to_sentinels(s: str) -> str:
    """把 [[Fn]] 标记转成送翻译用的 XFORMULAnX 哨兵。"""
    return FORMULA_MARK_RE.sub(lambda m: f'XFORMULA{m.group(1)}X', s)


def accepted_translation(src: str, out: str) -> str:
    """校验译文是否保留全部公式占位符；不通过返回空串，通过后统一回 [[Fn]]。

    同时保留旧脚本的“号星”和标点前空格修正。
    """
    if not out:
        return ''
    expected = Counter(FORMULA_SENT_RE.findall(src))
    got = Counter(FORMULA_SENT_RE.findall(out))
    if expected != got:
        return ''
    out = FORMULA_SENT_RE.sub(lambda m: f'[[F{m.group(1)}]]', out)
    out = FORMULA_MARK_RE.sub(lambda m: f'[[F{m.group(1)}]]', out)
    out = re.sub(r'\[\[F(\d+)\]\]号星', r'第 [[F\1]] 颗恒星', out)
    out = re.sub(r'\s+([，。；：！？、,.;:!?])', r'\1', out)
    return out.strip()


def formula_refs_for_display(text: str) -> str:
    """展示时把 [[Fn]] 转成 (公式 n)。"""
    return FORMULA_MARK_RE.sub(lambda m: f"(公式 {m.group(1)})", text).strip()
