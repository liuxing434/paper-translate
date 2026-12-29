# paper-translate 架构与接口契约

论文英译中工具（文本层方案，不重排 PDF）。旧单文件脚本为唯一功能基准：
`translate_paper.py`（旧版，1727 行）。新仓库按模块拆分，入口保持兼容。

## 1. 模块图

```
translate_paper.py（薄入口）
        └── paper_translate.cli:main / build_parser
                └── paper_translate.pipeline:run(args)
                        ├── extract.py       PDF 块抽取、行内公式占位、页眉页脚频率
                        │       └── formula.py 占位符标记/哨兵/校验/展示
                        ├── structure.py     栏序、段落重组、跨页续接
                        ├── classify.py      语言/公式/参考文献区判定（含 HEAD_LINE）
                        ├── translate/
                        │     ├── __init__.py  PROVIDERS / build_translator / TranslationEngine
                        │     ├── base.py      bad_translation / Translator
                        │     ├── bing.py      Bing
                        │     ├── mymemory.py  MyMemory
                        │     ├── openai_compat.py  OpenAICompatTranslator
                        │     ├── deepl.py     DeepLTranslator
                        │     ├── cache.py     default_cache_path / make_key / load_cache / save_cache
                        │     └── glossary.py  load_glossary / apply_terms
                        ├── render_md.py     render_markdown -> (dual, plain)
                        ├── render_pdf.py    md_to_html / html_to_pdf / markdown_to_docx
                        └── render_layout.py layout_translate（原版式对照 PDF）
                └── models.py 常量 + TypedDict
```

## 2. 数据流

1. **入口**：`translate_paper.py` 调 `main()`，解析参数后交给 `pipeline.run(args)`。
2. **文件检查**：`pymupdf.open(pdf)`；加载缓存（`--no-cache` 时忽略已有缓存）与术语表。
3. **抽取**：`extract.extract(doc)` 返回 `[{'no','w','h','blocks'}]`，已剔除跨页重复页眉页脚；块内含 `rich_text` 与 `formula_tokens`（`[[Fn]]` 占位符 + 原矢量 bbox）。
4. **重组**：逐页 `order_blocks`（通栏 → 左栏 → 右栏）→ `merge_paragraphs`（首行缩进/句末标点断段、公式 token 合并重命名）→ `filter_short_paras`；`merge_cross_page` 处理跨页续段。得到 `pages: [{'no','width','paras'}]`。
5. **参考文献定位**：`classify.locate_ref_region_paras(pages)` 得到 `RefInfo`（段落级）。作者简介区恢复翻译。
6. **分类收集**：段落分为 `raw`（中文/跳过/参考文献/raw_only/preserve）与 `en` 待译；`en` 段落生成 `('en', {'key','src','display','rich'})`，`rich` 段用 `to_sentinels` 把 `[[Fn]]` 换成 `XFORMULAnX`；缓存键 `make_key(src, provider)`；去重后形成 `pending = [(key, src)]`。
7. **翻译**：`TranslationEngine.translate_pending` 并发翻译，`bad_translation` 判失败；`src` 含 `XFORMULA` 哨兵时用 `accepted_translation(src, raw)` 校验占位符完整；重试耗尽后 `auto` 回退 MyMemory，显式 provider 不回退；成功写入 `cache[key]`；每 10 个和全部完成时调用 `save()` 与 `progress(done, total)`；返回覆盖全部 key 的 `dict`（失败为 `''`）。
8. **Markdown 渲染**：`render_markdown` 输出对照/译文文本，写入 `{base}-对照.md` 与可选 `{base}-译文.md`。rich 条目：`out = cache.get(key,'')`，非空时 `accepted_translation(src, to_sentinels(out))` → `apply_terms` → `formula_refs_for_display`，空则回退 `display`。
9. **PDF / Word**：`--pdf` 经 `md_to_html` + Edge `html_to_pdf`；`--docx` 经 `markdown_to_docx`（pandoc）。
10. **原版式对照**：`--layout` 调 `layout_translate(doc, cache, out, engine=engine, apply_terms=apply)`，块级分类、原位贴回矢量公式并字体子集化。
11. **收尾**：打印统计、参考文献起始页、输出路径，返回 0。

行内公式约定：`[[Fn]]` 为内部标记，送翻译前转 `XFORMULAnX`，校验译文占位符计数与源一致后统一回 `[[Fn]]`，展示前转 `(公式 n)`。

## 3. CLI 参数

| 参数 | 说明 |
|---|---|
| `pdf`（位置） | 待翻译的英文论文 PDF |
| `--plain` | 额外输出 `{base}-译文.md`（`--pdf` 时再输出 `{base}-译文.pdf`） |
| `--docx` | 额外输出 `{base}-对照.docx`（pandoc） |
| `--pdf`（dest=`pdf_out`） | 额外输出 `{base}-对照.pdf`（Microsoft Edge 无头打印） |
| `--layout` | 额外输出 `{base}-原版对照.pdf`（左原文页 / 右译文页） |
| `--no-cache` | 忽略已有缓存，但新结果仍写回缓存路径 |
| `--jobs N` | 并发线程数，默认 4 |
| `--provider` | `auto`（默认）/ `bing` / `mymemory` / `openai` / `deepl` |
| `--cache PATH` | 缓存文件路径，默认见下 |
| `--glossary PATH` | 术语表路径，默认包内 `paper_translate/glossary/terms_zh.json` |
| `--version` | 输出 `paper-translate 0.1.0` |

输出文件名与旧版一致：`{base}` 为 PDF 去扩展名的绝对路径。

## 4. 缓存键与 provider 环境变量

- 缓存 schema：`CACHE_SCHEMA = 'v2'`。
- 默认缓存路径：Windows `%LOCALAPPDATA%\paper-translate\cache.json`；其他 `$XDG_CACHE_HOME/paper-translate/cache.json` 或 `~/.cache/paper-translate/cache.json`。
- 键：`make_key(src, provider='auto', target_lang='zh-CN') = md5(f"{CACHE_SCHEMA}\0{provider}\0{target_lang}\0{src}")`（UTF-8）。
- `load_cache`：损坏/不存在返回 `{}`；`save_cache`：线程锁 + 临时文件 + `os.replace` 原子写，失败打印警告不抛出。
- 环境变量：
  - `OPENAI_API_KEY`（必需）、`OPENAI_BASE_URL`（默认 `https://api.openai.com/v1`）、`OPENAI_MODEL`（默认 `gpt-4o-mini`）。
  - `DEEPL_API_KEY`（必需）、`DEEPL_API_URL`（可选；默认 key 以 `:fx` 结尾用 `https://api-free.deepl.com/v2/translate`，否则 `https://api.deepl.com/v2/translate`）。
- `build_translator(name)` 构造非 auto 翻译器；缺 key 抛 `ValueError` 并说明缺少的环境变量。

## 5. 模块说明

| 模块 | 文件 |
|---|---|
| 入口与公共层 | `translate_paper.py`、`paper_translate/{__init__,models,formula,cli,pipeline}.py`、`AGENTS.md`、`docs/architecture.md` |
| 抽取、重排与分类 | `paper_translate/{extract,structure,classify}.py` |
| 翻译、缓存与术语表 | `paper_translate/translate/*`、`paper_translate/glossary/terms_zh.json` |
| 渲染输出 | `paper_translate/{render_md,render_pdf,render_layout}.py` |
| 测试、文档与打包 | `tests/`、`README.md`、`LICENSE`、`pyproject.toml`、`.github/`、`docs/` |

## 6. 接口契约

### models.py（完整实现）
- `BBox = tuple[float, float, float, float]`
- `CJK = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf]')`，`LAT = re.compile(r'[A-Za-z]')`
- `CHUNK = 900`
- `SENT_END = '。！？；.!?;:'`
- `NO_LINE_START = set('，。；：！？、）》】」』）,.!?;:')`，`NO_LINE_END = set('（《【「『')`
- TypedDict（`total=False`）：
  - `Block`：`bbox, text, size, rot, rich_text, formula_tokens, holes, table_like, formula_like, formula_anchor, running_margin, skip, translate_src, key`
  - `Paragraph`：`text, display, formula_tokens, holes, raw_only, preserve, bbox, size, running_margin, table_like, formula_like`
  - `Page`：`no, w, h, blocks, width, paras, items`
  - `RefInfo`：`ref_pos, ref_bbox, bio_page, bio_bbox, ref_page, ref_block_id`（段落级用 `ref_pos`，块级用 `ref_page/ref_block_id`）

### formula.py（完整实现）
- `FORMULA_MARK_RE = re.compile(r'\[\[F(\d+)\]\]')`
- `FORMULA_SENT_RE = re.compile(r'XFORMULA(\d+)X', re.I)`
- `to_sentinels(s) -> str`：`[[Fn]]` → `XFORMULAnX`
- `accepted_translation(src, out) -> str`：占位符计数与 `src` 不一致返回 `''`；通过后统一回 `[[Fn]]`，保留“号星”与标点前空格修正
- `formula_refs_for_display(text) -> str`：`[[Fn]]` → `(公式 n)`

### extract.py
- `extract(doc) -> list[Page]`：`[{'no','w','h','blocks'}]`，含跨页重复页眉页脚剔除
- `extract_page_blocks(page) -> tuple[list[Block], Counter]`
- `join_block_text(raw: str) -> str`
- `is_running_margin(bbox, size, page_h) -> bool`

### structure.py
- `order_blocks(blocks, width, height=None) -> list[list[Block]]`
- `merge_paragraphs(col_blocks, page_w=None) -> list[Paragraph]`
- `filter_short_paras(paras) -> list[Paragraph]`
- `merge_cross_page(pages) -> None`（原地修改）
- `smart_join(a, b) -> str`

### classify.py
- `kind_of(t) -> 'zh'|'en'|'skip'`
- `looks_like_ref(t) -> bool`
- `is_formula_junk(t) -> bool`
- `looks_like_equation(s) -> bool`
- `is_pseudocode(s) -> bool`
- `mathy(t) -> bool`
- `locate_ref_region_paras(pages) -> RefInfo`：`{'ref_pos': (page_no, idx)|None, 'ref_bbox': BBox|None, 'bio_page': int|None, 'bio_bbox': BBox|None}`
- `in_ref_para(pg, idx, para, ref_info) -> bool`
- `locate_ref_region_blocks(pages_blocks, page_widths) -> RefInfo`：`{'ref_page': int|None, 'ref_bbox': BBox|None, 'ref_block_id': int|None, 'bio_page': int|None, 'bio_bbox': BBox|None}`
- `in_ref_block(pi, block, region, page_width) -> bool`：参考文献条目（含 `REF_ENTRY` 匹配）且非标题块本身为 True；作者简介区 False
- 导出常量 `HEAD_LINE`（首字下沉/标题行正则，渲染层用）

### translate/base.py
- `bad_translation(v) -> bool`
- `class Translator(ABC)`：属性 `name: str`；`translate(self, text) -> str`；`refresh(self) -> None`

### translate/cache.py
- `CACHE_SCHEMA = 'v2'`
- `default_cache_path() -> str`
- `make_key(src, provider='auto', target_lang='zh-CN') -> str`
- `load_cache(path=None) -> dict[str, str]`
- `save_cache(cache, path=None) -> None`

### translate/glossary.py
- `load_glossary(path=None) -> list[tuple[str, str]]`（None 通过 `importlib.resources` 读包内 `paper_translate/glossary/terms_zh.json`；`{"terms": {"误译":"正译",...}}` 保序，也接受 `{"terms": [[a,b],...]}`）
- `apply_terms(text, terms) -> str`

### translate/__init__.py
- `PROVIDERS = ('auto', 'bing', 'mymemory', 'openai', 'deepl')`
- `build_translator(name) -> Translator`
- `class TranslationEngine`：
  - `provider: str`
  - `__init__(self, provider='auto', *, jobs=4, attempts=3, cache=None, save=None, progress=None)`
  - `translate_pending(self, pending: list[tuple[str, str]]) -> dict[str, str]`
  - `translate_one(self, src: str) -> str`

### render_md.py
- `render_markdown(pages, cache, *, source_name, page_count, ref_info, apply_terms) -> tuple[str, str]`

### render_pdf.py
- `md_to_html(lines: list[str], title: str) -> str`
- `html_to_pdf(html_text: str, pdf_path: str) -> bool`
- `markdown_to_docx(md_path: str, docx_path: str) -> bool`

### render_layout.py
- `layout_translate(doc, cache, out_path, *, engine, apply_terms) -> bool`

### cli.py（完整实现）
- `build_parser() -> argparse.ArgumentParser`
- `main(argv: list[str] | None = None) -> int`

### pipeline.py（完整实现）
- `run(args) -> int`

## 7. 平台与降级约定

- Windows 优先；输出编码在入口重设为 UTF-8。
- 缺少中文字体：`layout_translate` 打印 `  原版式对照失败：未找到中文字体` 并返回 False。
- 缺少 Edge：`html_to_pdf` 打印明确提示并返回 False；缺少 pandoc：`markdown_to_docx` 打印明确提示并返回 False。
- 翻译失败：正文保留英文原文并计数打印；缓存写入原子化，失败不阻塞主流程。
- 输入、PDF 打开和基础配置错误由 `pipeline.run(args) -> int` 在处理前以中文提示返回退出码 `1`：找不到文件、损坏或加密 PDF、0 页、术语表错误，以及缺少 `OPENAI_API_KEY` / `DEEPL_API_KEY` 等配置错误均不打印 Traceback。
