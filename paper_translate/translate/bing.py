# -*- coding: utf-8 -*-
"""B：Bing 非官方网页接口翻译。桩文件，由 B 实现。"""
from .base import Translator


class Bing(Translator):
    """Bing 网页翻译（curl_cffi 伪装浏览器；带会话刷新与长文分块）。"""
    name = 'bing'

    def translate(self, text: str) -> str:
        """翻译一段文本，超长时按句分块。"""
        raise NotImplementedError

    def refresh(self) -> None:
        """重新获取 IG/IID/token 等会话参数。"""
        raise NotImplementedError
