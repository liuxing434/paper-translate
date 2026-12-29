import contextlib
import io
import os
import sys
import tempfile
import unittest
from collections import Counter

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate import extract


def make_synthetic_pdf(path):
    doc = pymupdf.open()
    for i in range(3):
        page = doc.new_page(width=595, height=842)
        page.insert_text((50, 30), 'Journal of Synthetic Testing', fontsize=9)
        page.insert_text((270, 825), str(i + 1), fontsize=9)
        if i == 0:
            page.insert_text((160, 100), 'A Synthetic Study of Testing', fontsize=16)
        page.insert_text((50, 150), 'Left column first sentence in the paper.', fontsize=11)
        page.insert_text((50, 180), 'Left column second sentence follows here.', fontsize=11)
        page.insert_text((50, 210), 'Left column third sentence completes text.', fontsize=11)
        page.insert_text((330, 150), 'Right column first sentence in the paper.', fontsize=11)
        page.insert_text((330, 180), 'Right column second sentence follows here.', fontsize=11)
        page.insert_text((330, 210), 'Right column third sentence completes text.', fontsize=11)
    doc.save(path)
    doc.close()


class TestHelpers(unittest.TestCase):
    def test_join_block_text(self):
        self.assertEqual(extract.join_block_text('trans-\nlation'), 'translation')
        self.assertEqual(extract.join_block_text('hello\nworld'), 'hello world')
        self.assertEqual(extract.join_block_text('co\u00adoperate'), 'cooperate')
        self.assertEqual(extract.join_block_text('a  \n  b\t c'), 'a b c')

    def test_is_running_margin_boundaries(self):
        page_h = 842
        self.assertFalse(extract.is_running_margin((0, 10, 100, 84), 11.0, page_h))
        self.assertTrue(extract.is_running_margin((0, 10, 100, 84), 10.0, page_h))
        self.assertFalse(extract.is_running_margin((0, 10, 100, 84.5), 10.0, page_h))
        self.assertTrue(extract.is_running_margin((0, 782, 100, 814), 10.0, page_h))
        self.assertFalse(extract.is_running_margin((0, 781, 100, 814), 10.0, page_h))
        self.assertFalse(extract.is_running_margin((0, 782, 100, 813), 10.0, page_h))


class TestExtractSynthetic(unittest.TestCase):
    def test_extract_pages_and_fields(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'synthetic.pdf')
            make_synthetic_pdf(pdf)
            doc = pymupdf.open(pdf)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    pages = extract.extract(doc)
                self.assertEqual(len(pages), 3)
                required = {
                    'bbox', 'text', 'size', 'rot', 'rich_text',
                    'formula_tokens', 'holes', 'table_like',
                    'running_margin',
                }
                all_text = ''
                for p in pages:
                    self.assertEqual(set(p.keys()) >= {'no', 'w', 'h', 'blocks'}, True)
                    self.assertAlmostEqual(p['w'], 595, places=1)
                    self.assertAlmostEqual(p['h'], 842, places=1)
                    for b in p['blocks']:
                        self.assertTrue(required <= set(b.keys()))
                        self.assertIsInstance(b['rich_text'], str)
                        self.assertIsInstance(b['formula_tokens'], list)
                        self.assertIsInstance(b['holes'], bool)
                        self.assertIsInstance(b['table_like'], bool)
                        # formula_like 仅在标记为公式块时写出，未标记按 False 处理
                        self.assertIsInstance(b.get('formula_like', False), bool)
                        if b.get('formula_anchor'):
                            self.assertTrue(b.get('formula_like'))
                        all_text += b['text'] + '\n'
                self.assertNotIn('Journal of Synthetic Testing', all_text)
                self.assertIn('Synthetic Study', all_text)
                self.assertIn('Left column first sentence', all_text)
                self.assertIn('Right column first sentence', all_text)

                blocks, freq = extract.extract_page_blocks(doc[0])
                self.assertIsInstance(blocks, list)
                self.assertIsInstance(freq, Counter)
                self.assertIn('JournalofSyntheticTesting', freq)
                self.assertTrue(blocks)
            finally:
                doc.close()


if __name__ == '__main__':
    unittest.main()
