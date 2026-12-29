# -*- coding: utf-8 -*-
"""B：翻译服务基类。桩文件，由 B 实现。"""
from abc import ABC, abstractmethod


def bad_translation(v: str) -> bool:
    """判断译文是否无效（空、MyMemory 警告、[翻译失败…）。"""
    raise NotImplementedError


class Translator(ABC):
    """翻译服务抽象基类。"""
    name: str

    @abstractmethod
    def translate(self, text: str) -> str:
        """翻译一段英文，返回中文文本；失败可抛出异常。"""
        raise NotImplementedError

    def refresh(self) -> None:
        """刷新会话/令牌（可选）。"""
        raise NotImplementedError
