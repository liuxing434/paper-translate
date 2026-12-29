# GitHub 发布审查与采纳记录

- 审阅日期：2026-12-30
- 审阅对象：`E:\xiazai\paper-translate-发布前问题清单.md`（下称“清单”）与仓库内 `docs/github-release-review.md` 原稿（下称“原稿”）
- 仓库：`E:\xiazai\paper-translate`，分支 `main`
- 结论：两份建议整体质量高，**采纳其中全部阻断项与大部分改进项**，个别项按实际情况调整做法或延后。截至本记录，代码/文档/CI/测试的本地修复与验证已完成；剩余事项均为需要 owner 授权的 GitHub 操作（登录、建仓、只推 `main`、等 CI 变绿、打 tag/Release）。

## 1. 逐项判断与处理

| 来源 | 建议 | 判断 | 处理结果 |
|---|---|---|---|
| 清单 P0 / 原稿 P0 | wheel 安装后缺少默认术语表 | 采纳（属实，已复现） | 术语表移入 `paper_translate/glossary/terms_zh.json`，`glossary.py` 改用 `importlib.resources`，`pyproject.toml` 增加 `[tool.setuptools.package-data] paper_translate = ["glossary/*.json"]`；新增回归测试与 CI wheel 安装校验 |
| 原稿 P0 | 用 `paper_translate/data/terms_zh.json` 路径 | 部分采纳 | 内容与做法采纳（包内数据 + `importlib.resources` + package data）；目录名用 `paper_translate/glossary/`，与模块名 `translate/glossary.py` 区分且语义更直观 |
| 清单 P2 | `license = { text = ... }` 字段过时 | 采纳 | 改为 PEP 639：`license = "AGPL-3.0-only"`、`license-files = ["LICENSE"]`、`requires = ["setuptools>=77"]`；wheel METADATA 已验证为 `License-Expression: AGPL-3.0-only` 且含 LICENSE |
| 原稿 P1 | 统一 Python 版本承诺（限定 3.12 或 CI 覆盖 3.10–3.13） | 采纳“CI 覆盖 3.10–3.13” | 保留 `requires-python = ">=3.10"`；用 `ast.parse(feature_version=(3, 10))` 扫描全部源码语法兼容 3.10，并扫描 3.11+/3.12+ 专有 API 未发现；CI 矩阵改为 Python 3.10/3.11/3.12/3.13 × Windows/Ubuntu。README 写明“需要 3.10+，推荐 3.12；CI 覆盖 3.10–3.13”，未声称本地验证过 3.10–3.13。若推送后某版本 CI 失败，再收窄声明 |
| 原稿 P1 | 明确三种使用方式 | 采纳 | README「使用方式」分三种：源码运行、安装为命令（`pip install .` / `pip install -e .`）、Windows 拖拽图标；注明 wheel 含 Python 包/术语表/LICENSE，不含拖拽脚本与图标（随仓库提供）；保留“不承诺独立 EXE 或安装程序” |
| 原稿 P1 | 常见异常转为中文提示、抽取前校验翻译服务配置 | 采纳 | `pipeline.py`：打开 PDF 捕获损坏/加密/0 页/无权限；术语表错误；在抽取前构造 `TranslationEngine` 校验显式 provider（缺 `OPENAI_API_KEY`/`DEEPL_API_KEY` 立即退出 1）；以上均打印中文提示、无 Traceback、不产生输出文件。已加测试（`tests/test_errors.py`） |
| 原稿 P2 | Windows 桌面路径固定 `~/Desktop`，OneDrive 重定向会失败 | 采纳 | `create_shortcut.py` 改用 `SHGetKnownFolderPath(FOLDERID_Desktop)`，失败才回退 `~/Desktop`；本机实测返回 `C:\Users\liuxing\Desktop` |
| 原稿 P2 | 统一处理 Edge/pandoc 超时、不存在、非零退出 | 采纳 | `render_pdf.py`：`TimeoutExpired`、`OSError`、非零退出码都打印中文原因并返回 False，不中断其他输出；补测试 |
| 原稿 P2 / 清单 P1 | 只推 `main`，不要 `push --all` / `--mirror` | 采纳（发布步骤） | 写入第 3 节发布步骤；本地 worker 分支与 Orca checkpoint 引用不推送 |
| 原稿“发布定位” | 第一版定位 v0.1.0 Alpha，不承诺 EXE/安装器/自动更新/全部 3.10+ 实机兼容 | 采纳 | README 顶部加 `v0.1.0 Alpha` 状态行；release notes 标题改为 `v0.1.0（Alpha）`；不承诺上述内容 |
| 清单 P2 | `AGENTS.md` 含 W0/A/B/C/D 内部分工，可精简 | 部分采纳 | `AGENTS.md`、`docs/architecture.md` 中的字母分工改为中性模块说明（入口/抽取/翻译/渲染/启动/测试等），保留职责划分；技术契约不变 |
| 清单 P1/P2 | README 补实际 GitHub URL、clone 命令、截图、徽章 | 暂缓 | 仓库尚未创建，不能写假 URL；建仓推送后再补 clone 地址、About、topics；截图与徽章非必要，暂不做 |
| 清单 P1 | 登录 GitHub、建仓 `paper-translate`、设 remote、推 `main`、等 CI、打 `v0.1.0` tag/Release、确认 Public | 采纳为待办（需 owner 授权） | 当前 `gh` 未登录、无 remote；未执行任何远程操作。步骤见第 3 节 |
| 清单 P2 | 每次 Release 前确认 CI 在 Windows 与 Ubuntu 各绿一次 | 采纳 | 作为发布前置条件；本地仅 Windows 3.12 实跑，CI 结果待推送后确认 |
| 补充（本次自行添加） | 统一换行符，避免 Windows 换行警告与 bat 被改成 LF | 采纳 | 新增 `.gitattributes`：默认 LF，`*.bat`/`*.cmd` 强制 CRLF，`*.ico`/`*.png` 二进制；已 `git add --renormalize` |
| 原稿“已完成验证”中的“6 页双栏论文离线冒烟” | — | 不照搬 | 本记录只列我实际执行过的验证（第 2 节）；未用真实论文整篇做新旧输出对照，列为未验证项 |

## 2. 已实施的修复与验证记录

### 代码与打包
- 默认术语表：`paper_translate/glossary/terms_zh.json`（16 条，顺序与旧版 `TERM_FIX` 一致），`glossary.py` 用 `importlib.resources.files('paper_translate')` 定位。
- `pyproject.toml`：`setuptools>=77`、`license = "AGPL-3.0-only"`、`license-files = ["LICENSE"]`、`package-data` 声明术语表。
- `pipeline.py` 友好错误与提前校验；`render_pdf.py` 外部工具异常处理；`create_shortcut.py` Known Folder API。
- 文档：`README.md`、`AGENTS.md`、`docs/architecture.md`、`docs/release-notes-v0.1.0.md` 已按上表更新。
- CI：`.github/workflows/ci.yml` 含 `test`（3.10–3.13 × Windows/Ubuntu：安装依赖、compileall、unittest）与 `wheel`（ubuntu 3.12：`pip wheel --no-deps`、`pip install dist/*.whl`、在 `$RUNNER_TEMP` 校验 `site-packages` 中 `load_glossary()` 返回 16 条）。
- 测试：新增 `tests/test_errors.py`（损坏/加密/空 PDF、术语表路径不存在、缺 `OPENAI_API_KEY` 提前失败且不抽取不产出文件等），并在 `test_translate.py`、`test_render_pdf.py` 补充默认术语表资源与外部工具超时用例；共 67 个用例。

### 实际执行过的命令与结果（合并后 main）
- `E:\xiazai\Python312\python.exe -m compileall -q paper_translate tests translate_paper.py launcher.py create_shortcut.py` → exit 0
- `E:\xiazai\Python312\python.exe -m unittest discover -s tests -v` → **67 项全部通过**（约 0.6 秒，离线，无 skip）
- wheel 修复前复现：`pip wheel --no-deps` 产物 25 个文件，无术语表 JSON（P0 属实）。
- wheel 修复后：`pip wheel --no-deps -w <temp> .` 产物 26 个文件，含 `paper_translate/glossary/terms_zh.json`、`dist-info/licenses/LICENSE`；METADATA 含 `License-Expression: AGPL-3.0-only`、`License-File: LICENSE`、`Requires-Python: >=3.10`。
- 独立目录安装验证：`pip install --no-deps --target <temp> <whl>` 后在仓库外导入，`paper_translate.__file__` 指向安装目录，`load_glossary()` 返回 16 条，资源路径位于安装目录内。
- 错误路径手动验证：不存在文件、损坏 PDF、加密 PDF、错误术语表、缺 `OPENAI_API_KEY` 均返回 1、打印中文提示、不生成输出文件、不进入抽取。
- 桌面目录检测：`create_shortcut.desktop_dir()` 返回 `C:\Users\liuxing\Desktop`。
- 本机路径扫描：`git grep -nE 'C:\\Users|E:\\xiazai|liuxing|Desktop'` 在文档/代码中无真实本机路径命中（仅 `create_shortcut.py` 的 FOLDERID 注释与 `~/Desktop` 回退文本、README 的通用示例路径）。
- YAML：`.github/workflows/ci.yml` 解析为 `test`、`wheel` 两个 job（由 CI worker 验证）。
- 历史：`git log` 共 12 个提交，作者邮箱为 GitHub noreply；未跟踪论文/缓存/输出产物。

### 仍未验证（不能写成“已通过”）
- GitHub Actions 的 Windows/Ubuntu × Python 3.10–3.13 与 `wheel` job 尚未实际运行（本地无 GitHub 远程）。
- OpenAI 兼容接口、DeepL 官方接口的真实联网调用未验证；Bing/MyMemory 仅在早前用真实 Bing 跑过一次合成 PDF 的拖拽流程（2 句），未用真实论文整篇验证翻译质量与版式。
- 真实论文的新旧输出整篇对照未做。
- Linux/macOS 本机运行未验证（仅靠 CI 覆盖）。

## 3. 剩余发布步骤（需要 owner 授权/参与）

1. 登录 GitHub：`gh auth login`（或让我用 `orca bot connectors --offer github` 发起连接）；当前 `gh` 未登录。
2. 创建公开仓库 `paper-translate`（Public，不勾选初始化 README/License/.gitignore）。
3. 只添加并推送 `main`：`git remote add origin https://github.com/liuxing434/paper-translate.git`，`git push -u origin main`（不要 `--all`、不要 `--mirror`；本地工作分支与 checkpoint 引用不推）。
4. 等待并确认 CI：`test` 8 个组合 + `wheel` job 全部通过；任一 Python 版本失败就收窄 `requires-python` 与 README 声明。
5. README 补实际 clone 地址与链接；仓库 About 填简介与 topics（可选：加截图/徽章）。
6. 打 tag `v0.1.0` 并创建 Release（用 `docs/release-notes-v0.1.0.md`，标明 Alpha）。
7. 发布后确认 GitHub 将 LICENSE 识别为 AGPL-3.0。

## 4. 暂不采纳/延后的项

- 独立 EXE、图形安装程序、自动更新：不做，也不在 v0.1.0 承诺。
- 真实论文样张、截图、徽章：暂不加入仓库，避免把论文数据或未验证效果带进公开仓库。
- `docs/` 中遗留的旧单文件脚本对照细节（架构文档中的接口契约）保留，因为它们对新贡献者理解行为边界仍有价值。
