# -*- coding: utf-8 -*-
"""B：OpenAI 兼容接口翻译。"""
import os

from curl_cffi import requests as creq

from .base import Translator

_SYSTEM_PROMPT = (
    "你是一名学术论文翻译助手，把英文论文译成简体中文，只输出译文，"
    "必须原样保留 XFORMULA1X 这类占位符 token 及其编号，不要翻译或删除它们。"
)


class OpenAICompatTranslator(Translator):
    """OpenAI 兼容 Chat Completions 翻译。

    环境变量：OPENAI_API_KEY（必需）、OPENAI_BASE_URL（默认 https://api.openai.com/v1）、
    OPENAI_MODEL（默认 gpt-4o-mini）；缺 key 抛 ValueError。
    """
    name = 'openai'

    def __init__(self):
        key = (os.environ.get('OPENAI_API_KEY') or '').strip()
        if not key:
            raise ValueError("缺少环境变量 OPENAI_API_KEY")
        self.key = key
        self.base_url = (os.environ.get('OPENAI_BASE_URL') or 'https://api.openai.com/v1').strip()
        self.model = (os.environ.get('OPENAI_MODEL') or 'gpt-4o-mini').strip()
        base = self.base_url.rstrip('/')
        if base.endswith('/chat/completions'):
            self.url = base
        else:
            self.url = base + '/chat/completions'

    def translate(self, text: str) -> str:
        """调用接口翻译一段文本。"""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
            "temperature": 0,
        }
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
        }
        r = creq.post(self.url, json=payload, headers=headers, timeout=60)
        if r.status_code != 200:
            snippet = (r.text or '')[:200]
            raise RuntimeError(f"OpenAI HTTP {r.status_code}: {snippet}")
        try:
            data = r.json()
        except Exception as e:
            raise RuntimeError(f"OpenAI 响应解析失败：{e}")
        choices = data.get('choices') if isinstance(data, dict) else None
        content = None
        if choices:
            msg = choices[0].get('message') if isinstance(choices[0], dict) else None
            if isinstance(msg, dict):
                content = msg.get('content')
        if not isinstance(content, str) or not content.strip():
            snippet = (r.text or '')[:200]
            raise RuntimeError(f"OpenAI 返回空内容: {snippet}")
        return content.strip()
