# -*- coding: utf-8 -*-
"""翻译服务基类与译文有效性判断。"""
from abc import ABC, abstractmethod


def bad_translation(v: str) -> bool:
    """判断译文是否无效：空串、MyMemory 警告或“[翻译失败”开头。"""
    return (not v) or ('MYMEMORY WARNING' in v) or v.startswith('[翻译失败')


class Translator(ABC):
    """翻译服务抽象基类。"""
    name: str

    @abstractmethod
    def translate(self, text: str) -> str:
        """翻译一段英文，返回中文文本；失败可抛出异常。"""
        raise NotImplementedError

    def refresh(self) -> None:
        """刷新会话/令牌（默认 no-op）。"""
        return None
