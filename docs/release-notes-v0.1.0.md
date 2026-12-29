# paper-translate v0.1.0（Alpha）发布说明

发布日期：2026-12-29

首个公开版本，基于模块化重写，功能对齐既有单文件脚本。

## 主要变化

- **模块化重写**：拆分为 PDF 抽取、结构重组、语言/公式/参考文献分类、翻译引擎与缓存、Markdown/PDF/原版式/Word 渲染等模块，入口 `translate_paper.py` 保持兼容。
- **功能对齐**：继续支持 Markdown 对照与纯译文、`--pdf`、`--layout` 原版式对照、`--docx`、`--no-cache`、`--jobs`，输出文件名与旧版一致。
- **可插拔翻译服务**：`--provider auto|bing|mymemory|openai|deepl`；`auto` 为 Bing → MyMemory 回退，OpenAI 兼容接口与 DeepL 通过环境变量配置官方 API key。
- **新增 CLI 选项**：`--provider`、`--cache`、`--glossary`、`--version`。
- **缓存 schema v2**：缓存键由 schema、provider、目标语言和源文本生成，避免不同服务间串用；默认缓存位置为 Windows `%LOCALAPPDATA%\paper-translate\cache.json`，其他平台按 XDG 缓存目录；支持原子写回。
- **术语表包内化**：内置术语表移至 `paper_translate/glossary/terms_zh.json`，通过 `importlib.resources` 读取，并作为 wheel 包数据随 `pip install .` 安装；支持 `--glossary` 自定义 JSON，兼容 `{"terms": {"误译": "正译"}}`、`{"terms": [[a, b], ...]}` 与直接键值对象。
- **友好错误与降级**：加密、损坏或无页面的 PDF、缺少 API key、术语表错误会在处理前或相应阶段给出中文提示并返回退出码；Edge/pandoc/中文字体异常或外部工具超时、无法启动、非零退出码也会转为中文提示并不中断其他输出。
- **Windows 桌面拖拽**：新增双击 `创建桌面快捷方式.bat` 生成桌面“论文翻译”图标（蓝色“译”）的使用方式；拖放 PDF 等价于 `--plain --layout`，也可直接拖到 `翻译论文.bat`。
- **工程化**：新增 AGPL-3.0-only 许可证、PEP 639 打包元数据、`pyproject.toml`、`requirements.txt`、GitHub Actions CI（Python 3.10–3.13 × Windows/Ubuntu，含 wheel 安装校验）与完全离线的 `unittest` 测试套件。

## 已知边界

详见 `docs/known-limitations.md`。重点包括：仅英译中、不 OCR、表格不译、引用文献保留英文、公式保留原矢量不转 LaTeX、`--pdf`/`--docx`/`--layout` 分别依赖 Edge/pandoc/中文字体、非 Windows 平台未验证。

## 许可

AGPL-3.0-only。依赖 PyMuPDF（AGPL-3.0）与 curl_cffi（MIT）。
