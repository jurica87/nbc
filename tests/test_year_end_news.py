"""Acceptance of the supplied year-end results and the edited Joel photo."""
from pathlib import Path
import re
import unittest
from urllib.parse import parse_qs, urlsplit
import xml.etree.ElementTree as ET
from test_home_weekend_news import Tags, schema

ROOT = Path(__file__).resolve().parents[1]
SLUG = 'cymbal-39-punkte-jahresabschluss-vechta-2026.html'
URL = 'https://nbc-nordhorn.de/news/' + SLUG
SHARE_URL = URL + '?v=4von6-aktuell'
TITLE = 'Vier von sechs NBC-Teams gewinnen am Wochenende'


class YearEndReportTests(unittest.TestCase):
    def test_article_preserves_all_six_results_names_and_photo_credits(self):
        path = ROOT / 'news' / SLUG
        self.assertTrue(path.is_file(), 'Publish the requested year-end report')
        html = path.read_text()
        text = ' '.join(re.sub(r'<[^>]+>', ' ', html).split())
        for phrase in [TITLE, 'Jegor Cymbal', '39 Punkte', 'Joel Kerkyk', 'zehn',
                       'Coach Soumah', 'TV Meppen', '12:0',
                       'Aufstieg', 'Topspiele']:
            self.assertIn(phrase, text)
        self.assertRegex(text, r'(?i)erste[nr]? Saisonsieg')
        results = dict(re.findall(r'<li data-team="([^"]+)">(.*?)</li>', html, re.S))
        expected = {'herren-1': ('95:71', 'Vechta'), 'herren-2': ('74:44', 'Merzen'),
                    'u18': ('58:50', 'Rulle'), 'u16': ('77:55', 'OSC 2'),
                    'u12': ('72:63', 'Meppen'), 'damen': ('83:37', 'Hagen')}
        self.assertEqual(set(results), set(expected))
        for team, phrases in expected.items():
            for phrase in phrases:
                self.assertIn(phrase, results[team])
        self.assertIn('Foto: Philipp Heils', html)
        self.assertIn('philippheils.jpg', html)
        self.assertFalse('retusch' in html.lower(), 'Remove the public retouch note as requested')
        self.assertFalse('Original' in html, 'Do not mislabel the edited public photo as an untouched original')
        self.assertNotIn('102:38', html)
        self.assertNotIn('feed.xml', html)
        tags = Tags(html).tags
        self.assertEqual(sum(t == 'h1' for t, _ in tags), 1)
        heading = next(a for t, a in tags if t == 'h1')
        self.assertIn('break-words', heading.get('class', ''))
        photo = next(a for t, a in tags if t == 'img' and 'jahresabschluss-vechta-2026' in a.get('src', ''))
        self.assertEqual((photo['width'], photo['height']), ('1200', '900'))
        self.assertIn('800w', photo['srcset'])
        self.assertIn('../images/jahresabschluss-vechta-2026-full.jpg', html)
        for file in ['jahresabschluss-vechta-2026-full.jpg', 'jahresabschluss-vechta-2026-800.webp',
                     'jahresabschluss-vechta-2026-1200.webp']:
            self.assertTrue((ROOT / 'images' / file).is_file())
        data = next(x for x in schema(html)['@graph'] if x['@type'] == 'NewsArticle')
        self.assertEqual(data['headline'], TITLE)
        meta = {a.get('property', a.get('name')): a.get('content') for t, a in tags if t == 'meta'}
        for field in ['og:title', 'twitter:title']:
            self.assertEqual(meta[field], TITLE + ' | NBC Baskets News')
        self.assertIn('<title>' + TITLE + ' | NBC Baskets News</title>', html)
        whatsapp = next(a['href'] for t, a in tags if t == 'a' and 'nbc-share-whatsapp' in a.get('class', ''))
        self.assertEqual(parse_qs(urlsplit(whatsapp).query)['text'], [TITLE + '\n' + SHARE_URL])
        self.assertEqual(data['mainEntityOfPage']['@id'], URL)
        self.assertEqual(data['datePublished'][:10], '2026-12-06')
        for marker in ['nbc-share-whatsapp', 'nbc-share-facebook', 'Link kopieren', '../css/social-share.css?v=1']:
            self.assertIn(marker, html)

    def test_supplied_second_team_photo_matches_its_paragraph_and_team_pages(self):
        html = (ROOT / 'news' / SLUG).read_text()
        match = re.search(r'<figure id="herren2-merzen-photo"[^>]*>.*?</figure>', html, re.S)
        self.assertIsNotNone(match, 'Show the new 2. Herren photo beside its report section')
        assert match is not None
        figure = match.group()
        self.assertLess(html.index('<h2>2. Herren:'), match.start())
        self.assertLess(match.end(), html.index('<h2>U18:'))
        image = next(a for t, a in Tags(figure).tags if t == 'img')
        self.assertEqual(image['src'], '../images/herren2-merzen-2026-1200.webp')
        self.assertEqual((image['width'], image['height']), ('1200', '900'))
        self.assertEqual(image.get('loading'), 'lazy')
        self.assertIn('h-auto', image['class'])
        self.assertNotIn('Philipp Heils', figure, 'Unknown photographer must not inherit Joel photo credit')
        homepage = (ROOT / 'index.html').read_text()
        panel = re.search(r'<div id="herren2".*?(?=<div class="md:col-span-2)', homepage, re.S)
        assert panel is not None
        self.assertIn('./images/herren2-merzen-2026-800.webp', panel.group())
        self.assertNotIn('placehold.co', panel.group())
        team = (ROOT / 'Herren2.html').read_text()
        self.assertIn('./images/herren2-merzen-2026-1600.webp', team)
        self.assertNotIn('placehold.co', team)
        for name in ['index.html', 'news.html']:
            self.assertFalse('retusch' in (ROOT / name).read_text().lower())

    def test_u18_and_u12_photos_follow_their_matching_team_paragraphs(self):
        html = (ROOT / 'news' / SLUG).read_text()
        for team, next_team, width, height in [('u18', 'U12:', '1200', '900'), ('u12', 'Damen:', '900', '1200')]:
            with self.subTest(team=team):
                match = re.search(r'<figure id="' + team + r'-year-end-photo"[^>]*>.*?</figure>', html, re.S)
                self.assertIsNotNone(match, 'Show the supplied ' + team + ' photo at its own paragraph')
                assert match is not None
                self.assertLess(html.index('<h2>' + team.upper() + ':'), match.start())
                self.assertLess(match.end(), html.index('<h2>' + next_team))
                figure = match.group()
                image = next(a for t, a in Tags(figure).tags if t == 'img')
                self.assertEqual(image['src'], '../images/jahresabschluss-' + team + '-2026-' + width + '.webp')
                self.assertEqual((image['width'], image['height']), (width, height))
                self.assertEqual(image.get('loading'), 'lazy')
                self.assertIn('h-auto', image['class'])
                self.assertNotIn('Philipp Heils', figure, 'Do not invent a photographer for supplied team photos')
                original = 'jahresabschluss-' + team + '-2026-original.jpg'
                self.assertIn('../images/' + original, figure)
                self.assertTrue((ROOT / 'images' / original).is_file())
                self.assertEqual(html.count('id="' + team + '-year-end-photo"'), 1)
                if team == 'u12':
                    self.assertIn('Kreis', image['alt'])

    def test_first_team_circle_photo_replaces_duplicate_subheading_not_lead_photo(self):
        html = (ROOT / 'news' / SLUG).read_text()
        self.assertNotIn('<h2>1. Herren: Cymbals 39 Punkte sichern den Arbeitssieg</h2>', html)
        match = re.search(r'<figure id="herren1-year-end-photo"[^>]*>.*?</figure>', html, re.S)
        self.assertIsNotNone(match, 'Add the new 1. Herren circle photo below its paragraphs')
        assert match is not None
        self.assertLess(html.index('<p>Die <strong>1. Herren</strong>'), match.start())
        self.assertLess(match.end(), html.index('<h2>2. Herren:'))
        figure = match.group()
        image = next(a for t, a in Tags(figure).tags if t == 'img')
        self.assertEqual(image['src'], '../images/jahresabschluss-herren1-kreis-2026-900.webp')
        self.assertEqual((image['width'], image['height']), ('900', '1600'))
        self.assertEqual(image.get('loading'), 'lazy')
        self.assertIn('h-auto', image['class'])
        self.assertIn('Mannschaftskreis', image['alt'])
        self.assertNotIn('Philipp Heils', figure, 'Unknown photographer must not inherit the lead photo credit')
        self.assertIn('../images/jahresabschluss-herren1-kreis-2026-original.jpg', figure)
        self.assertTrue((ROOT / 'images/jahresabschluss-herren1-kreis-2026-original.jpg').is_file())
        first_photo = next(a for t, a in Tags(html).tags if t == 'img' and 'jahresabschluss-' in a.get('src', ''))
        self.assertEqual(first_photo['src'], '../images/jahresabschluss-vechta-2026-1200.webp')
        self.assertEqual(html.count('id="herren1-year-end-photo"'), 1)

    def test_u16_photo_follows_both_u16_paragraphs_before_u12(self):
        html = (ROOT / 'news' / SLUG).read_text()
        match = re.search(r'<figure id="u16-year-end-photo"[^>]*>.*?</figure>', html, re.S)
        self.assertIsNotNone(match, 'Show the supplied U16 group photo below its two paragraphs')
        assert match is not None
        self.assertLess(html.index('So kann es weitergehen.</p>'), match.start())
        self.assertLess(match.end(), html.index('<h2>U12:'))
        self.assertEqual(html.count('id="u16-year-end-photo"'), 1)
        image = next(a for t, a in Tags(match.group()).tags if t == 'img')
        self.assertEqual(image['src'], '../images/jahresabschluss-u16-2026-1200.webp')
        self.assertEqual(image['srcset'], '../images/jahresabschluss-u16-2026-800.webp 800w, ../images/jahresabschluss-u16-2026-1200.webp 1200w')
        self.assertEqual((image['width'], image['height']), ('1200', '900'))
        self.assertEqual(image.get('loading'), 'lazy')
        self.assertIn('h-auto', image['class'])
        self.assertNotIn('object-cover', image['class'])
        self.assertEqual(image['alt'], 'Mannschaftsfoto der U16 der NBC Baskets.')
        self.assertIn('../images/jahresabschluss-u16-2026-original.jpg', match.group())
        self.assertNotIn('Philipp Heils', match.group(), 'No invented photographer credit')
        for name in ['original.jpg', '800.webp', '1200.webp']:
            self.assertTrue((ROOT / 'images' / ('jahresabschluss-u16-2026-' + name)).is_file())

    def test_u16_update_includes_opening_paragraph_and_confirmed_match_facts(self):
        html = (ROOT / 'news' / SLUG).read_text()
        intro = re.search(r'<h1\b.*?</h1>\s*<p\b[^>]*>(.*?)</p>', html, re.S)
        assert intro is not None
        self.assertIn('Auch die 2. Herren, die U18 und die U16 feiern Siege.', intro.group(1))
        section = re.search(r'<h2 id="u16-report">(.*?)</h2>(.*?)(?=<h2>U12:)', html, re.S)
        self.assertIsNotNone(section, 'Add U16 as its own section after U18 and before U12')
        assert section is not None
        text = ' '.join(re.sub(r'<[^>]+>', ' ', section.group()).split())
        for fact in ['Zweiter Sieg in Folge', '77:55', 'OSC 2', 'U14', 'ungefährdet', 'Phil Hüseman', 'Jonathan Stefan', '23 Punkten']:
            self.assertIn(fact, text)
        for unconfirmed in ['Hüsemann', 'Osnabrück', 'Heimsieg', 'Auswärtssieg', 'Verletzung']:
            self.assertNotIn(unconfirmed, text)
        self.assertEqual(html.count('id="u16-report"'), 1)
        self.assertLess(html.index('</figure>', html.index('id="u18-year-end-photo"')), section.start())
        results = re.findall(r'<li data-team="([^"]+)">(.*?)</li>', html, re.S)
        self.assertEqual(len(results), 6)
        self.assertEqual(len({team for team, _ in results}), 6)
        self.assertEqual(sum('-Sieg' in value for _, value in results), 4)
        self.assertEqual(sum('Niederlage' in value for _, value in results), 2)
        self.assertIn('aria-label="Alle sechs Teamergebnisse im Überblick"', html)
        self.assertNotIn('Alle fünf Teamergebnisse', html)
        for name in ['index.html', 'news.html']:
            page = (ROOT / name).read_text()
            self.assertIn('Dazu Siege der 2. Herren, U18 und U16', page)
        data = next(x for x in schema(html)['@graph'] if x['@type'] == 'NewsArticle')
        self.assertIn('U18 und U16', data['description'])

    def test_damen_report_describes_conditions_without_highlighting_absence(self):
        html = (ROOT / 'news' / SLUG).read_text()
        section = html.split('<h2>Damen:', 1)[1].split('<ul ', 1)[0]
        text = ' '.join(re.sub(r'<[^>]+>', ' ', section).split())
        self.assertIn('die Bedingungen über das gesamte Spiel hinweg nicht', text)
        self.assertIn('83:37-Niederlage in Hagen', text)
        self.assertIn('gute Ansätze', text)
        self.assertNotIn('Weronika', html)
        self.assertNotIn('Topscorerin', section)
        result = re.search(r'<li data-team="damen">(.*?)</li>', html, re.S)
        assert result is not None
        self.assertEqual(result.group(1), '<strong>Damen:</strong> 83:37-Niederlage in Hagen.')

    def test_share_controls_use_fixed_public_preview_revision_without_changing_canonical(self):
        html = (ROOT / 'news' / SLUG).read_text()
        tags = Tags(html).tags
        canonical = next(a['href'] for t, a in tags if t == 'link' and a.get('rel') == 'canonical')
        self.assertEqual(canonical, URL)
        facebook = next(a['href'] for t, a in tags if t == 'a' and 'nbc-share-facebook' in a.get('class', ''))
        self.assertEqual(parse_qs(urlsplit(facebook).query)['u'], [SHARE_URL])
        field = next(a for t, a in tags if t == 'input' and a.get('id') == 'article-share-url')
        self.assertEqual(field['value'], SHARE_URL)
        self.assertIn('const url = "' + SHARE_URL + '";', html)
        self.assertEqual(parse_qs(urlsplit(SHARE_URL).query), {'v': ['4von6-aktuell']})

    def test_newest_report_is_featured_without_losing_old_archive_entries(self):
        for name in ['index.html', 'news.html']:
            html = (ROOT / name).read_text()
            first = re.search(r'<article\b.*?</article>', html, re.S)
            self.assertIsNotNone(first)
            assert first is not None
            self.assertTrue('./news/' + SLUG in first.group(), 'Feature the new year-end report first')
            self.assertTrue('./images/jahresabschluss-vechta-2026-800.webp' in first.group())
            self.assertIn(TITLE, first.group())
            heading = next(a for t, a in Tags(first.group()).tags if t in ['h2', 'h3'])
            self.assertIn('break-words', heading.get('class', ''))
        overview = (ROOT / 'news.html').read_text()
        items = next(x for x in schema(overview)['@graph'] if x['@type'] == 'ItemList')['itemListElement']
        self.assertIn(URL, [item['url'] for item in items])
        self.assertEqual([x['position'] for x in items], list(range(1, len(items)+1)))
        self.assertEqual(len({x['url'] for x in items}), len(items))
        self.assertIn(str(len(items)) + ' Artikel', overview)
        self.assertIn('https://nbc-nordhorn.de/news/cymbal-33-punkte-14-minuten-rulle-2026.html', [x['url'] for x in items])
        locs = [x.text for x in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(locs.count(URL), 1)


if __name__ == '__main__':
    unittest.main()
