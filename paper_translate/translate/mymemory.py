# -*- coding: utf-8 -*-
"""B：MyMemory 免费翻译接口。"""
import re

from curl_cffi import requests as creq

from .base import Translator


def _mm(t: str) -> str:
    """请求单段文本（按字符截断）。"""
    r = creq.get("https://api.mymemory.translated.net/get",
                 params={"q": t[:480], "langpair": "en|zh-CN"},
                 impersonate="chrome131", timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"MyMemory HTTP {r.status_code}")
    try:
        data = r.json()
    except Exception as e:
        raise RuntimeError(f"MyMemory 响应解析失败：{e}")
    if not isinstance(data, dict):
        raise RuntimeError("MyMemory 响应格式异常")
    rd = data.get("responseData")
    if not isinstance(rd, dict):
        raise RuntimeError("MyMemory 响应缺少 responseData")
    status = data.get("responseStatus", rd.get("responseStatus"))
    if status is None:
        raise RuntimeError("MyMemory 响应缺少 responseStatus")
    if str(status) != '200':
        raise RuntimeError(f"MyMemory responseStatus={status}")
    text = rd.get("translatedText")
    if not isinstance(text, str):
        raise RuntimeError("MyMemory 响应缺少 translatedText")
    return text


class MyMemory(Translator):
    """MyMemory 免费接口（按句切分，单段按 UTF-8 字节 >480 切 150 字符块）。"""
    name = 'mymemory'

    def translate(self, text: str) -> str:
        """翻译一段文本。"""
        out = []
        for seg in re.split(r'(?<=[.!?;])\s+', text):
            while len(seg.encode('utf-8')) > 480:
                out.append(_mm(seg[:150]))
                seg = seg[150:]
            if seg.strip():
                out.append(_mm(seg))
        return ''.join(out)
