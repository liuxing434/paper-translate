# -*- coding: utf-8 -*-
"""B：翻译服务工厂与并发翻译引擎。桩文件，由 B 实现。"""
from .base import Translator

PROVIDERS = ('auto', 'bing', 'mymemory', 'openai', 'deepl')


def build_translator(name: str) -> Translator:
    """按名称构造翻译器（非 auto）；缺 API key 抛 ValueError 并说明缺哪个环境变量。"""
    raise NotImplementedError


class TranslationEngine:
    """并发翻译引擎：缓存命中、占位符校验、重试与 provider 回退链。

    provider: CLI 传入的 provider 值（'auto' 时 Bing 失败回退 MyMemory；显式 provider 不回退）。
    __init__(provider='auto', *, jobs=4, attempts=3, cache=None, save=None, progress=None)
    """
    provider: str

    def __init__(self, provider='auto', *, jobs=4, attempts=3,
                 cache=None, save=None, progress=None):
        raise NotImplementedError

    def translate_pending(self, pending: list[tuple[str, str]]) -> dict[str, str]:
        """并发翻译 [(key, src), ...]；返回覆盖全部 pending key 的 dict（失败为 ''）。

        每完成 10 个和全部完成时调用 save()，并在这些时点调用 progress(done, total)。
        """
        raise NotImplementedError

    def translate_one(self, src: str) -> str:
        """翻译单段文本，失败返回 ''。"""
        raise NotImplementedError
