# AGENTS.md — paper-translate 项目约定

本仓库是论文英译中工具的重写版，功能基准为既有单文件脚本（只读参考，绝不修改）。
旧脚本不在本仓库内，仅作为行为对照参考。

## 运行与测试环境

- 需要 Python 3.10+，推荐 3.12；CI 覆盖 3.10–3.13（Windows + Ubuntu）。
- 运行入口：`python translate_paper.py 论文.pdf [选项]`
- 安装依赖：`pip install -r requirements.txt`
- 测试用标准库 `unittest`（不引入 pytest）：
  `python -m unittest discover -s tests -v`
- 编译检查：`python -m compileall -q paper_translate tests translate_paper.py`

## 依赖与许可证

- 许可证：AGPL-3.0-only（与项目与 PyMuPDF 声明一致）。
- 不新增第三方依赖，只用 `pymupdf`、`curl_cffi` 和标准库。
- 平台 Windows 优先；中文字体或 Edge / pandoc 缺失时打印清楚提示并返回失败或跳过，不崩溃。

## 绝对不能提交的内容

- 论文 PDF、`cache*.json`、任何翻译/渲染输出产物（`*-对照.*`、`*-译文.*`、`*-原版对照.*`、`test_out/` 等）。
- 本机用户路径、API key、Cookie、会话令牌等敏感信息。
- 任何第三方论文或翻译脚本的原始数据文件。

## 功能边界

- 只英译中；不 OCR；表格不译；公式保留原矢量原位贴回；翻译失败保留英文并计数。
- 翻译服务可插拔：默认 `auto` = Bing（非官方网页接口）→ MyMemory 回退；另有官方 API key 的 OpenAI 兼容接口、DeepL，通过环境变量配置。
- 输出范围对齐旧版：Markdown 对照/译文、`--pdf`、`--layout` 原版式对照、`--docx`、`--no-cache`、`--jobs`；输出文件名与旧版一致。

## 代码约定

- 接口签名与 `docs/architecture.md` 一致，不得擅改；契约变更需同步更新文档。
- 注释用中文，风格简洁。
- 不修改旧脚本；不在其他模块里塞入不属于其职责的业务逻辑。

## 模块说明

- 入口与公共层：`translate_paper.py`、`paper_translate/cli.py`、`pipeline.py`、`models.py`、`formula.py`
- 抽取、重排与分类：`paper_translate/extract.py`、`structure.py`、`classify.py`
- 翻译、缓存与术语表：`paper_translate/translate/`、`paper_translate/glossary/terms_zh.json`
- 渲染输出：`paper_translate/render_md.py`、`render_pdf.py`、`render_layout.py`
- 启动与桌面：`launcher.py`、`create_shortcut.py`、`翻译论文.bat`、`创建桌面快捷方式.bat`、`assets/paper-translate.ico`
- 测试、文档与打包：`tests/`、`README.md`、`LICENSE`、`pyproject.toml`、`.github/`、`docs/`
