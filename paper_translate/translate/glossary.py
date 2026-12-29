# -*- coding: utf-8 -*-
"""B：术语表加载与替换。"""
import json
import sys
from importlib import resources
from pathlib import Path


def default_glossary():
    """默认术语表在包内的资源路径（paper_translate/glossary/terms_zh.json）。"""
    return resources.files('paper_translate').joinpath('glossary').joinpath('terms_zh.json')


def _parse_pairs(data, path) -> list[tuple[str, str]]:
    if not isinstance(data, dict):
        raise ValueError(f"术语表格式错误（需为 JSON 对象）：{path}")
    terms = data['terms'] if 'terms' in data else data
    if isinstance(terms, dict):
        return [(str(a), str(b)) for a, b in terms.items()]
    if isinstance(terms, list):
        pairs = []
        for item in terms:
            if not isinstance(item, (list, tuple)) or len(item) != 2:
                raise ValueError(f"术语表条目格式错误（需为 [误译, 正译]）：{path}")
            pairs.append((str(item[0]), str(item[1])))
        return pairs
    raise ValueError(f"术语表 terms 字段格式错误：{path}")


def load_glossary(path: str | None = None) -> list[tuple[str, str]]:
    """读取术语表（保序）；None 用包内 glossary/terms_zh.json。

    支持 {"terms": {"误译": "正译"}}、{"terms": [[a, b], ...]} 以及直接 {a: b}。
    显式路径不存在或 JSON 非法抛 ValueError；默认文件缺失打印警告返回 []。
    """
    if path is None:
        source = default_glossary()
        if not source.is_file():
            print(f"警告：找不到默认术语表 {source}", file=sys.stderr)
            return []
    else:
        p = Path(path)
        if not p.exists():
            raise ValueError(f"术语表文件不存在：{p}")
        source = p
    try:
        with source.open('r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        raise ValueError(f"术语表 JSON 解析失败：{source}: {e}")
    return _parse_pairs(data, source)


def apply_terms(text: str, terms: list[tuple[str, str]]) -> str:
    """按顺序把术语表中的误译替换为正译（只执行一遍）。"""
    for a, b in terms:
        text = text.replace(a, b)
    return text
