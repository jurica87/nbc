from html.parser import HTMLParser
from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = 'https://zukunft.vrielmann.com/voltihrbares'
THANKS = 'Danke, Vrielmann, für dieses Engagement für unsere Region und die Chance, solche Vereinsprojekte möglich zu machen.'


class Images(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.images = []
        self.links = []
        self.handle_starttag = self.start
        self.feed(html)

    def start(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'img':
            self.images.append(attrs)
        elif tag == 'a':
            self.links.append(attrs)


class OrganizerTests(unittest.TestCase):
    def test_organizer_logo_thanks_and_real_campaign_link_on_both_pages(self):
        for path in ['index.html', 'news/vrielmann-vereinsbulli-2026.html']:
            with self.subTest(path=path):
                html = (ROOT / path).read_text()
                if path == 'index.html':
                    match = re.search(r'<section id="vrielmann".*?</section>', html, re.S)
                    assert match is not None
                    html = match.group()
                tags = Images(html)
                logos = [i for i in tags.images if i.get('src', '').endswith('/vrielmann-logo.png')]
                self.assertEqual(len(logos), 1)
                self.assertEqual(logos[0]['alt'], 'Vrielmann')
                self.assertIn('campaign-organizer-logo', logos[0]['class'])
                links = [a for a in tags.links if a.get('href') == CAMPAIGN]
                self.assertGreaterEqual(len(links), 2)
                for link in links:
                    self.assertEqual(link.get('target'), '_blank')
                    self.assertIn('noopener', link.get('rel', ''))
                self.assertIn(THANKS, html)
                self.assertIn('insgesamt 50.000 Euro', html)
                self.assertIn('Zur Vrielmann-Vereinsaktion', html)
                self.assertNotIn('Danke für die 10.000', html)
                self.assertIn('vrielmann-campaign.css?v=organizer-20261217', (ROOT / path).read_text())
        source = json.loads((ROOT / 'images/vrielmann-logo-source.json').read_text())
        self.assertEqual(source['page'], CAMPAIGN)
        self.assertTrue(source['source'].startswith('https://zukunft.vrielmann.com/'))
        self.assertEqual((ROOT / 'images/vrielmann-logo.png').read_bytes()[:8], b'\x89PNG\r\n\x1a\n')


if __name__ == '__main__':
    unittest.main()
