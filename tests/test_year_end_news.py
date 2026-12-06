"""Acceptance of the supplied year-end results and the edited Joel photo."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET
from test_home_weekend_news import Tags, schema

ROOT = Path(__file__).resolve().parents[1]
SLUG = 'cymbal-39-punkte-jahresabschluss-vechta-2026.html'
URL = 'https://nbc-nordhorn.de/news/' + SLUG
TITLE = 'Cymbal mit 39 Punkten: Arbeitssieg zum Jahresabschluss'


class YearEndReportTests(unittest.TestCase):
    def test_article_preserves_all_five_results_names_and_photo_edit_disclosure(self):
        path = ROOT / 'news' / SLUG
        self.assertTrue(path.is_file(), 'Publish the requested year-end report')
        html = path.read_text()
        text = ' '.join(re.sub(r'<[^>]+>', ' ', html).split())
        for phrase in [TITLE, 'Jegor Cymbal', '39 Punkte', 'Joel Kerkyk', 'zehn',
                       'Weronika Dygul', 'Coach Soumah', 'TV Meppen', '12:0',
                       'Aufstieg', 'Topspiele']:
            self.assertIn(phrase, text)
        self.assertRegex(text, r'(?i)erste[nr]? Saisonsieg')
        results = dict(re.findall(r'<li data-team="([^"]+)">(.*?)</li>', html, re.S))
        expected = {'herren-1': ('95:71', 'Vechta'), 'herren-2': ('74:44', 'Merzen'),
                    'u18': ('58:50', 'Rulle'), 'u12': ('72:63', 'Meppen'), 'damen': ('83:37', 'Hagen')}
        self.assertEqual(set(results), set(expected))
        for team, phrases in expected.items():
            for phrase in phrases:
                self.assertIn(phrase, results[team])
        self.assertIn('Foto: Philipp Heils', html)
        self.assertIn('philippheils.jpg', html)
        self.assertIn('Hosennummer retuschiert', html)
        self.assertFalse('Original' in html, 'Do not mislabel the edited public photo as an untouched original')
        self.assertNotIn('102:38', html)
        self.assertNotIn('feed.xml', html)
        tags = Tags(html).tags
        self.assertEqual(sum(t == 'h1' for t, _ in tags), 1)
        photo = next(a for t, a in tags if t == 'img' and 'jahresabschluss-vechta-2026' in a.get('src', ''))
        self.assertEqual((photo['width'], photo['height']), ('1200', '900'))
        self.assertIn('800w', photo['srcset'])
        self.assertIn('../images/jahresabschluss-vechta-2026-full.jpg', html)
        for file in ['jahresabschluss-vechta-2026-full.jpg', 'jahresabschluss-vechta-2026-800.webp',
                     'jahresabschluss-vechta-2026-1200.webp']:
            self.assertTrue((ROOT / 'images' / file).is_file())
        data = next(x for x in schema(html)['@graph'] if x['@type'] == 'NewsArticle')
        self.assertEqual(data['headline'], TITLE)
        self.assertEqual(data['mainEntityOfPage']['@id'], URL)
        self.assertEqual(data['datePublished'][:10], '2026-12-06')
        for marker in ['nbc-share-whatsapp', 'nbc-share-facebook', 'Link kopieren', '../css/social-share.css?v=1']:
            self.assertIn(marker, html)

    def test_newest_report_is_featured_without_losing_old_archive_entries(self):
        for name in ['index.html', 'news.html']:
            html = (ROOT / name).read_text()
            first = re.search(r'<article\b.*?</article>', html, re.S)
            self.assertIsNotNone(first)
            assert first is not None
            self.assertTrue('./news/' + SLUG in first.group(), 'Feature the new year-end report first')
            self.assertTrue('./images/jahresabschluss-vechta-2026-800.webp' in first.group())
        overview = (ROOT / 'news.html').read_text()
        items = next(x for x in schema(overview)['@graph'] if x['@type'] == 'ItemList')['itemListElement']
        self.assertEqual(items[0]['url'], URL)
        self.assertEqual([x['position'] for x in items], list(range(1, len(items)+1)))
        self.assertEqual(len({x['url'] for x in items}), len(items))
        self.assertIn(str(len(items)) + ' Artikel', overview)
        self.assertIn('https://nbc-nordhorn.de/news/cymbal-33-punkte-14-minuten-rulle-2026.html', [x['url'] for x in items])
        locs = [x.text for x in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(locs.count(URL), 1)


if __name__ == '__main__':
    unittest.main()
