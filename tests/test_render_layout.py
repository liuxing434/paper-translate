import contextlib
import io
import os
import sys
import unittest
from unittest.mock import patch

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate import render_layout


class TestRenderLayoutHelpers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.font = render_layout._pick_font()
        if not cls.font:
            raise unittest.SkipTest('未找到中文字体')
        cls.font_obj = pymupdf.Font(fontfile=cls.font)

    def test_rich_units(self):
        token_map = {'F1': (10, 10, 30, 20)}
        units = render_layout._rich_units(
            '值 [[F1]] 文本', token_map, 10, 10, self.font_obj)
        self.assertIsNotNone(units)
        formulas = [u for u in units if u['kind'] == 'formula']
        self.assertEqual(len(formulas), 1)
        f = formulas[0]
        self.assertEqual(f['name'], 'F1')
        self.assertEqual(f['pad'], 1.0)
        self.assertAlmostEqual(f['width'], 22.0)
        self.assertAlmostEqual(f['height'], 10.0)
        spaces = [u for u in units if u['kind'] == 'space']
        self.assertTrue(spaces)
        for sp in spaces:
            self.assertAlmostEqual(sp['width'], 1.1)
        self.assertIsNone(render_layout._rich_units(
            '值 [[F9]]', {}, 10, 10, self.font_obj))

    def test_wrap_rich_units(self):
        units = [
            {'kind': 'text', 'text': 'a', 'width': 20},
            {'kind': 'text', 'text': 'b', 'width': 20},
            {'kind': 'text', 'text': '，', 'width': 20},
        ]
        lines = render_layout._wrap_rich_units(units, 45)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0][0]['text'], 'a')
        self.assertEqual(lines[1][0]['text'], 'b')
        self.assertEqual(lines[1][1]['text'], '，')

        no_end = [
            {'kind': 'text', 'text': '（', 'width': 10},
            {'kind': 'text', 'text': 'aaaa', 'width': 40},
        ]
        lines2 = render_layout._wrap_rich_units(no_end, 45)
        self.assertEqual(len(lines2), 1)
        self.assertEqual(lines2[0][0]['text'], '（')
        self.assertIsNone(render_layout._wrap_rich_units(
            [{'kind': 'text', 'text': 'x', 'width': 100}], 50))

    def test_plan_rich_layout(self):
        token_map = {'F1': (10, 10, 30, 20)}
        plan = render_layout._plan_rich_layout(
            '值 [[F1]] 文本', token_map, 200, 100, 10, 10, self.font_obj)
        self.assertIsNotNone(plan)
        self.assertGreaterEqual(plan['fs'], 4.8)
        self.assertLessEqual(plan['fs'], 10.0)
        self.assertTrue(plan['lines'])
        too_narrow = render_layout._plan_rich_layout(
            '值 [[F1]] 文本', token_map, 1.0, 100, 10, 10, self.font_obj)
        self.assertIsNone(too_narrow)


class TestLayoutMissingFont(unittest.TestCase):
    def test_missing_font_returns_false(self):
        doc = pymupdf.open()
        out = io.StringIO()
        with patch('paper_translate.render_layout._pick_font', return_value=None), \
                contextlib.redirect_stdout(out):
            ok = render_layout.layout_translate(
                doc, {}, 'unused.pdf', engine=None, apply_terms=lambda s: s)
        doc.close()
        self.assertFalse(ok)
        self.assertIn('未找到中文字体', out.getvalue())


if __name__ == '__main__':
    unittest.main()
