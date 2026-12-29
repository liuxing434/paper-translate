import argparse
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate import pipeline, render_layout


def make_pdf(path):
    doc = pymupdf.open()
    doc.new_page(width=595, height=842)
    page = doc[0]
    page.insert_text((100, 90), 'A Synthetic Study of Offline Translation', fontsize=16)
    page.insert_text((50, 150),
                     'This paper presents a synthetic evaluation of the proposed pipeline.',
                     fontsize=11)
    page.insert_text((50, 180),
                     'The second paragraph verifies that English content is translated.',
                     fontsize=11)
    page.insert_text((280, 825), '1', fontsize=9)

    doc.new_page(width=595, height=842)
    page = doc[1]
    page.insert_text((50, 150),
                     'The second page contains another paragraph for translation.',
                     fontsize=11)
    page.insert_text((50, 180),
                     'It checks that multiple pages are processed without errors.',
                     fontsize=11)
    page.insert_text((280, 825), '2', fontsize=9)
    doc.save(path)
    doc.close()


def make_args(pdf, cache_path, **overrides):
    base = dict(
        pdf=pdf, plain=True, docx=False, pdf_out=False, layout=False,
        no_cache=False, jobs=2, provider='auto', cache=cache_path,
        glossary=None,
    )
    base.update(overrides)
    return argparse.Namespace(**base)


class SuccessTranslator:
    name = 'fake'

    def translate(self, text):
        return '译文：' + text

    def refresh(self):
        pass


class FailingTranslator:
    name = 'fake-fail'

    def translate(self, text):
        raise RuntimeError('network down')

    def refresh(self):
        pass


class TestE2ESynthetic(unittest.TestCase):
    def _run(self, td, translator_cls, **arg_overrides):
        pdf = os.path.join(td, 'paper.pdf')
        make_pdf(pdf)
        cache_path = os.path.join(td, 'cache.json')
        args = make_args(pdf, cache_path, **arg_overrides)
        out = io.StringIO()
        with patch('paper_translate.translate.build_translator',
                   side_effect=lambda name: translator_cls()), \
                patch('paper_translate.translate.time.sleep', return_value=None), \
                contextlib.redirect_stdout(out):
            rc = pipeline.run(args)
        return rc, pdf, out.getvalue()

    def test_markdown_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            rc, pdf, _ = self._run(td, SuccessTranslator)
            self.assertEqual(rc, 0)
            base = os.path.splitext(pdf)[0]
            dual_path = base + '-对照.md'
            plain_path = base + '-译文.md'
            self.assertTrue(os.path.exists(dual_path))
            self.assertTrue(os.path.exists(plain_path))
            with open(dual_path, 'r', encoding='utf-8') as f:
                dual = f.read()
            with open(plain_path, 'r', encoding='utf-8') as f:
                plain = f.read()
            self.assertIn('**原文**', dual)
            self.assertIn('**译文**', dual)
            self.assertIn('译文：', dual)
            self.assertIn('译文：', plain)
            self.assertIn('A Synthetic Study of Offline Translation', dual)

    def test_layout_pdf(self):
        if not render_layout._pick_font():
            self.skipTest('未找到中文字体，跳过原版式 PDF 断言')
        with tempfile.TemporaryDirectory() as td:
            rc, pdf, _ = self._run(td, SuccessTranslator, plain=False, layout=True)
            self.assertEqual(rc, 0)
            base = os.path.splitext(pdf)[0]
            layout_path = base + '-原版对照.pdf'
            self.assertTrue(os.path.exists(layout_path))
            src = pymupdf.open(pdf)
            out = pymupdf.open(layout_path)
            try:
                self.assertEqual(out.page_count, src.page_count)
                self.assertAlmostEqual(out[0].rect.width, src[0].rect.width * 2, places=1)
                self.assertAlmostEqual(out[0].rect.height, src[0].rect.height, places=1)
            finally:
                src.close()
                out.close()

    def test_failure_preserves_english(self):
        with tempfile.TemporaryDirectory() as td:
            rc, pdf, stdout = self._run(td, FailingTranslator)
            self.assertEqual(rc, 0)
            base = os.path.splitext(pdf)[0]
            dual_path = base + '-对照.md'
            plain_path = base + '-译文.md'
            self.assertTrue(os.path.exists(dual_path))
            self.assertTrue(os.path.exists(plain_path))
            with open(dual_path, 'r', encoding='utf-8') as f:
                dual = f.read()
            with open(plain_path, 'r', encoding='utf-8') as f:
                plain = f.read()
            self.assertIn('This paper presents a synthetic evaluation', dual)
            self.assertIn('This paper presents a synthetic evaluation', plain)
            self.assertIn('未译成', stdout)


if __name__ == '__main__':
    unittest.main()
