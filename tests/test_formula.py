import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate.formula import (
    accepted_translation,
    formula_refs_for_display,
    to_sentinels,
)


class TestFormula(unittest.TestCase):
    def test_to_sentinels(self):
        self.assertEqual(to_sentinels(''), '')
        self.assertEqual(to_sentinels('plain text'), 'plain text')
        self.assertEqual(
            to_sentinels('value [[F1]] and [[F12]]'),
            'value XFORMULA1X and XFORMULA12X',
        )

    def test_accepted_translation_ok(self):
        self.assertEqual(
            accepted_translation('XFORMULA1X and XFORMULA2X',
                                 '值 XFORMULA1X 和 XFORMULA2X。'),
            '值 [[F1]] 和 [[F2]]。',
        )

    def test_accepted_translation_missing_extra_wrong(self):
        self.assertEqual(
            accepted_translation('XFORMULA1X and XFORMULA2X',
                                 '值 XFORMULA1X。'),
            '',
        )
        self.assertEqual(
            accepted_translation('XFORMULA1X',
                                 '值 XFORMULA1X 和 XFORMULA2X。'),
            '',
        )
        self.assertEqual(
            accepted_translation('XFORMULA1X and XFORMULA2X',
                                 '值 XFORMULA1X 和 XFORMULA3X。'),
            '',
        )
        self.assertEqual(accepted_translation('XFORMULA1X', ''), '')

    def test_accepted_translation_fixes(self):
        self.assertEqual(
            accepted_translation('XFORMULA1X', 'XFORMULA1X号星'),
            '第 [[F1]] 颗恒星',
        )
        self.assertEqual(
            accepted_translation('XFORMULA1X', '值 XFORMULA1X ，好'),
            '值 [[F1]]，好',
        )

    def test_formula_refs_for_display(self):
        self.assertEqual(
            formula_refs_for_display('见 [[F1]] 与 [[F12]]'),
            '见 (公式 1) 与 (公式 12)',
        )
        self.assertEqual(formula_refs_for_display('无公式'), '无公式')


if __name__ == '__main__':
    unittest.main()
