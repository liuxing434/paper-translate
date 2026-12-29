# paper-translate

> 状态：v0.1.0 Alpha（早期版本），仅支持英译中，行为与输出可能调整。

本地英文论文转中文工具：从 PDF 文本层抽取内容，输出中英对照 Markdown、纯译文 Markdown、PDF、原版式对照 PDF 与 Word。保留公式矢量与原版式，适合个人学习与研究使用。

## 功能特性

- **中英对照与纯译文**：始终生成 `-对照.md`，可选生成 `-译文.md`。
- **保留公式与版式**：行内矢量公式原位保留并校验占位符；`--layout` 生成左原文、右译文的原版式对照 PDF。
- **多格式输出**：`--pdf` 经 Microsoft Edge 无头打印，`--docx` 经 pandoc 转 Word。
- **可插拔翻译服务**：默认 Bing（非官方网页接口）→ MyMemory 回退；支持 OpenAI 兼容接口与 DeepL 官方 API。
- **离线缓存与术语表**：翻译结果缓存到本地，术语表外置为 JSON 可自定义。
- **健壮降级**：缺少字体、Edge 或 pandoc 时给出明确提示并跳过对应输出；翻译失败保留英文并计数。

## 使用方式

需要 Python 3.10+，推荐 3.12；CI 覆盖 3.10–3.13（Windows + Ubuntu）。

依赖仅包含 `pymupdf>=1.24`（PDF 解析、渲染与字体处理）和 `curl_cffi>=0.7`（HTTP 请求）。可选外部工具：Microsoft Edge 用于 `--pdf`，pandoc 用于 `--docx`，中文字体用于 `--layout`。

### 1. 源码运行

克隆或下载仓库，然后安装依赖：

```bash
pip install -r requirements.txt
python translate_paper.py 论文.pdf
```

推荐 Windows 命令（生成对照 Markdown、纯译文 Markdown 与原版式对照 PDF）：

```bash
py -3.12 translate_paper.py 论文.pdf --plain --layout
```

### 2. 安装为命令

从仓库根目录安装后直接使用：

```bash
pip install .
paper-translate 论文.pdf --plain --layout
```

开发时可使用可编辑安装：

```bash
pip install -e .
```

wheel 包含 Python 包、默认术语表和 `LICENSE`；不包含 Windows 拖拽脚本或图标，它们随仓库提供。

### 3. Windows 拖拽图标

保留仓库中的 `翻译论文.bat`、`创建桌面快捷方式.bat`、`launcher.py`、`create_shortcut.py` 和 `assets/paper-translate.ico`。

1. 下载或克隆仓库后，双击 `创建桌面快捷方式.bat`；桌面会出现蓝色“译”图标的“论文翻译”快捷方式。
2. 将任意 PDF拖到桌面“论文翻译”图标上松手，即等价于 `python translate_paper.py 论文.pdf --plain --layout`，并在原 PDF 旁生成 `-对照.md`、`-译文.md`、`-原版对照.pdf`。
3. 也可直接将 PDF拖到仓库里的 `翻译论文.bat` 上；双击 `翻译论文.bat` 只显示使用提示。
4. 首次运行缺少 `pymupdf` 或 `curl_cffi` 时会自动执行 `pip install -r requirements.txt`。
5. 需要 Python 3.10+（推荐 3.12，安装时勾选 Add python.exe to PATH）；快捷方式指向仓库文件夹，请不要移动或删除仓库文件夹。

常用示例：

```bash
# 生成对照 Markdown + 对照 PDF + Word
python translate_paper.py paper.pdf --pdf --docx

# 指定翻译服务与并发数，并忽略已有缓存
python translate_paper.py paper.pdf --provider openai --jobs 6 --no-cache

# 使用自定义缓存与术语表
python translate_paper.py paper.pdf --cache D:\cache\paper.json --glossary my_terms.json
```

## 桌面图标（拖拽翻译，Windows）

1. 下载或克隆本仓库后，双击 `创建桌面快捷方式.bat`，桌面会出现蓝色“译”图标的“论文翻译”快捷方式。
2. 把任意 PDF 文件拖到桌面“论文翻译”图标上松手即可：等价于 `python translate_paper.py 论文.pdf --plain --layout`，在原 PDF 旁边生成 `-对照.md`、`-译文.md`、`-原版对照.pdf`，结束后窗口停留显示结果。
3. 也可以直接把 PDF 拖到仓库里的 `翻译论文.bat` 上，效果相同；双击 `翻译论文.bat` 只显示使用提示。
4. 首次运行若缺少 `pymupdf` / `curl_cffi` 会自动执行 `pip install -r requirements.txt`；需要本机已安装 Python 3.10+（推荐 3.12，安装时勾选 Add python.exe to PATH）。
5. 快捷方式指向仓库文件夹，请不要移动或删除它；图标文件位于 `assets/paper-translate.ico`。

## 命令行参数

| 参数 | 说明 |
|---|---|
| `pdf` | 待翻译的英文论文 PDF（位置参数） |
| `--plain` | 额外输出 `{base}-译文.md`（与 `--pdf` 同用时再输出 `{base}-译文.pdf`） |
| `--pdf` | 额外输出 `{base}-对照.pdf`（内部参数名 `pdf_out`，依赖 Microsoft Edge） |
| `--layout` | 额外输出 `{base}-原版对照.pdf`（左原文页 / 右译文页，依赖中文字体） |
| `--docx` | 额外输出 `{base}-对照.docx`（依赖 pandoc） |
| `--no-cache` | 忽略已有缓存，但新结果仍写回缓存路径 |
| `--jobs N` | 并发翻译线程数，默认 `4` |
| `--provider` | `auto`（默认）/ `bing` / `mymemory` / `openai` / `deepl` |
| `--cache PATH` | 缓存文件路径，默认见“缓存与术语表” |
| `--glossary PATH` | 术语表 JSON 路径，默认包内 `paper_translate/glossary/terms_zh.json` |
| `--version` | 输出 `paper-translate 0.1.0` |

输入或配置错误（如文件不存在、PDF 无法打开、缺少 API key 或术语表无效）会打印中文提示并返回退出码 `1`；成功完成时返回退出码 `0`。

## 输出文件

`{base}` 为输入 PDF 的绝对路径去掉扩展名。

| 输出文件 | 触发条件 |
|---|---|
| `{base}-对照.md` | 始终生成 |
| `{base}-译文.md` | `--plain` |
| `{base}-对照.pdf` | `--pdf` 且找到 Edge |
| `{base}-译文.pdf` | `--pdf --plain` 且找到 Edge |
| `{base}-原版对照.pdf` | `--layout` 且找到中文字体 |
| `{base}-对照.docx` | `--docx` 且找到 pandoc |

## 翻译服务

| provider | 说明 | 必需环境变量 | 可选环境变量 |
|---|---|---|---|
| `auto`（默认） | Bing 非官方网页接口，失败后回退 MyMemory | 无 | 无 |
| `bing` | 仅 Bing 非官方网页接口，失败不回退 | 无 | 无 |
| `mymemory` | 仅 MyMemory 免费接口，失败不回退 | 无 | 无 |
| `openai` | OpenAI 兼容 Chat Completions 接口 | `OPENAI_API_KEY` | `OPENAI_BASE_URL`（默认 `https://api.openai.com/v1`）、`OPENAI_MODEL`（默认 `gpt-4o-mini`） |
| `deepl` | DeepL API v2 | `DEEPL_API_KEY` | `DEEPL_API_URL`（默认按 key 是否以 `:fx` 结尾选择免费/付费端点） |

环境变量示例（PowerShell）：

```powershell
$env:OPENAI_API_KEY = "sk-..."
$env:OPENAI_BASE_URL = "https://api.openai.com/v1"
$env:OPENAI_MODEL = "gpt-4o-mini"
python translate_paper.py paper.pdf --provider openai

$env:DEEPL_API_KEY = "your-key:fx"
python translate_paper.py paper.pdf --provider deepl
```

> Bing 与 MyMemory 分别为非官方网页接口与免费接口，可能限流、变更或停止服务；商用或大量翻译建议使用官方 API。

## 缓存与术语表

### 缓存

- 默认缓存路径：Windows 为 `%LOCALAPPDATA%\paper-translate\cache.json`；其他平台为 `$XDG_CACHE_HOME/paper-translate/cache.json` 或 `~/.cache/paper-translate/cache.json`。
- 缓存 schema 为 `v2`，键由 schema、provider、目标语言和源文本计算，切换 provider 不会串用旧译文。
- 使用 `--cache PATH` 指定其他缓存文件；`--no-cache` 会忽略已有缓存但新结果仍写回缓存路径。
- 缓存采用临时文件加原子替换写入；失败时打印警告，不阻塞主流程。

### 术语表

默认使用包内 `paper_translate/glossary/terms_zh.json`，可用 `--glossary PATH` 指定自定义文件。包内术语表通过 `importlib.resources` 读取。JSON 格式支持：

```json
{
  "terms": {
    "错误译法": "正确译法",
    "另一个误译": "对应正译"
  }
}
```

也接受 `{"terms": [["误译", "正译"]]}` 或直接键值对象；替换按条目顺序执行一次。

## 工作原理

1. **抽取**：用 PyMuPDF 提取文本块，识别行内矢量公式并转为占位符，统计页眉页脚。
2. **重组**：按通栏/左栏/右栏排序，合并逻辑段落并处理跨页续段。
3. **分类**：识别中文、参考文献区、公式/伪代码/表格，收集待译英文。
4. **翻译**：并发调用翻译服务，校验公式占位符完整性，失败重试并按需回退，结果写入缓存。
5. **渲染**：生成 Markdown 对照/译文，可选生成 PDF、原版式对照 PDF 与 Word。

详细模块与接口契约见 [`docs/architecture.md`](docs/architecture.md)。

## 已知边界

- 只英译中；不提供 OCR，扫描件需先自行 OCR。
- 表格和图片保持原版，表格内英文不自动翻译。
- 参考文献保留英文；作者简介在可识别时恢复翻译。
- 公式保留原矢量并原位贴回，不改写为中文或 LaTeX；Markdown 中用 `(公式 n)` 标记公式位置。
- 作者姓名、单位和术语可能出现翻译不统一，正式使用前请人工复核。
- 翻译失败或排版空间不足的段落保留英文原文并计数。
- Windows 优先开发与验证；Linux/macOS 仅提供基础 CI 测试。

完整列表见 [`docs/known-limitations.md`](docs/known-limitations.md)。

## 常见问题

**运行时提示 PyMuPDF 动态库加载失败（DLL load failed）？**  
通常是 Python 版本不匹配。请改用 Python 3.12 创建环境并重新安装依赖。

**没有生成 PDF / Word / 原版式对照文件？**  
分别检查是否安装 Microsoft Edge、pandoc，以及系统中是否存在中文字体（如微软雅黑、宋体、黑体）。程序会打印明确提示并跳过对应输出，不影响 Markdown 生成。

**翻译大量段落失败或很慢？**  
默认 Bing/MyMemory 为免费或非官方接口，可能限流。可切换 `--provider openai` 或 `--provider deepl` 并提供 API key，或调整 `--jobs`。

**加了 `--no-cache` 为什么还有缓存文件？**  
`--no-cache` 表示忽略已有缓存重新翻译，新结果仍会写回缓存路径，便于下次复用。

**拖拽图标时提示 Python was not found？**  
请安装 Python 3.12（安装时勾选 Add python.exe to PATH）后重试；桌面快捷方式不会自己安装 Python。

**提示 `无法打开 PDF：文件已加密，需要密码` 或 `文件损坏或不是有效的 PDF`？**

先解密或修复 PDF，再重试；扫描件没有可提取文本层时需先自行 OCR。

**提示 `翻译服务配置错误` 或缺少 `OPENAI_API_KEY`（或 `DEEPL_API_KEY`）？**

设置对应环境变量，或改用 `--provider auto/bing/mymemory`；程序会在开始处理文档前直接退出并返回非 0 状态。

**提示 `术语表错误：...`？**

检查 `--glossary` 指向的路径和 JSON 格式。

**Markdown 里出现 `(公式 1)` 而不是公式内容？**  
这是公式位置标记；矢量公式保留在原版式对照 PDF 中，Markdown 不嵌入公式图片或 LaTeX。

## 开发与测试

所有测试离线运行，不依赖论文 PDF、旧缓存或翻译服务，临时文件使用标准库临时目录。

```bash
python -m compileall -q paper_translate tests translate_paper.py
python -m unittest discover -s tests -v
```

测试使用标准库 `unittest`，不引入 pytest。缺少 Edge、pandoc 或中文字体时相关用例会自动跳过。

目录结构：

```
translate_paper.py              兼容旧版的薄入口
翻译论文.bat                    拖拽 / 快捷方式启动脚本（Windows）
创建桌面快捷方式.bat            在桌面生成带图标的“论文翻译”快捷方式
launcher.py                     启动器：检查依赖并调用主程序
create_shortcut.py              生成桌面快捷方式（.lnk）的脚本
assets/paper-translate.ico      桌面图标
paper_translate/                核心包
  cli.py / pipeline.py          命令行与主流程
  extract.py / structure.py     抽取与重组
  classify.py                   语言、公式与参考文献判定
  formula.py                    公式占位符
  render_md.py                   Markdown 渲染
  render_pdf.py                 HTML/PDF/Word
  render_layout.py              原版式对照
  translate/                    翻译器、缓存、术语表与引擎
  glossary/
    terms_zh.json               默认术语表（包内数据）
tests/                          离线 unittest 测试
docs/                           架构、已知边界与发布说明
```

## 许可证与声明

- 本项目许可证：AGPL-3.0-only，见 [`LICENSE`](LICENSE)。
- wheel 内置 `LICENSE` 文件。
- 第三方依赖许可：PyMuPDF 为 AGPL-3.0；curl_cffi 为 MIT。
- 本仓库不包含任何第三方论文 PDF 数据，也不包含旧版单文件脚本的原始数据文件。
- 工具仅用于个人学习与研究；请遵守论文版权以及所用翻译服务的条款与隐私政策。
- 翻译结果由机器生成，可能存在错误，正式提交或商用前请人工校对。
