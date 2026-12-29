# -*- coding: utf-8 -*-
"""B：翻译缓存。"""
import hashlib
import json
import os
import sys
import threading

CACHE_SCHEMA = 'v2'

_SAVE_LOCK = threading.Lock()


def default_cache_path() -> str:
    """默认缓存路径：Windows 为 %LOCALAPPDATA%\\paper-translate\\cache.json，其他为 XDG 缓存目录。"""
    if os.name == 'nt':
        local = os.environ.get('LOCALAPPDATA')
        if local:
            return os.path.join(local, 'paper-translate', 'cache.json')
        return os.path.join(os.path.expanduser('~'), '.cache', 'paper-translate', 'cache.json')
    xdg = os.environ.get('XDG_CACHE_HOME')
    base = xdg if xdg else os.path.join(os.path.expanduser('~'), '.cache')
    return os.path.join(base, 'paper-translate', 'cache.json')


def make_key(src: str, provider: str = 'auto', target_lang: str = 'zh-CN') -> str:
    """生成缓存键：md5(f"{CACHE_SCHEMA}\\0{provider}\\0{target_lang}\\0{src}")。"""
    raw = f"{CACHE_SCHEMA}\0{provider}\0{target_lang}\0{src}"
    return hashlib.md5(raw.encode('utf-8')).hexdigest()


def load_cache(path: str | None = None) -> dict[str, str]:
    """读取缓存；文件不存在或损坏返回 {}。None 使用默认路径。"""
    p = path if path is not None else default_cache_path()
    try:
        with open(p, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_cache(cache: dict[str, str], path: str | None = None) -> None:
    """原子写入缓存（线程锁 + 临时文件 + os.replace）；失败打印警告不抛出。"""
    p = path if path is not None else default_cache_path()
    tmp = None
    with _SAVE_LOCK:
        try:
            parent = os.path.dirname(os.path.abspath(p))
            os.makedirs(parent, exist_ok=True)
            tmp = p + f'.tmp.{os.getpid()}.{threading.get_ident()}'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(cache, f, indent=1, ensure_ascii=False)
            os.replace(tmp, p)
            tmp = None
        except Exception as e:
            print(f"警告：保存缓存失败：{e}", file=sys.stderr)
        finally:
            if tmp and os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except Exception:
                    pass
