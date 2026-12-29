import argparse
import contextlib
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from paper_translate.cli import build_parser, main
from paper_translate import pipeline


class TestCliParser(unittest.TestCase):
    def test_defaults_and_flags(self):
        parser = build_parser()
        args = parser.parse_args(['paper.pdf'])
        self.assertEqual(args.pdf, 'paper.pdf')
        self.assertFalse(args.plain)
        self.assertFalse(args.docx)
        self.assertFalse(args.pdf_out)
        self.assertFalse(args.layout)
        self.assertFalse(args.no_cache)
        self.assertEqual(args.jobs, 4)
        self.assertEqual(args.provider, 'auto')
        self.assertIsNone(args.cache)
        self.assertIsNone(args.glossary)

        args2 = parser.parse_args([
            'p.pdf', '--plain', '--layout', '--pdf', '--docx', '--no-cache',
            '--jobs', '8', '--provider', 'deepl', '--cache', 'c.json',
            '--glossary', 'g.json',
        ])
        self.assertTrue(args2.plain)
        self.assertTrue(args2.layout)
        self.assertTrue(args2.pdf_out)
        self.assertTrue(args2.docx)
        self.assertTrue(args2.no_cache)
        self.assertEqual(args2.jobs, 8)
        self.assertEqual(args2.provider, 'deepl')
        self.assertEqual(args2.cache, 'c.json')
        self.assertEqual(args2.glossary, 'g.json')

    def test_version(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as cm:
                main(['--version'])
        self.assertEqual(cm.exception.code, 0)
        self.assertIn('paper-translate 0.1.0', out.getvalue())


class TestPipelineMissingFile(unittest.TestCase):
    def test_missing_pdf_returns_1(self):
        with tempfile.TemporaryDirectory() as td:
            missing = os.path.join(td, 'missing.pdf')
            args = argparse.Namespace(
                pdf=missing, plain=False, docx=False, pdf_out=False,
                layout=False, no_cache=False, jobs=4, provider='auto',
                cache=None, glossary=None,
            )
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = pipeline.run(args)
            self.assertEqual(rc, 1)
            self.assertIn('找不到文件', out.getvalue())
            self.assertIn(os.path.abspath(missing), out.getvalue())
            self.assertNotIn('Traceback', out.getvalue())


if __name__ == '__main__':
    unittest.main()
