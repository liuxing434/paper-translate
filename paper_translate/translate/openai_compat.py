# -*- coding: utf-8 -*-
"""B：OpenAI 兼容接口翻译。桩文件，由 B 实现。"""
from .base import Translator


class OpenAICompatTranslator(Translator):
    """OpenAI 兼容 Chat Completions 翻译。

    环境变量：OPENAI_API_KEY（必需）、OPENAI_BASE_URL（默认 https://api.openai.com/v1）、
    OPENAI_MODEL（默认 gpt-4o-mini）。缺 key 抛 ValueError。
    """
    name = 'openai'

    def translate(self, text: str) -> str:
        """调用接口翻译一段文本。"""
        raise NotImplementedError
