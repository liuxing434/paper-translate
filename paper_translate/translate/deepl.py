# -*- coding: utf-8 -*-
"""B：DeepL 官方 API 翻译。"""
import os

from curl_cffi import requests as creq

from .base import Translator


class DeepLTranslator(Translator):
    """DeepL API v2 翻译。

    环境变量：DEEPL_API_KEY（必需）、DEEPL_API_URL（可选；默认 key 以 :fx 结尾用
    https://api-free.deepl.com/v2/translate，否则 https://api.deepl.com/v2/translate）。
    缺 key 抛 ValueError。
    """
    name = 'deepl'

    def __init__(self):
        key = (os.environ.get('DEEPL_API_KEY') or '').strip()
        if not key:
            raise ValueError("缺少环境变量 DEEPL_API_KEY")
        self.key = key
        url = (os.environ.get('DEEPL_API_URL') or '').strip()
        if not url:
            if key.endswith(':fx'):
                url = 'https://api-free.deepl.com/v2/translate'
            else:
                url = 'https://api.deepl.com/v2/translate'
        self.url = url

    def translate(self, text: str) -> str:
        """调用接口翻译一段文本。"""
        headers = {"Authorization": f"DeepL-Auth-Key {self.key}"}
        data = [
            ("text", text),
            ("source_lang", "EN"),
            ("target_lang", "ZH"),
        ]
        r = creq.post(self.url, data=data, headers=headers, timeout=60)
        if r.status_code != 200:
            snippet = (r.text or '')[:200]
            raise RuntimeError(f"DeepL HTTP {r.status_code}: {snippet}")
        try:
            payload = r.json()
        except Exception as e:
            raise RuntimeError(f"DeepL 响应解析失败：{e}")
        translations = payload.get('translations') if isinstance(payload, dict) else None
        if not translations or not isinstance(translations[0], dict):
            snippet = (r.text or '')[:200]
            raise RuntimeError(f"DeepL 响应缺少 translations: {snippet}")
        out = translations[0].get('text')
        if not isinstance(out, str):
            snippet = (r.text or '')[:200]
            raise RuntimeError(f"DeepL 响应缺少 text: {snippet}")
        return out
