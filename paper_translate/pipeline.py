# -*- coding: utf-8 -*-
"""主流程编排：抽取 → 重组 → 分类 → 翻译 → 渲染输出。"""
import os
from collections import Counter

try:
    import pymupdf
except ImportError:
    import fitz as pymupdf

from . import classify, extract, render_layout, render_md, render_pdf, structure
from .formula import FORMULA_MARK_RE, to_sentinels
from .translate import TranslationEngine
from .translate import cache as cache_mod
from .translate import glossary as glossary_mod


def run(args) -> int:
    """执行完整翻译流程，返回退出码（0 成功，1 输入或配置错误）。"""
    a = args
    pdf = os.path.abspath(a.pdf)
    if not os.path.exists(pdf):
        print(f"找不到文件：{pdf}")
        return 1

    try:
        doc = pymupdf.open(pdf)
    except PermissionError:
        print(f"无法读取文件：没有访问权限：{pdf}")
        return 1
    except Exception as e:
        print(f"无法打开 PDF：文件损坏或不是有效的 PDF（{e}）")
        return 1
    if doc.needs_pass:
        doc.close()
        print("无法打开 PDF：文件已加密，需要密码")
        return 1
    if doc.page_count == 0:
        doc.close()
        print("无法打开 PDF：文档没有任何页面")
        return 1
    base = os.path.splitext(pdf)[0]

    cache_path = a.cache or cache_mod.default_cache_path()
    cache_dict = {} if a.no_cache else cache_mod.load_cache(cache_path)
    try:
        terms = glossary_mod.load_glossary(a.glossary)
    except ValueError as e:
        doc.close()
        print(f"术语表错误：{e}")
        return 1
    apply = lambda s: glossary_mod.apply_terms(s, terms)

    # 先校验翻译服务配置（如缺少 OPENAI_API_KEY / DEEPL_API_KEY），再开始处理文档
    def _progress(done, tot):
        if done % 10 == 0:
            print(f"  已译 {done}/{tot}")

    try:
        engine = TranslationEngine(
            provider=a.provider,
            jobs=max(1, a.jobs),
            cache=cache_dict,
            save=lambda: cache_mod.save_cache(cache_dict, cache_path),
            progress=_progress,
        )
    except ValueError as e:
        doc.close()
        print(f"翻译服务配置错误：{e}")
        return 1

    # ---- 1+2. 抽取 + 重组
    pages_raw = extract.extract(doc)
    pages = []
    for p in pages_raw:
        cols = structure.order_blocks(p['blocks'], p['w'], p.get('h'))
        paras = []
        for col in cols:
            paras.extend(structure.merge_paragraphs(col, p['w']))
        paras = structure.filter_short_paras(paras)
        pages.append({'no': p['no'], 'width': p['w'], 'paras': paras})

    structure.merge_cross_page(pages)

    # ---- 3. 参考文献区定位
    ref_info = classify.locate_ref_region_paras(pages)

    def _in_ref_item(pg, idx, para):
        return classify.in_ref_para(pg, idx, para, ref_info)

    # ---- 分类 + 收集待译
    pending, seen, stat = [], set(), Counter()
    for pg in pages:
        items = []
        for idx, para in enumerate(pg['paras']):
            t = para['text']
            display = para['display']
            in_ref = _in_ref_item(pg, idx, para)
            if para.get('raw_only') or para.get('preserve'):
                items.append(('raw', display))
                stat['raw'] += 1
                continue
            if in_ref or classify.looks_like_ref(t) or classify.looks_like_ref(display):
                items.append(('raw', display))
                stat['ref' if in_ref else 'raw'] += 1
                continue
            k = classify.kind_of(FORMULA_MARK_RE.sub(' ', t))
            if k in ('zh', 'skip'):
                items.append(('raw', display))
                stat[k] += 1
            else:
                rich = bool(para.get('formula_tokens'))
                src = to_sentinels(t) if rich else t
                key = cache_mod.make_key(src, a.provider)
                items.append(('en', {
                    'key': key, 'src': src, 'display': display, 'rich': rich,
                }))
                stat['en'] += 1
                if key not in cache_dict and key not in seen:
                    seen.add(key)
                    pending.append((key, src))
        pg['items'] = items

    total = len(pending)
    print(f"共 {doc.page_count} 页，逻辑段落 {sum(len(p['paras']) for p in pages)} 个，"
          f"待译 {total} 段")

    # ---- 4. 翻译
    results = engine.translate_pending(pending)
    fail = sum(1 for v in results.values() if not v)
    if fail:
        print(f"  有 {fail} 段未译成（正文保留英文原文）")

    # ---- 5. 渲染
    title = os.path.splitext(os.path.basename(pdf))[0]
    dual_text, plain_text = render_md.render_markdown(
        pages, cache_dict,
        source_name=os.path.basename(pdf),
        page_count=doc.page_count,
        ref_info=ref_info,
        apply_terms=apply,
    )

    out_md = f"{base}-对照.md"
    with open(out_md, 'w', encoding='utf-8') as f:
        f.write(dual_text)
    outs = [out_md]

    if a.plain:
        op = f"{base}-译文.md"
        with open(op, 'w', encoding='utf-8') as f:
            f.write(plain_text)
        outs.append(op)

    if a.pdf_out:
        o = f"{base}-对照.pdf"
        html = render_pdf.md_to_html(dual_text.split('\n'), title + '（中英对照）')
        if render_pdf.html_to_pdf(html, o):
            outs.append(o)
        if a.plain:
            o2 = f"{base}-译文.pdf"
            html2 = render_pdf.md_to_html(plain_text.split('\n'), title + '（中文译文）')
            if render_pdf.html_to_pdf(html2, o2):
                outs.append(o2)

    if a.layout:
        o = f"{base}-原版对照.pdf"
        try:
            if render_layout.layout_translate(
                    doc, cache_dict, o, engine=engine, apply_terms=apply):
                outs.append(o)
        except Exception as e:
            print("  原版式对照失败：", e)

    if a.docx:
        o = f"{base}-对照.docx"
        if render_pdf.markdown_to_docx(out_md, o):
            outs.append(o)

    print(f"\n完成：" + " ｜ ".join(f"{k} {v}" for k, v in stat.items()))
    ref_pos = ref_info.get('ref_pos')
    if ref_pos is not None:
        print(f"参考文献起始页：第 {ref_pos[0] + 1} 页")
    for o in outs:
        print("输出：", o)
    doc.close()
    return 0
