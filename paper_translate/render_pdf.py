# -*- coding: utf-8 -*-
"""C：Markdown 转 HTML、Edge 打印 PDF 与 pandoc 转 Word。"""
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

HTML_CSS = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: "Microsoft YaHei", "SimSun", sans-serif; font-size: 10.5pt;
       line-height: 1.7; color: #1a1a1a; margin: 0; }
h1 { font-size: 17pt; text-align: center; margin: 0 0 10pt; line-height: 1.4; }
h2 { font-size: 13pt; color: #1a5fb4; border-bottom: 1px solid #c9d7ea;
     padding-bottom: 3pt; margin: 16pt 0 8pt; page-break-after: avoid; }
p { margin: 0 0 8pt; text-align: justify; orphans: 2; widows: 2; }
blockquote { margin: 0 0 10pt; padding: 6pt 9pt; background: #f3f6fa;
             border-left: 3px solid #9ab6d8; color: #445; font-size: 9pt; }
blockquote p { margin: 0 0 2pt; }
hr { border: none; border-top: 1px solid #ccc; margin: 12pt 0; }
strong { color: #1a5fb4; }
"""


def _esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _inline(s):
    s = _esc(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'`(.+?)`', r'<code>\1</code>', s)
    return s


def md_to_html(lines: list[str], title: str) -> str:
    """把 Markdown 行列表转成带行内样式的 HTML 文档。"""
    lines = '\n'.join(lines).split('\n')
    out, buf, i = [], [], 0

    def flush_para():
        if buf:
            out.append('<p>' + '<br>'.join(buf) + '</p>')
            buf.clear()

    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith('> '):
            flush_para()
            q = []
            while i < len(lines) and lines[i].rstrip().startswith('> '):
                q.append(_inline(lines[i].rstrip()[2:]))
                i += 1
            out.append('<blockquote>' + '<br>'.join(q) + '</blockquote>')
            continue
        if ln == '---':
            flush_para()
            out.append('<hr>')
            i += 1
            continue
        if ln.startswith('# '):
            flush_para()
            out.append('<h1>' + _inline(ln[2:].strip()) + '</h1>')
            i += 1
            continue
        if ln.startswith('## '):
            flush_para()
            out.append('<h2>' + _inline(ln[3:].strip()) + '</h2>')
            i += 1
            continue
        if not ln.strip():
            flush_para()
            i += 1
            continue
        buf.append(_inline(ln))
        i += 1
    flush_para()
    return ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
            f'<title>{_esc(title)}</title><style>{HTML_CSS}</style></head><body>'
            + '\n'.join(out) + '</body></html>')


EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def _find_edge():
    candidates = list(EDGE_PATHS)
    for name in ('msedge', 'microsoft-edge'):
        p = shutil.which(name)
        if p:
            candidates.append(p)
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def html_to_pdf(html_text: str, pdf_path: str) -> bool:
    """用 Edge 无头模式把 HTML 打成 PDF；找不到 Edge 时打印提示并返回 False。"""
    edge = _find_edge()
    if not edge:
        print("  转 PDF 失败：未找到 Microsoft Edge")
        return False
    # 先删旧文件，避免轮询误认上一次的输出
    if os.path.exists(pdf_path):
        try:
            os.remove(pdf_path)
        except OSError:
            pass
    with tempfile.TemporaryDirectory(prefix='tp_pdf_') as tmpd:
        html_path = os.path.join(tmpd, 'paper.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_text)
        prof = os.path.join(tmpd, 'edge_profile')
        url = Path(html_path).resolve().as_uri()
        try:
            r = subprocess.run(
                [edge, '--headless=new', '--disable-gpu', '--no-pdf-header-footer',
                 '--virtual-time-budget=8000',
                 f'--user-data-dir={prof}', f'--print-to-pdf={pdf_path}', url],
                capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            print("  转 PDF 失败：Microsoft Edge 执行超时")
            return False
        except OSError as e:
            print(f"  转 PDF 失败：无法运行 Microsoft Edge（{e}）")
            return False
        # Edge 启动器会先返回，PDF 由子进程稍后写出 → 轮询等文件落盘且大小稳定
        deadline, last = time.time() + 90, -1
        while time.time() < deadline:
            if os.path.exists(pdf_path):
                sz = os.path.getsize(pdf_path)
                if sz > 1000 and sz == last:
                    return True
                last = sz
            time.sleep(0.5)
        print("  转 PDF 失败：",
              (r.stderr or b'').decode('utf-8', 'ignore')[:200])
    return False


def markdown_to_docx(md_path: str, docx_path: str) -> bool:
    """用 pandoc 把 Markdown 转成 docx；找不到 pandoc 时打印提示并返回 False。"""
    pandoc = shutil.which('pandoc')
    if not pandoc:
        cand = os.path.join(os.environ.get('LOCALAPPDATA', ''),
                            'Pandoc', 'pandoc.exe')
        if os.path.exists(cand):
            pandoc = cand
    if not pandoc:
        print("  转 Word 失败：未找到 pandoc（请安装 pandoc 并加入 PATH）")
        return False
    try:
        r = subprocess.run([pandoc, md_path, '-o', docx_path],
                           capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        print("  转 Word 失败：pandoc 执行超时")
        return False
    except OSError as e:
        print(f"  转 Word 失败：无法运行 pandoc（{e}）")
        return False
    if r.returncode != 0:
        msg = (r.stderr or b'').decode('utf-8', 'ignore')[:200]
        print("  转 Word 失败：", msg.strip() or f"pandoc 退出码 {r.returncode}")
        return False
    return True
