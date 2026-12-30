#!/usr/bin/env python3
"""Offline tests for the engine choices of docextract.py: no OCR, no network, made-up files.

Run from the repository root (bloodparse is replaced by a stand-in, so it need not be installed):
    uv run --with pymupdf --with pymupdf4llm python -m unittest docextract/tests/test_docextract.py
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pymupdf

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'docextract.py'
spec = importlib.util.spec_from_file_location('docextract', SCRIPT)
dx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dx)

LINE = 'The quick brown fox jumps over the lazy dog near the quiet river bank.'


def piece(text, x, y, width, height=20):
    return {'text': text, 'x': x, 'y': y, 'width': width, 'height': height}


class VisionLayout(unittest.TestCase):
    def test_a_value_stays_on_the_line_of_its_label(self):
        items = [piece('Tax code', 50, 100, 90), piece('Name', 50, 60, 60),
                 piece('01234', 300, 103, 80), piece('EXAMPLE', 300, 58, 100)]
        self.assertEqual(dx.layout_lines(items, 1000), 'Name   EXAMPLE\nTax code   01234')

    def test_two_columns_of_prose_are_read_one_after_the_other(self):
        items = [piece('A heading over both of the columns', 100, 10, 800)]
        for n in range(10):
            items.append(piece(f'left column running text line {n}', 50, 60 + 30 * n, 400))
            items.append(piece(f'right column running text line {n}', 550, 60 + 30 * n, 400))
        lines = dx.layout_lines(items, 1000).split('\n')
        self.assertEqual(lines[0], 'A heading over both of the columns')
        self.assertEqual([l.split()[0] for l in lines[1:]], ['left'] * 10 + ['right'] * 10)

    def test_a_form_with_long_values_is_still_read_across(self):
        items = []
        for n in range(12):
            items.append(piece(f'Label {n}', 50, 60 + 30 * n, 120))
            items.append(piece(f'a rather long value for the label number {n}', 450, 60 + 30 * n, 500))
        self.assertIn('Label 3   a rather long value for the label number 3',
                      dx.layout_lines(items, 1000))


class Checks(unittest.TestCase):
    def test_coverage_ignores_markup(self):
        self.assertEqual(dx.coverage('<td>R&amp;D</td> | **Nu**ova \\| x', 'R&D Nuova x'), 1)
        self.assertAlmostEqual(dx.coverage('one two', 'one two three four'), .5)

    def test_invisible_text_counts_unless_it_lies_under_a_scan(self):
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((50, 100), LINE)
        self.assertEqual(dx.hidden_chars(page), 0)
        page.insert_text((50, 200), 'TOTAL 999 USD', render_mode=3)
        self.assertGreater(dx.hidden_chars(page), 8)
        page.insert_image(page.rect, pixmap=pymupdf.Pixmap(pymupdf.csGRAY, (0, 0, 20, 20)))
        self.assertEqual(dx.hidden_chars(page), 0)


class Routing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pdf = str(Path(tmp.name) / 'a.pdf')
        doc = pymupdf.open()
        for n in range(3):
            page = doc.new_page()
            for k in range(5):
                page.insert_text((50, 100 + 20 * k), f'Page {n} line {k}. {LINE}')
        doc.save(self.pdf)
        self.good = [' '.join(f'Page {n} line {k}. {LINE}' for k in range(5)) for n in range(3)]

    def read(self, outputs, **options):
        calls = []

        def fake(path, *opts):
            calls.append(opts)
            return outputs.pop(0)

        with mock.patch.object(dx, 'find_bloodparse', return_value='bloodparse'), \
                mock.patch.object(dx, 'run_bloodparse', side_effect=fake), \
                mock.patch.object(dx, 'warn'):
            pages, _ = dx.extract_pdf(self.pdf, **options)
        return [p['engine'] for p in pages], pages, calls

    def test_good_pages_stay_with_bloodparse(self):
        engines, pages, _ = self.read([dx.BLOODPARSE_PAGE_BREAK.join(self.good)])
        self.assertEqual(engines, ['bloodparse'] * 3)
        self.assertIn('Page 2 line 4', pages[2]['text'])

    def test_a_page_that_lost_words_goes_to_the_classic_engine(self):
        self.good[1] = 'Page 1 line 0.'
        engines, pages, _ = self.read([dx.BLOODPARSE_PAGE_BREAK.join(self.good)])
        self.assertEqual(engines, ['bloodparse', 'pymupdf4llm', 'bloodparse'])
        self.assertIn('Page 1 line 4', pages[1]['text'])

    def test_a_failure_leaves_every_page_to_the_classic_engine(self):
        self.assertEqual(self.read([None])[0], ['pymupdf4llm'] * 3)

    def test_an_unexpected_number_of_pages_is_read_page_by_page(self):
        joined = dx.BLOODPARSE_PAGE_BREAK.join(self.good + ['extra'])
        engines, _, calls = self.read([joined] + self.good)
        self.assertEqual(engines, ['bloodparse'] * 3)
        self.assertEqual(len(calls), 4)

    def test_classic_does_not_touch_bloodparse(self):
        engines, _, calls = self.read([], engine='classic')
        self.assertEqual((engines, calls), (['pymupdf4llm'] * 3, []))


if __name__ == '__main__':
    unittest.main()
