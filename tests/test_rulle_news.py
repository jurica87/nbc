"""Regression checks for the supplied Rulle report and additional team results."""
from pathlib import Path
import re
import unittest
from test_home_weekend_news import Tags, schema

ROOT = Path(__file__).resolve().parents[1]
SLUG = 'cymbal-33-punkte-14-minuten-rulle-2026.html'
URL = 'https://nbc-nordhorn.de/news/' + SLUG
TITLE = 'Cymbal mit 33 Punkten in 14 Minuten'


class RulleReportTests(unittest.TestCase):
    def test_homepage_news_archive_and_sitemap_publish_the_new_article_first(self):
        import xml.etree.ElementTree as ET
        homepage = (ROOT / 'index.html').read_text()
        overview = (ROOT / 'news.html').read_text()
        for html in [homepage, overview]:
            first = re.search(r'<article\b.*?</article>', html, re.S)
            self.assertIsNotNone(first)
            assert first is not None
            self.assertIn('./news/' + SLUG, first.group())
            self.assertIn('./images/cymbal-rulle-2026-800.webp', first.group())
            self.assertIn('Archivfoto', first.group())
            self.assertNotIn('102:38', first.group())
        items = next(x for x in schema(overview)['@graph'] if x['@type'] == 'ItemList')['itemListElement']
        self.assertEqual(items[0]['url'], URL)
        self.assertEqual([x['position'] for x in items], list(range(1, len(items) + 1)))
        self.assertEqual(len({x['url'] for x in items}), len(items))
        self.assertIn(str(len(items)) + ' Artikel', overview)
        locs = [x.text for x in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(locs.count(URL), 1)

    def test_article_reports_confirmed_facts_and_labels_the_supplied_archive_photo(self):
        path = ROOT / 'news' / SLUG
        self.assertTrue(path.is_file(), 'Publish the requested normal news article')
        html = path.read_text()
        text = re.sub(r'<[^>]+>', ' ', html)
        text = ' '.join(text.split())
        for phrase in [TITLE, 'TuS Eintracht Rulle', '31:9', '33 Punkte', '14 Minuten',
                       'sieben', 'drei Dunkings', 'William Tuso Mafi', '20 Punkten',
                       'Noah Soumah', '16 Zählern', '15 Dreipunktewürfe', 'unter 50 Prozent']:
            self.assertIn(phrase, text)
        results = dict(re.findall(r'<li data-team="([^"]+)">(.*?)</li>', html, re.S))
        expected = {'damen': ['56:53', 'Osnabrück', 'Niederlage'],
                    'u14': ['88:48', 'Vechta', 'Niederlage'],
                    'u16': ['78:56', 'Vechta', 'erster Sieg'],
                    'u12': ['72:44', 'Lohne', 'ungeschlagen']}
        self.assertEqual(set(results), set(expected))
        for team, phrases in expected.items():
            for phrase in phrases:
                self.assertIn(phrase, results[team])
        for absent in ['102:38', '38:102', 'Holger Wilkens', 'Grafschafter Nachrichten', 'feed.xml']:
            self.assertNotIn(absent, html)
        self.assertIn('Archivfoto', html)
        self.assertIn('OSC Damme', html)
        self.assertIn('Foto: Philipp Heils · © philippheils.jpg', html)
        self.assertIn('../images/cymbal-rulle-2026-original.jpg', html)
        tags = Tags(html).tags
        photo = next(a for t, a in tags if t == 'img' and 'cymbal-rulle-2026' in a.get('src', ''))
        self.assertEqual((photo['width'], photo['height']), ('1200', '900'))
        self.assertIn('800w', photo['srcset'])
        self.assertEqual(photo.get('fetchpriority'), 'high')
        for file in ['cymbal-rulle-2026-original.jpg', 'cymbal-rulle-2026-800.webp', 'cymbal-rulle-2026-1200.webp']:
            self.assertTrue((ROOT / 'images' / file).is_file())
        article = next(x for x in schema(html)['@graph'] if x['@type'] == 'NewsArticle')
        self.assertEqual(article['headline'], TITLE)
        self.assertEqual(article['mainEntityOfPage']['@id'], URL)
        self.assertEqual(article['datePublished'][:10], '2026-12-02')
        self.assertIn('../css/social-share.css?v=1', html)
        self.assertIn('nbc-share-whatsapp', html)
        self.assertIn('nbc-share-facebook', html)
        self.assertIn('Link kopieren', html)


if __name__ == '__main__':
    unittest.main()
