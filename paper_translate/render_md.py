# -*- coding: utf-8 -*-
"""C：Markdown 对照 / 译文渲染。"""
import os
import time

from .formula import accepted_translation, formula_refs_for_display, to_sentinels


def render_markdown(pages, cache, *, source_name: str, page_count: int,
                    ref_info: dict, apply_terms) -> tuple[str, str]:
    """渲染 (dual_text, plain_text)。

    pages[i]['items'] 由 pipeline 准备：('raw', text) 或
    ('en', {'key','src','display','rich'})。输出格式与旧脚本主流程渲染段一致。
    """
    title = os.path.splitext(source_name)[0]
    dual = [f"# {title}\n",
            f"> 源文件：`{source_name}` ｜ 共 {page_count} 页 ｜ "
            f"生成 {time.strftime('%Y-%m-%d %H:%M')}\n",
            "> 中文段落原样保留；英文段落翻成中文；参考文献整块保留原文。\n"]
    plain = [f"# {title}\n"]

    for pg in pages:
        d, p = [], []
        for kind, payload in pg['items']:
            if kind == 'raw':
                d.append(payload)
                p.append(payload)
            else:
                out = cache.get(payload['key'], '')
                if out:
                    if payload['rich']:
                        out = accepted_translation(
                            payload['src'], to_sentinels(out))
                    out = (formula_refs_for_display(apply_terms(out))
                           if out else payload['display'])
                else:
                    out = payload['display']
                d.append(f"**原文**　{payload['display']}\n\n**译文**　{out}")
                p.append(out)
        if d:
            dual.append(f"\n## 第 {pg['no'] + 1} 页\n")
            dual.extend(x + "\n" for x in d)
            plain.append(f"\n## 第 {pg['no'] + 1} 页\n")
            plain.extend(x + "\n" for x in p)

    ref_pos = ref_info.get('ref_pos')
    if ref_pos is not None:
        if ref_info.get('bio_page') is not None:
            note = (f"\n---\n\n**说明**：第 {ref_pos[0] + 1} 页起为参考文献区，"
                    f"文献条目保留原文；其后的作者简介已恢复翻译。\n")
        else:
            note = (f"\n---\n\n**说明**：第 {ref_pos[0] + 1} 页起为参考文献区，"
                    f"整块保留原文，未做翻译。\n")
        dual.append(note)
        plain.append(note)

    return '\n'.join(dual), '\n'.join(plain)
