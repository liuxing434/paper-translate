# -*- coding: utf-8 -*-
"""C：Markdown → HTML → PDF / Word。桩文件，由 C 实现。"""


def md_to_html(lines: list[str], title: str) -> str:
    """把 Markdown 行列表转成带样式的完整 HTML 文档。"""
    raise NotImplementedError


def html_to_pdf(html_text: str, pdf_path: str) -> bool:
    """用 Edge 无头模式把 HTML 打印成 PDF；找不到 Edge 打印明确提示并返回 False。"""
    raise NotImplementedError


def markdown_to_docx(md_path: str, docx_path: str) -> bool:
    """用 pandoc 把 Markdown 转成 docx；找不到 pandoc 打印明确提示并返回 False。"""
    raise NotImplementedError
