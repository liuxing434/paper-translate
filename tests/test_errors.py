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

from paper_translate import pipeline
from paper_translate.cli import build_parser


def make_pdf(path, encryption=None):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), 'A synthetic English document for testing.')
    save_args = {}
    if encryption is not None:
        save_args.update(
            encryption=encryption, user_pw='user', owner_pw='owner')
    doc.save(path, **save_args)
    doc.close()


def make_empty_pdf(path):
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [] /Count 0 >>',
    ]
    pdf = bytearray(b'%PDF-1.4\n')
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f'{number} 0 obj\n'.encode('ascii'))
        pdf.extend(obj + b'\nendobj\n')
    xref_offset = len(pdf)
    pdf.extend(f'xref\n0 {len(objects) + 1}\n'.encode('ascii'))
    pdf.extend(b'0000000000 65535 f \n')
    for offset in offsets:
        pdf.extend(f'{offset:010d} 00000 n \n'.encode('ascii'))
    pdf.extend(
        f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n'
        f'startxref\n{xref_offset}\n%%EOF\n'.encode('ascii'))
    with open(path, 'wb') as f:
        f.write(pdf)


def make_args(pdf, cache, *options):
    return build_parser().parse_args([
        pdf, '--no-cache', '--cache', cache, *options,
    ])


class TestPipelineErrors(unittest.TestCase):
    def assert_no_markdown_output(self, pdf):
        self.assertFalse(os.path.exists(
            os.path.splitext(pdf)[0] + '-对照.md'))

    def test_corrupt_pdf_fails_before_translation(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'bad.pdf')
            cache = os.path.join(td, 'cache.json')
            with open(pdf, 'wb') as f:
                f.write(b'not a pdf')
            out = io.StringIO()
            with patch('paper_translate.translate.build_translator',
                       side_effect=AssertionError('translator was initialized')), \
                    contextlib.redirect_stdout(out):
                rc = pipeline.run(make_args(pdf, cache))
            self.assertEqual(rc, 1)
            self.assertIn('无法打开 PDF', out.getvalue())
            self.assertNotIn('Traceback', out.getvalue())
            self.assert_no_markdown_output(pdf)

    def test_empty_pdf_fails_before_translation(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'empty.pdf')
            cache = os.path.join(td, 'cache.json')
            make_empty_pdf(pdf)
            out = io.StringIO()
            with patch('paper_translate.translate.build_translator',
                       side_effect=AssertionError('translator was initialized')), \
                    contextlib.redirect_stdout(out):
                rc = pipeline.run(make_args(pdf, cache))
            self.assertEqual(rc, 1)
            self.assertIn('文档没有任何页面', out.getvalue())
            self.assert_no_markdown_output(pdf)

    def test_encrypted_pdf_fails_with_friendly_message(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'encrypted.pdf')
            cache = os.path.join(td, 'cache.json')
            make_pdf(pdf, encryption=pymupdf.PDF_ENCRYPT_AES_256)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = pipeline.run(make_args(pdf, cache))
            self.assertEqual(rc, 1)
            self.assertTrue(
                '已加密' in out.getvalue() or '无法打开 PDF' in out.getvalue())
            self.assert_no_markdown_output(pdf)

    def test_missing_glossary_fails_before_extraction_or_translation(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'paper.pdf')
            cache = os.path.join(td, 'cache.json')
            glossary = os.path.join(td, 'missing.json')
            make_pdf(pdf)
            out = io.StringIO()
            with patch('paper_translate.pipeline.extract.extract') as extract, \
                    patch('paper_translate.translate.build_translator',
                          side_effect=AssertionError('translator was initialized')), \
                    contextlib.redirect_stdout(out):
                rc = pipeline.run(make_args(pdf, cache, '--glossary', glossary))
            self.assertEqual(rc, 1)
            self.assertIn('术语表错误', out.getvalue())
            extract.assert_not_called()
            self.assert_no_markdown_output(pdf)

    def test_invalid_glossary_json_fails_before_extraction_or_translation(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'paper.pdf')
            cache = os.path.join(td, 'cache.json')
            glossary = os.path.join(td, 'invalid.json')
            make_pdf(pdf)
            with open(glossary, 'w', encoding='utf-8') as f:
                f.write('{invalid json')
            out = io.StringIO()
            with patch('paper_translate.pipeline.extract.extract') as extract, \
                    patch('paper_translate.translate.build_translator',
                          side_effect=AssertionError('translator was initialized')), \
                    contextlib.redirect_stdout(out):
                rc = pipeline.run(make_args(pdf, cache, '--glossary', glossary))
            self.assertEqual(rc, 1)
            self.assertIn('术语表错误', out.getvalue())
            extract.assert_not_called()
            self.assert_no_markdown_output(pdf)

    def test_missing_openai_key_fails_before_extraction(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'paper.pdf')
            cache = os.path.join(td, 'cache.json')
            make_pdf(pdf)
            out = io.StringIO()
            with patch.dict(os.environ, {}, clear=False):
                for key in ('OPENAI_API_KEY', 'openai_api_key',
                            'OPENAI_BASE_URL', 'openai_base_url',
                            'OPENAI_MODEL', 'openai_model'):
                    os.environ.pop(key, None)
                with patch('paper_translate.pipeline.extract.extract') as extract, \
                        contextlib.redirect_stdout(out):
                    rc = pipeline.run(
                        make_args(pdf, cache, '--provider', 'openai'))
            self.assertEqual(rc, 1)
            self.assertIn('翻译服务配置错误', out.getvalue())
            self.assertIn('OPENAI_API_KEY', out.getvalue())
            extract.assert_not_called()
            self.assert_no_markdown_output(pdf)

    def test_missing_deepl_key_fails_before_extraction(self):
        with tempfile.TemporaryDirectory() as td:
            pdf = os.path.join(td, 'paper.pdf')
            cache = os.path.join(td, 'cache.json')
            make_pdf(pdf)
            out = io.StringIO()
            with patch.dict(os.environ, {}, clear=False):
                for key in ('DEEPL_API_KEY', 'deepl_api_key'):
                    os.environ.pop(key, None)
                with patch('paper_translate.pipeline.extract.extract') as extract, \
                        contextlib.redirect_stdout(out):
                    rc = pipeline.run(
                        make_args(pdf, cache, '--provider', 'deepl'))
            self.assertEqual(rc, 1)
            self.assertIn('翻译服务配置错误', out.getvalue())
            self.assertIn('DEEPL_API_KEY', out.getvalue())
            extract.assert_not_called()
            self.assert_no_markdown_output(pdf)


if __name__ == '__main__':
    unittest.main()
