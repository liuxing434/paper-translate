# paper-translate v0.1.0 发布说明

发布日期：2026-12-29

首个公开版本，基于模块化重写，功能对齐既有单文件脚本。

## 主要变化

- **模块化重写**：拆分为 PDF 抽取、结构重组、语言/公式/参考文献分类、翻译引擎与缓存、Markdown/PDF/原版式/Word 渲染等模块，入口 `translate_paper.py` 保持兼容。
- **功能对齐**：继续支持 Markdown 对照与纯译文、`--pdf`、`--layout` 原版式对照、`--docx`、`--no-cache`、`--jobs`，输出文件名与旧版一致。
- **可插拔翻译服务**：`--provider auto|bing|mymemory|openai|deepl`；`auto` 为 Bing → MyMemory 回退，OpenAI 兼容接口与 DeepL 通过环境变量配置官方 API key。
- **新增 CLI 选项**：`--provider`、`--cache`、`--glossary`、`--version`。
- **缓存 schema v2**：缓存键由 schema、provider、目标语言和源文本生成，避免不同服务间串用；默认缓存位置为 Windows `%LOCALAPPDATA%\paper-translate\cache.json`，其他平台按 XDG 缓存目录；支持原子写回。
- **术语表外置**：内置术语表移至 `glossary/terms_zh.json`，支持 `--glossary` 自定义 JSON，兼容 `{"terms": {"误译": "正译"}}`、`{"terms": [[a, b], ...]}` 与直接键值对象。
- **健壮性**：公式占位符完整性校验、失败保留英文并计数、缺少 Edge/pandoc/中文字体时给出明确提示而非崩溃、原版式排版失败透明化计数。
- **工程化**：新增 AGPL-3.0 许可证、`pyproject.toml`、`requirements.txt`、GitHub Actions CI（Windows + Ubuntu，Python 3.12）与完全离线的 `unittest` 测试套件。

## 已知边界

详见 `docs/known-limitations.md`。重点包括：仅英译中、不 OCR、表格不译、引用文献保留英文、公式保留原矢量不转 LaTeX、`--pdf`/`--docx`/`--layout` 分别依赖 Edge/pandoc/中文字体、非 Windows 平台未验证。

## 许可

AGPL-3.0-only。依赖 PyMuPDF（AGPL-3.0）与 curl_cffi（MIT）。
