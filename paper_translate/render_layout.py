# -*- coding: utf-8 -*-
"""C：原版式对照 PDF 渲染。桩文件，由 C 实现。"""


def layout_translate(doc, cache, out_path, *, engine, apply_terms) -> bool:
    """生成原版式对照 PDF（左原文页 / 右译文页，图表保留、公式矢量原位贴回）。

    块级待译收集用 cache.make_key(src, engine.provider)；engine.translate_pending(pending)
    后从 cache 取成功译文并统计打印失败块数。找不到中文字体打印
    `  原版式对照失败：未找到中文字体` 并返回 False。旧版式、公式贴回、字体子集化
    逻辑保留；块级分类调用 extract/classify 契约函数。
    """
    raise NotImplementedError
