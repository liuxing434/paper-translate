# -*- coding: utf-8 -*-
"""在桌面创建“论文翻译”快捷方式（带图标，可把 PDF 拖到图标上翻译）。"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BAT = os.path.join(HERE, '翻译论文.bat')
ICON = os.path.join(HERE, 'assets', 'paper-translate.ico')


def main() -> int:
    if os.name != 'nt':
        print('仅支持 Windows。')
        return 1
    for p in (BAT, ICON):
        if not os.path.exists(p):
            print(f'找不到文件：{p}')
            return 1
    desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
    if not os.path.isdir(desktop):
        print(f'找不到桌面目录：{desktop}')
        return 1

    lnk = os.path.join(desktop, '论文翻译.lnk')
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        "$s = $ws.CreateShortcut($env:PT_LNK); "
        "$s.TargetPath = $env:PT_BAT; "
        "$s.WorkingDirectory = $env:PT_DIR; "
        "$s.IconLocation = $env:PT_ICO + ',0'; "
        "$s.Description = '论文翻译：把 PDF 拖到图标上即可'; "
        "$s.Save()"
    )
    env = dict(os.environ, PT_LNK=lnk, PT_BAT=BAT, PT_DIR=HERE, PT_ICO=ICON)
    try:
        r = subprocess.run(
            ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', ps],
            env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    except Exception as e:
        print(f'创建快捷方式失败：{e}')
        return 1
    if r.returncode != 0:
        msg = (r.stderr or r.stdout or '').strip()
        print('创建快捷方式失败：' + msg[:300])
        return 1

    print(f'已创建桌面快捷方式：{lnk}')
    print('把 PDF 文件拖到桌面“论文翻译”图标上即可开始翻译（等价于 --plain --layout）。')
    print('快捷方式指向当前文件夹，请不要移动或删除它。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
