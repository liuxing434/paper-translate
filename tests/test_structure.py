import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate.structure import (
    filter_short_paras,
    merge_cross_page,
    merge_paragraphs,
    order_blocks,
    smart_join,
)


def block(bbox, text, size=10.0, rich_text=None, formula_tokens=None, **kw):
    b = {
        'bbox': bbox,
        'text': text,
        'size': size,
        'rich_text': text if rich_text is None else rich_text,
        'formula_tokens': formula_tokens or [],
    }
    b.update(kw)
    return b


class TestSmartJoin(unittest.TestCase):
    def test_join_rules(self):
        self.assertEqual(smart_join('', 'abc'), 'abc')
        self.assertEqual(smart_join('abc', ''), 'abc')
        self.assertEqual(smart_join('中文', '内容'), '中文内容')
        self.assertEqual(smart_join('hello', 'world'), 'hello world')
        self.assertEqual(smart_join('trans-', 'lation'), 'trans-lation')
        self.assertEqual(smart_join('hello', ', world'), 'hello, world')


class TestOrderBlocks(unittest.TestCase):
    def test_single_column_by_y(self):
        b1 = block((50, 200, 250, 220), 'third line of text')
        b2 = block((50, 100, 250, 120), 'first line of text')
        b3 = block((50, 150, 250, 170), 'second line of text')
        res = order_blocks([b1, b2, b3], 600, 800)
        self.assertEqual(len(res), 1)
        self.assertEqual([b['text'] for b in res[0]],
                         ['first line of text', 'second line of text',
                          'third line of text'])

    def test_two_columns_with_span_title(self):
        w, h = 600, 800
        title = block((50, 30, 550, 60), 'A full width title', size=16)
        left = block((50, 100, 250, 250), 'Left column body text here.')
        right = block((350, 100, 550, 250), 'Right column body text here.')
        res = order_blocks([right, left, title], w, h)
        self.assertEqual(len(res), 3)
        self.assertEqual(res[0][0]['text'], 'A full width title')
        self.assertEqual(res[1][0]['text'], 'Left column body text here.')
        self.assertEqual(res[2][0]['text'], 'Right column body text here.')

    def test_two_sides_too_short_is_single_column(self):
        w, h = 600, 800
        left = block((50, 100, 250, 140), 'Short left block text.')
        right = block((350, 100, 550, 140), 'Short right block text.')
        res = order_blocks([right, left], w, h)
        self.assertEqual(len(res), 1)
        self.assertEqual([b['text'] for b in res[0]],
                         ['Short left block text.', 'Short right block text.'])


class TestMergeParagraphs(unittest.TestCase):
    def test_sentence_end_and_indent_break(self):
        b1 = block((50, 100, 250, 120), 'First sentence.')
        b2 = block((50, 122, 250, 142), 'Second sentence.')
        paras = merge_paragraphs([b1, b2], page_w=600)
        self.assertEqual(len(paras), 2)
        self.assertEqual(paras[0]['text'], 'First sentence.')
        self.assertEqual(paras[1]['text'], 'Second sentence.')

        c1 = block((50, 100, 250, 120), 'Alpha part')
        c2 = block((50, 120, 250, 140), 'beta part')
        c3 = block((70, 140, 250, 160), 'Gamma new paragraph')
        paras2 = merge_paragraphs([c1, c2, c3], page_w=600)
        self.assertEqual(len(paras2), 2)
        self.assertEqual(paras2[0]['text'], 'Alpha part beta part')
        self.assertEqual(paras2[1]['text'], 'Gamma new paragraph')

    def test_special_blocks_kept_separately(self):
        normal1 = block((50, 100, 250, 120), 'Normal running text begins')
        header = block((50, 122, 250, 132), 'Running Header Text',
                       size=9, running_margin=True)
        normal2 = block((50, 140, 250, 160), 'continues after the header')
        table = block((50, 180, 250, 200), 'Table cell content',
                      table_like=True)
        formula = block((50, 220, 250, 240), 'x plus y equals z',
                        formula_like=True)
        holes = block((50, 260, 250, 280), 'holey fragment', holes=True)
        paras = merge_paragraphs(
            [normal1, header, normal2, table, formula, holes], page_w=600)
        self.assertEqual(len(paras), 5)
        self.assertEqual(paras[0]['text'], 'Normal running text begins')
        self.assertTrue(paras[1]['raw_only'])
        self.assertTrue(paras[1]['preserve'])
        self.assertEqual(paras[2]['text'], 'continues after the header')
        self.assertTrue(paras[3]['raw_only'])
        self.assertTrue(paras[4]['raw_only'])

    def test_formula_token_rename_and_merge(self):
        b1 = block(
            (50, 100, 250, 120), 'value [[F1]]',
            rich_text='value [[F1]]',
            formula_tokens=[('F1', (10, 10, 20, 20))],
        )
        b2 = block(
            (50, 120, 250, 140), 'plus [[F1]]',
            rich_text='plus [[F1]]',
            formula_tokens=[('F1', (30, 10, 40, 20))],
        )
        paras = merge_paragraphs([b1, b2], page_w=600)
        self.assertEqual(len(paras), 1)
        p = paras[0]
        self.assertEqual(p['text'], 'value [[F1]] plus [[F2]]')
        self.assertEqual(p['display'], 'value (公式 1) plus (公式 2)')
        self.assertEqual(set(p['formula_tokens']), {'F1', 'F2'})


class TestFilterAndCrossPage(unittest.TestCase):
    def test_filter_short_paras(self):
        paras = [
            {'display': 'ab'},
            {'display': 'abcd'},
            {'display': '中文'},
        ]
        kept = filter_short_paras(paras)
        self.assertEqual([p['display'] for p in kept], ['abcd', '中文'])

    def test_merge_cross_page(self):
        tail = ('This is a very long paragraph that continues onto the next '
                'page and does not end here')
        head = 'with the continuation of the same sentence.'
        pages = [
            {'no': 0, 'width': 600,
             'paras': [{'text': tail, 'display': tail, 'formula_tokens': {},
                        'holes': False, 'raw_only': False, 'preserve': False}]},
            {'no': 1, 'width': 600,
             'paras': [{'text': head, 'display': head, 'formula_tokens': {},
                        'holes': False, 'raw_only': False, 'preserve': False}]},
        ]
        merge_cross_page(pages)
        self.assertEqual(pages[0]['paras'][-1]['text'], tail + ' ' + head)
        self.assertEqual(len(pages[1]['paras']), 0)

    def test_cross_page_no_merge_for_special_paras(self):
        long_tail = ('This is a very long paragraph that continues onto the next '
                     'page and does not end here')
        def make_pages(tail_extra=None, head_extra=None, head_text='continuation text here'):
            tail_p = {'text': long_tail, 'display': long_tail,
                      'formula_tokens': {}, 'holes': False,
                      'raw_only': False, 'preserve': False}
            if tail_extra:
                tail_p.update(tail_extra)
            head_p = {'text': head_text, 'display': head_text,
                      'formula_tokens': {}, 'holes': False,
                      'raw_only': False, 'preserve': False}
            if head_extra:
                head_p.update(head_extra)
            return [
                {'no': 0, 'width': 600, 'paras': [tail_p]},
                {'no': 1, 'width': 600, 'paras': [head_p]},
            ]
        for pages in (
            make_pages(tail_extra={'raw_only': True}),
            make_pages(tail_extra={'holes': True}),
            make_pages(head_extra={'raw_only': True}),
            make_pages(head_text='[1] Reference entry starts here.'),
        ):
            merge_cross_page(pages)
            self.assertEqual(pages[0]['paras'][-1]['text'], long_tail)
            self.assertEqual(len(pages[1]['paras']), 1)


if __name__ == '__main__':
    unittest.main()
