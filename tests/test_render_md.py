import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate.render_md import render_markdown


def make_pages():
    return [{
        'no': 0,
        'items': [
            ('raw', '中文原段落保留。'),
            ('en', {'key': 'k1', 'src': 'Hello world.', 'display': 'Hello world.',
                    'rich': False}),
            ('en', {'key': 'k2', 'src': 'Value XFORMULA1X here.',
                    'display': 'Value (公式 1) here.', 'rich': True}),
            ('en', {'key': 'k3', 'src': 'Bad XFORMULA1X.',
                    'display': 'Bad (公式 1).', 'rich': True}),
            ('en', {'key': 'kfail', 'src': 'Failed english text.',
                    'display': 'Failed english text.', 'rich': False}),
        ],
    }]


class TestRenderMarkdown(unittest.TestCase):
    def test_dual_and_plain_output(self):
        pages = make_pages()
        cache = {
            'k1': '你好世界。',
            'k2': '值 XFORMULA1X 这里。',
            'k3': '坏 XFORMULA2X。',
        }
        dual, plain = render_markdown(
            pages, cache,
            source_name='paper.pdf',
            page_count=3,
            ref_info={'ref_pos': None},
            apply_terms=lambda s: s.replace('这里', '此处'),
        )
        self.assertTrue(dual.startswith('# paper\n'))
        self.assertIn('> 源文件：`paper.pdf` ｜ 共 3 页 ｜ 生成 ', dual)
        self.assertIn('> 中文段落原样保留；英文段落翻成中文；参考文献整块保留原文。', dual)
        self.assertIn('## 第 1 页', dual)
        self.assertIn('## 第 1 页', plain)
        self.assertIn('中文原段落保留。', dual)
        self.assertIn('中文原段落保留。', plain)

        self.assertIn('**原文**　Hello world.', dual)
        self.assertIn('**译文**　你好世界。', dual)
        self.assertIn('你好世界。', plain)

        self.assertIn('**原文**　Value (公式 1) here.', dual)
        self.assertIn('**译文**　值 (公式 1) 此处。', dual)
        self.assertIn('值 (公式 1) 此处。', plain)

        # 占位符校验失败与未命中缓存都回退英文 display
        self.assertIn('**译文**　Bad (公式 1).', dual)
        self.assertIn('Bad (公式 1).', plain)
        self.assertIn('**译文**　Failed english text.', dual)
        self.assertIn('Failed english text.', plain)
        self.assertNotIn('**原文**', plain)

    def test_reference_note_with_and_without_bio(self):
        pages = make_pages()
        dual_bio, plain_bio = render_markdown(
            pages, {},
            source_name='paper.pdf', page_count=1,
            ref_info={'ref_pos': (1, 2), 'bio_page': 1},
            apply_terms=lambda s: s,
        )
        self.assertIn('第 2 页起为参考文献区，文献条目保留原文；'
                      '其后的作者简介已恢复翻译。', dual_bio)
        self.assertIn('第 2 页起为参考文献区，文献条目保留原文；'
                      '其后的作者简介已恢复翻译。', plain_bio)
        dual, plain = render_markdown(
            pages, {},
            source_name='paper.pdf', page_count=1,
            ref_info={'ref_pos': (0, 0)},
            apply_terms=lambda s: s,
        )
        self.assertIn('第 1 页起为参考文献区，整块保留原文，未做翻译。', dual)
        self.assertIn('第 1 页起为参考文献区，整块保留原文，未做翻译。', plain)


if __name__ == '__main__':
    unittest.main()
