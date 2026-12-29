# -*- coding: utf-8 -*-
"""B：术语表加载与替换。桩文件，由 B 实现。"""


def load_glossary(path: str | None = None) -> list[tuple[str, str]]:
    """读取术语表（保序）：None 用包内 glossary/terms_zh.json；支持 {"terms": {误译:正译}} 与 {"terms": [[a,b],...]}。"""
    raise NotImplementedError


def apply_terms(text: str, terms: list[tuple[str, str]]) -> str:
    """按顺序把术语表中的误译替换为正译。"""
    raise NotImplementedError
