from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
WELCOME = 'Für Anfänger, Fortgeschrittene und alle, die Basketball einfach mal ausprobieren möchten.'


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.handle_starttag = lambda tag, attrs: self.tags.append((tag, dict(attrs)))
        self.feed(html)


class CampAllLevelsTests(unittest.TestCase):
    def test_inclusive_message_is_prominent_on_camp_homepage_and_share_previews(self):
        camp = (ROOT / 'Camp2027.html').read_text()
        hero = re.search(r'<p class="lead">(.*?)</p>', camp, re.S)
        assert hero is not None
        self.assertIn(WELCOME, hero.group(1))
        self.assertIn('Vorkenntnisse sind nicht nötig.', hero.group(1))
        self.assertIn('<strong>Bei uns sind alle willkommen – mit und ohne Basketballerfahrung.</strong>', camp)
        self.assertNotIn('für junge Talente', camp)
        home = (ROOT / 'index.html').read_text()
        feature = re.search(r'<section id="camp".*?</section>', home, re.S)
        assert feature is not None
        self.assertIn(WELCOME, feature.group())
        tags = Tags(camp).tags
        for key in ['description', 'og:description']:
            meta = next(a for t, a in tags if t == 'meta' and a.get('name', a.get('property')) == key)
            self.assertIn('Anfänger', meta['content'])
            self.assertIn('ausprobieren', meta['content'])
        for id in ['camp-share-whatsapp', 'camp-share-email']:
            link = next(a for t, a in tags if t == 'a' and a.get('id') == id)
            values = parse_qs(urlparse(link['href']).query)
            text = values['text' if id.endswith('whatsapp') else 'body'][0]
            self.assertIn(WELCOME, text)
            self.assertIn('https://nbc-nordhorn.de/Camp2027.html', text)

    def test_current_flyer_replaces_save_the_date_in_display_and_download(self):
        camp = (ROOT / 'Camp2027.html').read_text()
        tags = Tags(camp).tags
        poster = next(a for t, a in tags if t == 'img' and a.get('class') == 'camp-poster-image')
        self.assertEqual(poster['src'], './images/camp2027-flyer-720.webp')
        self.assertEqual((poster['width'], poster['height']), ('720', '1018'))
        self.assertIn('Anfänger', poster['alt'])
        self.assertNotIn('Save-the-Date', camp)
        self.assertNotIn('camp2027-poster-', camp)
        download = next(a for t, a in tags if t == 'a' and a.get('id') == 'camp-instagram-download')
        self.assertEqual(download['href'], './images/camp2027-flyer-original.jpg')
        for name in ['camp2027-flyer-original.jpg', 'camp2027-flyer-360.webp', 'camp2027-flyer-720.webp']:
            self.assertTrue((ROOT / 'images' / name).is_file())
        self.assertIn('Für die Anmeldung gelten die Jahrgänge 2010–2018.', camp)
        self.assertIn('camp2027-share.js?v=all-levels-20261220', camp)


if __name__ == '__main__':
    unittest.main()
