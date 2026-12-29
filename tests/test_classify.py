import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate import classify


def para(text, bbox=(50, 100, 250, 120), display=None):
    return {
        'text': text,
        'display': text if display is None else display,
        'bbox': bbox,
    }


class TestKindOf(unittest.TestCase):
    def test_basic_kinds(self):
        self.assertEqual(classify.kind_of('这是一段中文正文，用于测试。'), 'zh')
        self.assertEqual(
            classify.kind_of('This is a simple English paragraph with enough words.'),
            'en',
        )

    def test_mixed_and_short(self):
        self.assertEqual(
            classify.kind_of('中文 This is a sufficiently long English sentence, '
                             'with enough words.'),
            'en',
        )
        self.assertEqual(classify.kind_of('Hi there'), 'skip')
        self.assertEqual(classify.kind_of('短文本'), 'skip')
        self.assertEqual(classify.kind_of('internationalization abbreviation'), 'skip')


class TestReferenceHeuristics(unittest.TestCase):
    def test_looks_like_ref(self):
        self.assertTrue(classify.looks_like_ref('[12] Smith J. A study. 2020.'))
        self.assertTrue(classify.looks_like_ref('Some title [J]. Journal, 2020.'))
        self.assertTrue(classify.looks_like_ref('doi:10.1000/xyz123'))
        self.assertTrue(classify.looks_like_ref('https://doi.org/10.1000/xyz123'))
        long_title = ('A long survey of many topics in the field that does not '
                      'start with a citation marker and mentions 10.1234/abcd in the body')
        self.assertFalse(classify.looks_like_ref(long_title))
        self.assertFalse(classify.looks_like_ref(
            'This is a normal paragraph about a topic without citation markers.'))

    def test_is_formula_junk(self):
        self.assertTrue(classify.is_formula_junk('ab'))
        self.assertTrue(classify.is_formula_junk('a b c d e'))
        self.assertFalse(classify.is_formula_junk('这是一段正常的中文正文'))
        long_ref = ('A. B. C. D. E. F. G. H. ' * 8).strip()
        self.assertGreater(len(long_ref), 120)
        self.assertFalse(classify.is_formula_junk(long_ref))
        self.assertFalse(classify.is_formula_junk('This is a normal sentence.'))

    def test_looks_like_equation(self):
        self.assertTrue(classify.looks_like_equation('y = ax + b (12)'))
        self.assertTrue(classify.looks_like_equation('a = b + c'))
        self.assertFalse(classify.looks_like_equation(''))
        self.assertFalse(classify.looks_like_equation(
            'a = b. Next sentence starts here.'))

    def test_is_pseudocode(self):
        self.assertTrue(classify.is_pseudocode('Algorithm 1 Black hole search'))
        self.assertTrue(classify.is_pseudocode('3: x ← 1'))
        self.assertTrue(classify.is_pseudocode('nStars := 30'))
        self.assertTrue(classify.is_pseudocode('nIterations: 100'))
        self.assertFalse(classify.is_pseudocode(
            'The variable nStars is used in the experiment.'))

    def test_mathy(self):
        self.assertTrue(classify.mathy('∫ f(x) dx = ∑ x_i'))
        self.assertFalse(classify.mathy('∫'))
        self.assertFalse(classify.mathy('Published in 2020 and 2021.'))
        self.assertFalse(classify.mathy('Proceedings 2020, volume 12, pages 1-9.'))


class TestRefRegionsParas(unittest.TestCase):
    def test_title_locate_and_bio(self):
        pages = [{
            'no': 0, 'width': 600,
            'paras': [
                para('Introduction text before references.',
                     bbox=(50, 60, 250, 80)),
                para('References', bbox=(50, 100, 200, 120)),
                para('[1] Smith J. A study. 2020.', bbox=(50, 130, 250, 150)),
                para('He received the award for his work.',
                     bbox=(50, 160, 250, 180)),
            ],
        }]
        info = classify.locate_ref_region_paras(pages)
        self.assertEqual(info['ref_pos'], (0, 1))
        self.assertEqual(info['ref_bbox'], (50, 100, 200, 120))
        self.assertEqual(info['bio_page'], 0)
        self.assertEqual(info['bio_bbox'], (50, 160, 250, 180))
        self.assertFalse(classify.in_ref_para(pages[0], 0, pages[0]['paras'][0], info))
        self.assertTrue(classify.in_ref_para(pages[0], 1, pages[0]['paras'][1], info))
        self.assertTrue(classify.in_ref_para(pages[0], 2, pages[0]['paras'][2], info))
        self.assertFalse(classify.in_ref_para(pages[0], 3, pages[0]['paras'][3], info))

    def test_fallback_and_dual_column(self):
        last = {
            'no': 1, 'width': 600,
            'paras': [
                para('[1] A. B. 2020.', display='[1] A. B. 2020.'),
                para('[2] C. D. 2021.', display='[2] C. D. 2021.'),
                para('[3] E. F. 2022.', display='[3] E. F. 2022.'),
                para('ordinary text block', display='ordinary text block'),
            ],
        }
        info = classify.locate_ref_region_paras([{'no': 0, 'width': 600, 'paras': []}, last])
        self.assertEqual(info['ref_pos'], (1, 0))
        # 双栏：参考文献标题在左栏，右栏块也属于文献区
        pages = [{
            'no': 0, 'width': 600,
            'paras': [
                para('References', bbox=(50, 100, 200, 120)),
                para('[1] Smith J. 2020.', bbox=(320, 130, 550, 150)),
            ],
        }]
        info2 = classify.locate_ref_region_paras(pages)
        self.assertTrue(classify.in_ref_para(pages[0], 1, pages[0]['paras'][1], info2))
        # bbox 缺失时退化为按索引判断
        missing = [{
            'no': 0, 'width': 600,
            'paras': [
                {'text': 'References', 'display': 'References'},
                {'text': '[1] X.', 'display': '[1] X.'},
            ],
        }]
        info3 = {'ref_pos': (0, 1), 'ref_bbox': None,
                 'bio_page': None, 'bio_bbox': None}
        self.assertFalse(classify.in_ref_para(missing[0], 0, missing[0]['paras'][0], info3))
        self.assertTrue(classify.in_ref_para(missing[0], 1, missing[0]['paras'][1], info3))


class TestRefRegionsBlocks(unittest.TestCase):
    def test_block_region_bio_and_title(self):
        head = {'bbox': (50, 100, 200, 120), 'text': 'References'}
        entry = {'bbox': (50, 130, 250, 150), 'text': '[1] Smith J. A study. 2020.'}
        bio = {'bbox': (50, 160, 250, 180),
               'text': 'She received the award for her research.'}
        region = classify.locate_ref_region_blocks(
            [[head, entry, bio]], [600])
        self.assertEqual(region['ref_page'], 0)
        self.assertEqual(region['ref_block_id'], id(head))
        self.assertEqual(region['bio_page'], 0)
        self.assertFalse(classify.in_ref_block(0, head, region, 600))
        self.assertTrue(classify.in_ref_block(0, entry, region, 600))
        self.assertFalse(classify.in_ref_block(0, bio, region, 600))
        # 无标题时，[n] 条目也被保护
        entry2 = {'bbox': (50, 100, 250, 120), 'text': '[2] Doe J. 2021.'}
        region2 = classify.locate_ref_region_blocks([[entry2]], [600])
        self.assertIsNone(region2['ref_page'])
        self.assertTrue(classify.in_ref_block(0, entry2, region2, 600))


if __name__ == '__main__':
    unittest.main()
