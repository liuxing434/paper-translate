# -*- coding: utf-8 -*-
"""拖拽/快捷方式启动器：先确认依赖可用，再调用 paper_translate.cli.main。"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REQUIRED = ('pymupdf', 'curl_cffi')


def _try_import(mod):
    """返回 (ok, kind, err)；kind 为 'import'（没装）或 'dll'（装了但加载失败）。"""
    try:
        __import__(mod)
        return True, '', None
    except ImportError as e:
        return False, 'import', e
    except Exception as e:
        return False, 'dll', e


def ensure_deps() -> bool:
    if sys.version_info < (3, 10):
        print(f"当前 Python {sys.version.split()[0]} 过旧，请安装 Python 3.12：https://www.python.org/downloads/")
        return False

    missing = []
    for mod in REQUIRED:
        ok, kind, err = _try_import(mod)
        if ok:
            continue
        if kind == 'dll':
            print(f"依赖 {mod} 加载失败：{err}")
            print("这通常是因为 Python 版本与 PyMuPDF 不匹配，请改用 Python 3.12 后重试。")
            return False
        missing.append(mod)

    if missing:
        req = os.path.join(HERE, 'requirements.txt')
        print(f"缺少依赖：{', '.join(missing)}，正在自动安装 requirements.txt ...")
        print(f'  "{sys.executable}" -m pip install -r "{req}"')
        try:
            rc = subprocess.call([sys.executable, '-m', 'pip', 'install', '-r', req])
        except Exception as e:
            print(f"自动安装失败：{e}")
            rc = 1
        if rc != 0:
            print("请手动运行上面的 pip 命令安装依赖后重试。")
            return False
        for mod in REQUIRED:
            ok, kind, err = _try_import(mod)
            if not ok:
                print(f"依赖 {mod} 仍无法导入：{err}")
                if kind == 'dll':
                    print("请改用 Python 3.12 后重试。")
                return False

    return True


def main() -> int:
    args = sys.argv[1:]
    if not args or not args[0].strip():
        print("把 PDF 文件拖到这个图标上即可翻译（等价于 --plain --layout）。")
        print("也可以先双击“创建桌面快捷方式.bat”，在桌面生成带图标的入口。")
        print("命令行用法：python translate_paper.py 论文.pdf --plain --layout")
        return 0
    if not ensure_deps():
        return 2
    from paper_translate.cli import main as cli_main
    return cli_main(args)


if __name__ == '__main__':
    sys.exit(main())
