# -*- coding: utf-8 -*-
"""B：MyMemory 免费翻译接口。桩文件，由 B 实现。"""
from .base import Translator


class MyMemory(Translator):
    """MyMemory 翻译（按句切分，单段限制 480 字节）。"""
    name = 'mymemory'

    def translate(self, text: str) -> str:
        """翻译一段文本。"""
        raise NotImplementedError
