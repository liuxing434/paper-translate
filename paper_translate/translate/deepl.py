# -*- coding: utf-8 -*-
"""B：DeepL 官方 API 翻译。桩文件，由 B 实现。"""
from .base import Translator


class DeepLTranslator(Translator):
    """DeepL API v2 翻译。

    环境变量：DEEPL_API_KEY（必需）、DEEPL_API_URL（可选；默认 key 以 :fx 结尾用
    https://api-free.deepl.com/v2/translate，否则 https://api.deepl.com/v2/translate）。
    缺 key 抛 ValueError。
    """
    name = 'deepl'

    def translate(self, text: str) -> str:
        """调用接口翻译一段文本。"""
        raise NotImplementedError
