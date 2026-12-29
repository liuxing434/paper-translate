# -*- coding: utf-8 -*-
"""B：Bing 非官方网页接口翻译。"""
import re
import time

from curl_cffi import requests as creq

from ..models import CHUNK
from .base import Translator


class Bing(Translator):
    """Bing 网页翻译（curl_cffi 伪装浏览器，惰性会话刷新与长文分块）。"""
    name = 'bing'

    def __init__(self):
        self.s = creq.Session(impersonate="chrome131")
        self.url = self.key = self.token = self.base = None
        self.born = 0

    def _refresh(self):
        r = self.s.get("https://www.bing.com/translator", timeout=25)
        r.raise_for_status()
        base = r.url[:-10]
        ig = re.findall(r'"ig":"(.*?)"', r.text)[0]
        iid = re.findall(r'data-iid="(.*?)"', r.text)[-1]
        self.key, self.token = re.findall(
            r'params_AbusePreventionHelper\s=\s\[(.*?),"(.*?)",', r.text)[0]
        self.base = base
        self.url = f"{base}ttranslatev3?IG={ig}&IID={iid}"
        self.born = time.time()

    def _one(self, text):
        if not self.url or time.time() - self.born > 240:
            self._refresh()
        r = self.s.post(self.url, data={
            "fromLang": "en", "to": "zh-Hans",
            "text": text[:900], "token": self.token, "key": self.key,
        }, headers={"Referer": self.base + "translator",
                    "Origin": self.base.rstrip("/")}, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"HTTP {r.status_code}")
        return r.json()[0]["translations"][0]["text"]

    def translate(self, text: str) -> str:
        """翻译一段文本，超长时按句分块逐块请求。"""
        if len(text) <= CHUNK:
            return self._one(text)
        parts, cur = [], ''
        for sent in re.split(r'(?<=[.!?;])\s+', text):
            if cur and len(cur) + len(sent) + 1 > CHUNK:
                parts.append(cur)
                cur = sent
            else:
                cur = f"{cur} {sent}".strip()
        if cur:
            parts.append(cur)
        return ''.join(self._one(p) for p in parts)

    def refresh(self) -> None:
        """重新获取 IG/IID/token 等会话参数。"""
        self._refresh()
