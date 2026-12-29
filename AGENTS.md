# AGENTS.md — paper-translate 项目约定

本仓库是论文英译中工具的重写版，功能基准为旧单文件脚本（只读参考，绝不修改）：
`E:\xiazai\pdf2zh\translate_paper.py`。

## 运行与测试环境

- Python 必须使用 `E:\xiazai\Python312\python.exe`（系统默认 `python` 是 3.14，`pymupdf` 会加载失败）。
- 运行入口：`E:\xiazai\Python312\python.exe translate_paper.py 论文.pdf [选项]`
- 测试用标准库 `unittest`（环境里没有 pytest）：
  `E:\xiazai\Python312\python.exe -m unittest discover -s tests -v`
- 编译检查：`E:\xiazai\Python312\python.exe -m compileall -q paper_translate translate_paper.py`

## 依赖与许可证

- 许可证：AGPL-3.0（与 PyMuPDF 一致）。
- 不新增第三方依赖，只用 `pymupdf`、`curl_cffi` 和标准库。
- 平台 Windows 优先；中文字体或 Edge / pandoc 缺失时打印清楚提示并返回失败或跳过，不崩溃。

## 绝对不能提交的内容

- 论文 PDF、`cache*.json`、任何翻译/渲染输出产物（`*-对照.*`、`*-译文.*`、`*-原版对照.*`、`test_out/` 等）。
- 本机用户路径、API key、Cookie、会话令牌等敏感信息。
- 旧目录 `E:\xiazai\pdf2zh` 下的任何文件（整个目录只读参考，不复制任何数据文件进仓库）。

## 功能边界

- 只英译中；不 OCR；表格不译；公式保留原矢量原位贴回；翻译失败保留英文并计数。
- 翻译服务可插拔：默认 `auto` = Bing（非官方网页接口）→ MyMemory 回退；另有官方 API key 的 OpenAI 兼容接口、DeepL，通过环境变量配置。
- 输出范围与旧版对齐：Markdown 对照/译文、`--pdf`、`--layout` 原版式对照、`--docx`、`--no-cache`、`--jobs`；输出文件名与旧版一致。

## 代码约定

- 接口签名与 `docs/architecture.md` 一致，不得擅改；契约变更需同步更新文档。
- 注释用中文，风格简洁。
- 桩文件由对应 worker 重写整个文件；不要在其他模块里塞入他人负责的业务逻辑。
- 不修改旧脚本 `E:\xiazai\pdf2zh\translate_paper.py`。

## 模块归属

- W0（已完成）：`translate_paper.py`、`paper_translate/cli.py`、`pipeline.py`、`models.py`、`formula.py`、包骨架与文档。
- A：`extract.py`、`structure.py`、`classify.py`。
- B：`translate/` 全部、`glossary/terms_zh.json`。
- C：`render_md.py`、`render_pdf.py`、`render_layout.py`。
- D：`tests/`、`README.md`、`LICENSE`、`pyproject.toml`、CI 等。
