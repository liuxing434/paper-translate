import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate.translate import (
    PROVIDERS,
    TranslationEngine,
    build_translator,
)
from paper_translate.translate import cache as cache_mod
from paper_translate.translate import glossary as glossary_mod
from paper_translate.translate.base import bad_translation


class TestCache(unittest.TestCase):
    def test_make_key(self):
        k1 = cache_mod.make_key('Hello world')
        k2 = cache_mod.make_key('Hello world')
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, cache_mod.make_key('Hello world', provider='bing'))
        self.assertNotEqual(k1, cache_mod.make_key('Hello world', target_lang='en'))
        self.assertNotEqual(k1, cache_mod.make_key('Hello world!'))
        expected = hashlib.md5(
            f"{cache_mod.CACHE_SCHEMA}\0auto\0zh-CN\0Hello world".encode('utf-8')
        ).hexdigest()
        self.assertEqual(k1, expected)

    def test_load_cache_cases(self):
        with tempfile.TemporaryDirectory() as td:
            missing = os.path.join(td, 'none.json')
            self.assertEqual(cache_mod.load_cache(missing), {})
            corrupt = os.path.join(td, 'corrupt.json')
            with open(corrupt, 'w', encoding='utf-8') as f:
                f.write('{not json')
            self.assertEqual(cache_mod.load_cache(corrupt), {})
            nondict = os.path.join(td, 'list.json')
            with open(nondict, 'w', encoding='utf-8') as f:
                f.write('[1, 2]')
            self.assertEqual(cache_mod.load_cache(nondict), {})

    def test_save_cache_roundtrip_and_atomic(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, 'cache.json')
            cache_mod.save_cache({'k': '译文'}, path)
            self.assertEqual(cache_mod.load_cache(path), {'k': '译文'})
            self.assertEqual(os.listdir(td), ['cache.json'])
            # 正常替换
            cache_mod.save_cache({'k': '新译文'}, path)
            self.assertEqual(cache_mod.load_cache(path), {'k': '新译文'})
            # os.replace 失败时保留旧文件并清理临时文件
            with patch.object(cache_mod.os, 'replace', side_effect=OSError('boom')):
                with contextlib.redirect_stderr(io.StringIO()):
                    cache_mod.save_cache({'k': '不应写入'}, path)
            self.assertEqual(cache_mod.load_cache(path), {'k': '新译文'})
            self.assertEqual(os.listdir(td), ['cache.json'])


class TestGlossary(unittest.TestCase):
    def test_default_glossary_resource_in_package(self):
        resource = glossary_mod.default_glossary()
        self.assertTrue(resource.is_file())
        self.assertIn(
            'paper_translate/glossary/terms_zh.json',
            str(resource).replace('\\', '/'),
        )
        self.assertEqual(len(glossary_mod.load_glossary()), 16)

    def test_default_glossary_matches_old_order(self):
        expected = [
            ('索引词', '关键词'), ('星星', '恒星'),
            ('杆的形状', '磁极形状'), ('杆形状', '磁极形状'),
            ('极柱的形状', '磁极形状'), ('极柱形状', '磁极形状'),
            ('磁极的形状', '磁极形状'), ('半径距离', '径向距离'),
            ('最佳最佳', '最优'), ('最佳适应度', '最优适应度'),
            ('适应值', '适应度'), ('健身值', '适应度'),
            ('适合度', '适应度'), ('磁通量密度', '磁通密度'),
            ('磁场密度', '磁通密度'), ('帝国主义竞争', '帝国竞争'),
        ]
        terms = glossary_mod.load_glossary()
        self.assertEqual(len(terms), 16)
        self.assertEqual(terms, expected)

    def test_list_format_and_missing(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, 'terms.json')
            with open(p, 'w', encoding='utf-8') as f:
                json.dump({'terms': [['a', 'b'], ['c', 'd']]}, f)
            self.assertEqual(
                glossary_mod.load_glossary(p), [('a', 'b'), ('c', 'd')])
            missing = os.path.join(td, 'missing.json')
            with self.assertRaises(ValueError):
                glossary_mod.load_glossary(missing)

    def test_apply_terms(self):
        terms = [('星星', '恒星'), ('最佳最佳', '最优')]
        self.assertEqual(
            glossary_mod.apply_terms('星星和最佳最佳结果', terms),
            '恒星和最优结果',
        )
        self.assertEqual(glossary_mod.apply_terms('', terms), '')
        self.assertEqual(glossary_mod.apply_terms('无变化', terms), '无变化')


class TestBadAndBuild(unittest.TestCase):
    def test_bad_translation(self):
        self.assertTrue(bad_translation(''))
        self.assertTrue(bad_translation('MYMEMORY WARNING: limit'))
        self.assertTrue(bad_translation('[翻译失败] something'))
        self.assertFalse(bad_translation('正常译文'))

    def test_build_translator_missing_keys(self):
        self.assertEqual(
            PROVIDERS, ('auto', 'bing', 'mymemory', 'openai', 'deepl'))
        with patch.dict(os.environ, {'OPENAI_API_KEY': '', 'DEEPL_API_KEY': ''}):
            with self.assertRaises(ValueError) as cm:
                build_translator('openai')
            self.assertIn('OPENAI_API_KEY', str(cm.exception))
            with self.assertRaises(ValueError) as cm2:
                build_translator('deepl')
            self.assertIn('DEEPL_API_KEY', str(cm2.exception))
            with self.assertRaises(ValueError):
                build_translator('unknown')


class FakeTranslator:
    def __init__(self, name, fn):
        self.name = name
        self.fn = fn
        self.calls = []
        self.refreshes = 0

    def translate(self, text):
        self.calls.append(text)
        return self.fn(text)

    def refresh(self):
        self.refreshes += 1


def make_factory(behaviors):
    fakes = {}

    def factory(name):
        if name not in fakes:
            fakes[name] = FakeTranslator(name, behaviors[name])
        return fakes[name]

    return factory, fakes


class TestTranslationEngine(unittest.TestCase):
    def _run(self, provider, behaviors, pending, **kwargs):
        factory, fakes = make_factory(behaviors)
        kwargs.setdefault('attempts', 2)
        with patch('paper_translate.translate.build_translator', side_effect=factory), \
                patch('paper_translate.translate.time.sleep', return_value=None):
            engine = TranslationEngine(provider, **kwargs)
            result = engine.translate_pending(pending) if pending is not None else None
        return engine, result, fakes

    def test_success_and_translate_one(self):
        behaviors = {
            'bing': lambda t: '译:' + t,
            'mymemory': lambda t: '回退:' + t,
        }
        factory, fakes = make_factory(behaviors)
        with patch('paper_translate.translate.build_translator', side_effect=factory), \
                patch('paper_translate.translate.time.sleep', return_value=None):
            engine = TranslationEngine('bing', attempts=2, jobs=1)
            result = engine.translate_pending([('k1', 'Hello'), ('k2', 'World')])
            single = engine.translate_one('Single')
        self.assertEqual(result, {'k1': '译:Hello', 'k2': '译:World'})
        self.assertEqual(engine.cache, {'k1': '译:Hello', 'k2': '译:World'})
        self.assertEqual(single, '译:Single')
        self.assertEqual(len(fakes['bing'].calls), 3)

    def test_retry_then_success(self):
        state = {'n': 0}

        def flaky(t):
            state['n'] += 1
            if state['n'] < 3:
                return ''
            return '重试成功'

        _, result, fakes = self._run(
            'bing', {'bing': flaky}, [('k', 'text')], attempts=3, jobs=1)
        self.assertEqual(result, {'k': '重试成功'})
        self.assertEqual(len(fakes['bing'].calls), 3)
        self.assertEqual(fakes['bing'].refreshes, 2)

    def test_formula_placeholder_failure(self):
        _, result, _ = self._run(
            'bing', {'bing': lambda t: '缺少占位符'},
            [('k', 'Value XFORMULA1X here.')], attempts=2, jobs=1)
        self.assertEqual(result, {'k': ''})

    def test_auto_fallback_and_explicit_no_fallback(self):
        def fail(t):
            raise RuntimeError('network down')

        _, result, fakes = self._run(
            'auto', {'bing': fail, 'mymemory': lambda t: '回退译文'},
            [('k', 'Hello')], attempts=2, jobs=1)
        self.assertEqual(result, {'k': '回退译文'})
        self.assertEqual(len(fakes['bing'].calls), 2)
        self.assertEqual(fakes['bing'].refreshes, 1)
        self.assertEqual(len(fakes['mymemory'].calls), 1)

        _, result2, fakes2 = self._run(
            'bing', {'bing': fail, 'mymemory': lambda t: '不应调用'},
            [('k', 'Hello')], attempts=2, jobs=1)
        self.assertEqual(result2, {'k': ''})
        self.assertNotIn('mymemory', fakes2)

    def test_cache_only_success_and_progress_save(self):
        def selective(t):
            if t == 'ok':
                return '成功'
            raise RuntimeError('fail')

        engine, result, _ = self._run(
            'bing', {'bing': selective}, [('k1', 'ok'), ('k2', 'bad')],
            attempts=1, jobs=1)
        self.assertEqual(result, {'k1': '成功', 'k2': ''})
        self.assertEqual(engine.cache, {'k1': '成功'})

        saves = []
        progress = []
        pending = [(f'k{i}', f'text {i}') for i in range(25)]
        _, res2, _ = self._run(
            'bing', {'bing': lambda t: '译:' + t}, pending,
            attempts=1, jobs=2,
            save=lambda: saves.append(1),
            progress=lambda d, tot: progress.append((d, tot)),
        )
        self.assertEqual(len(res2), 25)
        self.assertEqual(saves, [1, 1, 1])
        self.assertEqual(progress, [(10, 25), (20, 25), (25, 25)])

    def test_concurrent_results_complete(self):
        pending = [(f'k{i}', f'src{i}') for i in range(6)]
        engine, result, _ = self._run(
            'auto',
            {'bing': lambda t: '译:' + t, 'mymemory': lambda t: '回退:' + t},
            pending, attempts=1, jobs=2)
        self.assertEqual(
            result, {f'k{i}': f'译:src{i}' for i in range(6)})
        self.assertEqual(set(engine.cache), set(result))


if __name__ == '__main__':
    unittest.main()
