# -*- coding: utf-8 -*-
"""B：翻译缓存。桩文件，由 B 实现。"""

CACHE_SCHEMA = 'v2'


def default_cache_path() -> str:
    """默认缓存路径：Windows 为 %LOCALAPPDATA%\\paper-translate\\cache.json，其他为 XDG 缓存目录。"""
    raise NotImplementedError


def make_key(src: str, provider: str = 'auto', target_lang: str = 'zh-CN') -> str:
    """缓存键：md5(f"{CACHE_SCHEMA}\\0{provider}\\0{target_lang}\\0{src}")。"""
    raise NotImplementedError


def load_cache(path: str | None = None) -> dict[str, str]:
    """读取缓存；文件不存在或损坏返回 {}，None 使用默认路径。"""
    raise NotImplementedError


def save_cache(cache: dict[str, str], path: str | None = None) -> None:
    """原子写入缓存（线程锁 + 临时文件 + os.replace）；失败打印警告不抛出。"""
    raise NotImplementedError
