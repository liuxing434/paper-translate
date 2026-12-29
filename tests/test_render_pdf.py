import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate import render_pdf


class TestMdToHtml(unittest.TestCase):
    def test_markdown_conversion_and_escape(self):
        lines = [
            '# T<&>',
            '> q<&>',
            '---',
            '## H',
            '**粗体** <tag>',
            'line1',
            'line2',
        ]
        html = render_pdf.md_to_html(lines, 'A<&>')
        self.assertIn('<!doctype html>', html)
        self.assertIn('<title>A&lt;&amp;&gt;</title>', html)
        self.assertIn('<h1>T&lt;&amp;&gt;</h1>', html)
        self.assertIn('<blockquote>q&lt;&amp;&gt;</blockquote>', html)
        self.assertIn('<hr>', html)
        self.assertIn('<h2>H</h2>', html)
        self.assertIn('<strong>粗体</strong> &lt;tag&gt;', html)
        self.assertIn('line1<br>line2', html)
        self.assertIn('html lang="zh-CN"', html)


class TestMissingExternalTools(unittest.TestCase):
    def test_markdown_to_docx_without_pandoc(self):
        with tempfile.TemporaryDirectory() as td:
            md = os.path.join(td, 'a.md')
            docx = os.path.join(td, 'a.docx')
            with patch('paper_translate.render_pdf.shutil.which', return_value=None), \
                    patch.dict(os.environ, {'LOCALAPPDATA': td}):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    ok = render_pdf.markdown_to_docx(md, docx)
            self.assertFalse(ok)
            self.assertIn('未找到 pandoc', out.getvalue())

    def test_html_to_pdf_without_edge(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'a.pdf')
            with patch('paper_translate.render_pdf._find_edge', return_value=None):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    ok = render_pdf.html_to_pdf('<html></html>', pdf)
            self.assertFalse(ok)
            self.assertIn('未找到 Microsoft Edge', out.getvalue())

    def test_markdown_to_docx_timeout(self):
        with patch('paper_translate.render_pdf.shutil.which',
                   return_value='pandoc'), \
                patch('paper_translate.render_pdf.subprocess.run',
                      side_effect=subprocess.TimeoutExpired(
                          cmd='pandoc', timeout=120)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                ok = render_pdf.markdown_to_docx('a.md', 'a.docx')
        self.assertFalse(ok)
        self.assertIn('超时', out.getvalue())

    def test_html_to_pdf_timeout(self):
        with patch('paper_translate.render_pdf._find_edge',
                   return_value='edge'), \
                patch('paper_translate.render_pdf.subprocess.run',
                      side_effect=subprocess.TimeoutExpired(
                          cmd='edge', timeout=120)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                ok = render_pdf.html_to_pdf('<html></html>', 'a.pdf')
        self.assertFalse(ok)
        self.assertIn('超时', out.getvalue())


if __name__ == '__main__':
    unittest.main()
