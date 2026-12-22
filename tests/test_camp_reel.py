from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
REEL = 'https://www.instagram.com/reel/DhNUh1vBNQO/?gwpx=ZXRlZTB5cGcwMGgz'


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.handle_starttag = lambda tag, attrs: self.tags.append((tag, dict(attrs)))
        self.feed(html)


class CampReelTests(unittest.TestCase):
    def test_camp_reel_has_visible_safe_clickthrough_on_both_camp_surfaces(self):
        for name in ['index.html', 'Camp2027.html']:
            with self.subTest(page=name):
                html = (ROOT / name).read_text()
                if name == 'index.html':
                    block = re.search(r'<section id="camp".*?</section>', html, re.S)
                else:
                    block = re.search(r'<section[^>]*id="camp-reel".*?</section>', html, re.S)
                self.assertIsNotNone(block)
                assert block is not None
                tags = Tags(block.group()).tags
                links = [a for t, a in tags if t == 'a' and a.get('href') == REEL]
                self.assertEqual(len(links), 1)
                self.assertEqual(links[0].get('target'), '_blank')
                self.assertIn('noopener', links[0].get('rel', ''))
                self.assertIn('noreferrer', links[0].get('rel', ''))
                self.assertIn('Reel auf Instagram ansehen', block.group())
                self.assertNotIn('<iframe', html)
                self.assertFalse(any(t == 'script' and 'instagram' in a.get('src', '') for t, a in Tags(html).tags))
        camp = (ROOT / 'Camp2027.html').read_text()
        self.assertIn('id="camp-reel"', camp)
        self.assertLess(camp.index('class="intro wrap"'), camp.index('id="camp-reel"'))
        self.assertLess(camp.index('id="camp-reel"'), camp.index('id="camp-infos"'))
        self.assertIn('öffnet Instagram in einem neuen Tab', camp)
        self.assertIn('camp2027.css?v=camp-reel-20261222', camp)


if __name__ == '__main__':
    unittest.main()
