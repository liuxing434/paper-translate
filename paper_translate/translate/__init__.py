# -*- coding: utf-8 -*-
"""B：翻译服务工厂与并发翻译引擎。"""
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from ..formula import FORMULA_SENT_RE, accepted_translation
from .base import Translator, bad_translation
from .bing import Bing
from .deepl import DeepLTranslator
from .mymemory import MyMemory
from .openai_compat import OpenAICompatTranslator

PROVIDERS = ('auto', 'bing', 'mymemory', 'openai', 'deepl')

_TRANSLATOR_CLASSES = {
    'bing': Bing,
    'mymemory': MyMemory,
    'openai': OpenAICompatTranslator,
    'deepl': DeepLTranslator,
}


def build_translator(name: str) -> Translator:
    """按名称构造翻译器（非 auto）；未知名字抛 ValueError。"""
    cls = _TRANSLATOR_CLASSES.get(name)
    if cls is None:
        raise ValueError(f"不支持的翻译服务：{name}（可选：{', '.join(PROVIDERS)}）")
    return cls()


class TranslationEngine:
    """并发翻译引擎：缓存写入、占位符校验、重试与 provider 回退链。

    provider: 'auto' 时 Bing 失败回退 MyMemory；显式 provider 不回退。
    """

    provider: str

    def __init__(self, provider='auto', *, jobs=4, attempts=3,
                 cache=None, save=None, progress=None):
        self.provider = provider
        self.jobs = jobs
        self.attempts = attempts
        self.cache = cache if cache is not None else {}
        self.save = save
        self.progress = progress
        self._local = threading.local()
        # 显式 provider 在构造时做一次校验（缺 key 立即抛 ValueError）
        if self.provider != 'auto':
            build_translator(self.provider)

    def _get_translators(self):
        """线程局部惰性创建翻译器实例（curl_cffi Session 不跨线程共享）。"""
        translators = getattr(self._local, 'translators', None)
        if translators is None:
            if self.provider == 'auto':
                translators = (build_translator('bing'), build_translator('mymemory'))
            else:
                translators = (build_translator(self.provider), None)
            self._local.translators = translators
        return translators

    def _translate_src(self, src: str, translators) -> str:
        primary, fallback = translators

        def accept(raw):
            if FORMULA_SENT_RE.search(src):
                return accepted_translation(src, raw)
            return raw

        for attempt in range(self.attempts):
            try:
                out = accept(primary.translate(src))
                if not bad_translation(out):
                    return out
            except Exception:
                pass
            if attempt < self.attempts - 1:
                time.sleep(1.0 * (attempt + 1))
                try:
                    primary.refresh()
                except Exception:
                    pass

        if fallback is not None:
            try:
                out = accept(fallback.translate(src))
                if not bad_translation(out):
                    return out
            except Exception:
                pass
        return ''

    def _work_item(self, item):
        key, src = item
        translators = self._get_translators()
        return key, self._translate_src(src, translators)

    def translate_pending(self, pending: list[tuple[str, str]]) -> dict[str, str]:
        """并发生成翻译结果 dict（覆盖全部 pending key，失败为 ''）。

        每完成 10 个和全部完成时调用 save()，并在这些时点调用 progress(done, total)。
        """
        if not pending:
            return {}
        total = len(pending)
        results: dict[str, str] = {}
        done = 0
        with ThreadPoolExecutor(max_workers=max(1, self.jobs)) as ex:
            for key, out in ex.map(self._work_item, pending):
                done += 1
                if out and not bad_translation(out):
                    results[key] = out
                    self.cache[key] = out
                else:
                    results[key] = ''
                if done % 10 == 0 or done == total:
                    if self.save is not None:
                        self.save()
                    if self.progress is not None:
                        self.progress(done, total)
        return results

    def translate_one(self, src: str) -> str:
        """翻译单段文本（不进入线程池），失败返回 ''。"""
        translators = self._get_translators()
        out = self._translate_src(src, translators)
        return out if (out and not bad_translation(out)) else ''
