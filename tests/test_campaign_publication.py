from html.parser import HTMLParser
from pathlib import Path
import json
import re
import unittest
import xml.etree.ElementTree as ET

from tests.test_campaign_draft import PARAGRAPHS, TITLE

ROOT = Path(__file__).resolve().parents[1]
SLUG = 'news/vrielmann-vereinsbulli-2026.html'
URL = 'https://nbc-nordhorn.de/' + SLUG
REEL = 'https://www.instagram.com/reel/DhAgo8CB8Gk/?jplx=MXh3MTM5b3h3YWMy'


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.handle_starttag = lambda tag, attrs: self.tags.append((tag, dict(attrs)))
        self.feed(html)


class CampaignPublicationTests(unittest.TestCase):
    def test_reel_cta_is_in_intro_before_detail_copy_on_mobile(self):
        home = (ROOT / 'index.html').read_text()
        intro = re.search(r'<div class="campaign-copy">(.*?)<div class="campaign-growth"', home, re.S)
        self.assertIsNotNone(intro)
        assert intro is not None
        self.assertIn(REEL, intro.group(1))
        self.assertLess(intro.group(1).index(REEL), intro.group(1).index('Viele Jugendteams'))

    def test_public_campaign_is_prominent_and_links_to_real_reel_without_embed(self):
        home = (ROOT / 'index.html').read_text()
        feature = re.search(r'<section\b[^>]*id="vrielmann".*?</section>', home, re.S)
        self.assertIsNotNone(feature, 'Publish a dedicated homepage campaign feature')
        assert feature is not None
        block = feature.group()
        self.assertLess(home.index('id="home-photo-hero"'), feature.start())
        self.assertLess(feature.end(), home.index('id="about"'))
        self.assertEqual(home.count('id="vrielmann"'), 1)
        self.assertIn('./' + SLUG, block)
        self.assertIn('Teilhabe', block)
        self.assertIn('10.000', block)
        article = (ROOT / SLUG).read_text()
        for html in [block, article]:
            anchors = [a for t, a in Tags(html).tags if t == 'a' and a.get('href') == REEL]
            self.assertTrue(anchors, 'Use the supplied reel URL exactly')
            for anchor in anchors:
                self.assertEqual(anchor.get('target'), '_blank')
                self.assertIn('noopener', anchor.get('rel', ''))
            self.assertFalse(any(t == 'iframe' or (t == 'script' and 'instagram' in a.get('src', '')) for t, a in Tags(html).tags))
            self.assertNotIn('Jetzt abstimmen', html)
            self.assertNotIn('Instagram-Link folgt', html)
        for paragraph in PARAGRAPHS:
            self.assertIn(paragraph, article)
        self.assertIn(TITLE, article)
        tags = Tags(article).tags
        self.assertFalse(any(t == 'meta' and a.get('name') == 'robots' and 'noindex' in a.get('content', '') for t, a in tags))
        self.assertIn(('link', {'rel': 'canonical', 'href': URL}), tags)
        self.assertNotIn('Textentwurf zur Ansicht', article)
        match = re.search(r'<script type="application/ld\+json">(.*?)</script>', article, re.S)
        assert match is not None
        schema = json.loads(match.group(1))
        item = next(i for i in schema['@graph'] if i['@type'] == 'NewsArticle')
        self.assertEqual(item['headline'], TITLE)
        self.assertTrue(item['datePublished'].startswith('2026-12-16'))
        self.assertEqual(item['mainEntityOfPage']['@id'], URL)
        overview = (ROOT / 'news.html').read_text()
        match = re.search(r'<script type="application/ld\+json">(.*?)</script>', overview, re.S)
        assert match is not None
        graph = json.loads(match.group(1))['@graph']
        items = next(i for i in graph if i['@type'] == 'ItemList')['itemListElement']
        self.assertEqual(items[0]['url'], URL)
        self.assertEqual([i['position'] for i in items], list(range(1, len(items)+1)))
        self.assertEqual(len(items), len({i['url'] for i in items}))
        self.assertIn(str(len(items)) + ' Artikel', overview)
        self.assertIn('./' + SLUG, overview)
        locs = [x.text for x in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')]
        self.assertEqual(locs.count(URL), 1)


if __name__ == '__main__':
    unittest.main()
