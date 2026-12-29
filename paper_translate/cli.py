# -*- coding: utf-8 -*-
"""命令行入口。"""
import argparse
import sys

from . import __version__
from .translate import PROVIDERS

USAGE_EPILOG = """\
输出（与旧版命名一致）：
  <base>-对照.md       中英对照 Markdown（始终输出）
  <base>-译文.md       --plain 纯译文 Markdown
  <base>-对照.pdf      --pdf 对照 PDF（依赖 Microsoft Edge）
  <base>-译文.pdf      --pdf --plain 纯译文 PDF
  <base>-原版对照.pdf  --layout 原版式对照 PDF（左原文页 / 右译文页）
  <base>-对照.docx     --docx 转 Word（依赖 pandoc）

翻译服务（--provider）：
  auto      Bing（非官方网页接口）→ MyMemory 回退（默认）
  bing / mymemory
  openai    OpenAI 兼容接口，需 OPENAI_API_KEY；可选 OPENAI_BASE_URL、OPENAI_MODEL
  deepl     DeepL，需 DEEPL_API_KEY；可选 DEEPL_API_URL
"""


def build_parser() -> argparse.ArgumentParser:
    """构建 argparse 解析器。"""
    ap = argparse.ArgumentParser(
        prog='translate_paper.py',
        description='论文英译中：Markdown 对照/译文、PDF、原版式对照、Word。',
        epilog=USAGE_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument('pdf', help='待翻译的英文论文 PDF')
    ap.add_argument('--plain', action='store_true', help='额外输出纯译文 Markdown')
    ap.add_argument('--docx', action='store_true', help='额外转 Word（需要 pandoc）')
    ap.add_argument('--pdf', dest='pdf_out', action='store_true',
                    help='额外输出 PDF（对照 + 译文，需要 Microsoft Edge）')
    ap.add_argument('--layout', action='store_true',
                    help='额外输出原版式对照 PDF（左原文页 / 右译文页）')
    ap.add_argument('--no-cache', action='store_true',
                    help='忽略已有翻译缓存（新结果仍写入缓存路径）')
    ap.add_argument('--jobs', type=int, default=4, help='并发翻译线程数（默认 4）')
    ap.add_argument('--provider', choices=PROVIDERS, default='auto',
                    help='翻译服务（默认 auto：Bing → MyMemory 回退）')
    ap.add_argument('--cache', metavar='PATH', default=None,
                    help='翻译缓存文件路径（默认用户缓存目录）')
    ap.add_argument('--glossary', metavar='PATH', default=None,
                    help='术语表 JSON 路径（默认使用包内 paper_translate/glossary/terms_zh.json）')
    ap.add_argument('--version', action='version',
                    version=f'paper-translate {__version__}')
    return ap


def main(argv: list[str] | None = None) -> int:
    """解析参数并执行主流程，返回进程退出码。"""
    if sys.platform == 'win32':
        try:
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except Exception:
            pass
    a = build_parser().parse_args(argv)
    from .pipeline import run
    return run(a)
