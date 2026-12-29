# -*- coding: utf-8 -*-
"""C：Markdown 对照/译文渲染。桩文件，由 C 实现。"""


def render_markdown(pages, cache, *, source_name: str, page_count: int,
                    ref_info: dict, apply_terms) -> tuple[str, str]:
    """渲染 (dual_text, plain_text)。

    pages[i]['items'] 由 pipeline 准备：('raw', text) 或 ('en', {'key','src','display','rich'})。
    rich 条目：out = cache.get(key, '')；有 out 时
    accepted_translation(payload['src'], to_sentinels(out)) → apply_terms → formula_refs_for_display；
    out 为空回退 display。格式对齐旧版 main（标题、源文件行、说明行、## 第 N 页、
    **原文** 与 **译文** 对照行、参考文献说明含 bio 分支）。
    """
    raise NotImplementedError
