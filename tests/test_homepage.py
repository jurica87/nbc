"""Homepage regression checks. Run: python3 -m unittest discover -s tests -v"""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Elements(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class HomepageTests(unittest.TestCase):
    def test_removed_runner_has_no_homepage_launcher_or_public_page(self):
        html = (ROOT / 'index.html').read_text()
        links = [a.get('href', '') for tag, a in Elements(html).tags if tag == 'a']
        self.assertFalse(any('hoop-runner' in link for link in links))
        self.assertNotIn('Hoop Runner', html)
        self.assertFalse((ROOT / 'hoop-runner.html').exists())
        self.assertTrue((ROOT / 'swish20.html').is_file())

    def test_floating_basketball_opens_swish20(self):
        html = (ROOT / 'index.html').read_text()
        links = [a for tag, a in Elements(html).tags
                 if tag == 'a' and a.get('id') == 'swish20-launcher']
        self.assertEqual(len(links), 1)
        link = links[0]
        self.assertEqual(link['href'], './swish20.html')
        self.assertEqual(link['aria-label'], 'SWISH 20 spielen')
        self.assertEqual(link['title'], 'SWISH 20 spielen')
        self.assertTrue({'fixed', 'bottom-6', 'right-6', 'z-50'}.issubset(link['class'].split()))
        self.assertNotIn('target', link)
        self.assertIn('.basketball-float', html)

    def test_hero_photo_preserves_existing_centered_content(self):
        html = (ROOT / 'index.html').read_text()
        hero = re.search(r'<header\b[^>]*id="home-photo-hero"[^>]*>.*?</header>', html, re.S)
        self.assertIsNotNone(hero, 'Show the approved photo behind the existing Game On hero')
        assert hero is not None
        elements = Elements(hero.group()).tags
        photo = [a for tag, a in elements if tag == 'img' and a.get('class') == 'hero-photo']
        self.assertEqual(len(photo), 1)
        self.assertEqual(photo[0]['src'], './images/home-hero-action.jpg')
        self.assertEqual((photo[0]['width'], photo[0]['height']), ('1280', '1020'))
        self.assertTrue((ROOT / 'images/home-hero-original.jpg').is_file())
        self.assertEqual(photo[0]['alt'], '')
        self.assertEqual(photo[0].get('fetchpriority'), 'high')
        self.assertTrue((ROOT / photo[0]['src']).is_file())
        self.assertIn('text-center px-4 max-w-5xl mx-auto mt-12', hero.group())
        self.assertIn('GAME <span', hero.group())
        self.assertNotIn('hero-credit', hero.group())
        links = [a.get('href') for tag, a in elements if tag == 'a']
        self.assertEqual(links, ['#teams', './Probetraining.html'])
        self.assertIn('./css/home-hero.css?v=logo-watermark-2', html)
        css = (ROOT / 'css/home-hero.css').read_text()
        self.assertIn('70svh', css)
        self.assertIn('object-fit: contain', css)

    def test_hero_adds_the_supplied_left_photo_and_keeps_the_right_photo(self):
        html = (ROOT / 'index.html').read_text()
        match = re.search(r'<header\b[^>]*id="home-photo-hero"[^>]*>.*?</header>', html, re.S)
        self.assertIsNotNone(match)
        assert match is not None
        hero = match.group()
        photos = [a for tag, a in Elements(hero).tags
                  if tag == 'img' and 'hero-photo' in a.get('class', '').split()]
        self.assertEqual(len(photos), 2)
        left = next(a for a in photos if 'hero-photo--left' in a['class'].split())
        self.assertEqual(left['src'], './images/home-hero-left.webp')
        self.assertEqual((left['width'], left['height']), ('640', '1020'))
        self.assertEqual(left['alt'], '')
        self.assertTrue((ROOT / left['src']).is_file())
        self.assertIn('./images/home-hero-action.jpg', [a['src'] for a in photos])
        self.assertNotIn('hero-credit', hero)

    def test_homepage_omits_photo_credits_but_keeps_philipp_heils_coach_role(self):
        html = (ROOT / 'index.html').read_text()
        self.assertFalse('hero-credit' in html, 'Homepage hero must not show the removed photo credit')
        captions = re.findall(r'<figcaption\b[^>]*>.*?</figcaption>', html, re.S)
        for caption in captions:
            self.assertNotRegex(caption, r'(?i)philipp\s*heils|philippheils\.jpg')
        self.assertIn('Trainerteam: Waldemar Walther, Philipp Heils, Andreas Kemper.', html)

    def test_game_on_has_a_subtle_noninteractive_original_logo_watermark(self):
        css = (ROOT / 'css/home-hero.css').read_text()
        match = re.search(r'#home-photo-hero h1::before\s*\{([^}]+)\}', css, re.S)
        self.assertIsNotNone(match, 'Place the existing NBC logo behind Game On')
        assert match is not None
        rule = match.group(1)
        self.assertIn('../NBC_Logo.png', rule)
        self.assertIn('pointer-events: none', rule)
        self.assertIn('top: 50%', rule)
        self.assertIn('left: 50%', rule)
        self.assertIn('width: clamp(220px, 36vw, 480px)', rule)
        opacity = re.search(r'opacity:\s*([.\d]+)', rule)
        assert opacity is not None
        self.assertGreater(float(opacity.group(1)), 0)
        self.assertLessEqual(float(opacity.group(1)), 0.1)
        self.assertTrue((ROOT / 'NBC_Logo.png').is_file())

    def test_camp_is_a_direct_desktop_link_and_first_mobile_item(self):
        html = (ROOT / 'index.html').read_text()
        nav = re.search(r'<nav\b.*?</nav>', html, re.S)
        assert nav is not None
        links = {a.get('id'): a for tag, a in Elements(nav.group()).tags if tag == 'a' and a.get('id')}
        self.assertIn('nav-camp', links, 'Camp needs its own top-level desktop navigation link')
        self.assertIn('mobile-camp', links, 'Camp needs an immediately visible mobile menu entry')
        self.assertEqual(links['nav-camp']['href'], './Camp2027.html')
        self.assertEqual(links['mobile-camp']['href'], './Camp2027.html')
        self.assertEqual(links['mobile-camp'].get('onclick'), 'closeMenu()')
        self.assertIn('text-nbc-purple', links['nav-camp']['class'].split())
        self.assertIn('text-nbc-purple', links['mobile-camp']['class'].split())
        self.assertRegex(nav.group(), r'href="#halle"[^>]*>Halle</a>\s*<a id="nav-camp"')
        self.assertLess(nav.group().index('id="mobile-camp"'), nav.group().index('>VEREIN</span>'))
        self.assertEqual(nav.group().count('href="./Camp2027.html"'), 2,
                         'Move the old submenu links instead of duplicating them')
        desktop = next(a for tag, a in Elements(nav.group()).tags if a.get('id') == 'desktop-menu')
        self.assertIn('xl:flex', desktop['class'])
        self.assertIn('whitespace-nowrap', desktop['class'])
        mobile = next(a for tag, a in Elements(nav.group()).tags if a.get('id') == 'mobile-menu')
        self.assertIn('xl:hidden', mobile['class'])
        self.assertIn('overflow-y-auto', mobile['class'])

    def test_simon_sperling_honours_include_both_awards_and_the_complete_certificate(self):
        html = (ROOT / 'index.html').read_text()
        entries = re.findall(r'<article\b[^>]*id="simon-sperling-ehrungen"[^>]*>.*?</article>', html, re.S)
        self.assertEqual(len(entries), 1, 'Add Simon once in the existing Hall of Fame cabinet')
        entry = entries[0]
        for phrase in ['Simon Sperling', 'jahrzehntelange', 'November 2026', 'Kreissportbund',
                       'Landkreis', 'Vereinsheld', 'Stadt Nordhorn', 'Ehrenamtspass 2027', '30. November 2026']:
            self.assertIn(phrase, entry)
        self.assertIn('display-case__exhibit', entry)
        tags = Elements(entry).tags
        photos = [a for t, a in tags if t == 'img']
        self.assertEqual(len(photos), 2, 'Keep both supplied certificates together in the same exhibit')
        self.assertEqual({a['src'] for a in photos}, {
            './images/simon-sperling-ehrenamtspass-2027-original.jpg',
            './images/simon-sperling-vereinsheld-2026-original.jpg'})
        for photo in photos:
            self.assertIn('object-contain', photo['class'])
            self.assertEqual(photo.get('loading'), 'lazy')
            self.assertIn(photo['src'], [a.get('href') for t, a in tags if t == 'a'])
            self.assertTrue((ROOT / photo['src']).is_file())
        self.assertIn('13. November 2026', entry)
        self.assertIn('Vereinsheld 2026', entry)
        self.assertIn('display-case__documents', entry)
        self.assertIn('./css/hall-of-fame.css?v=honours-certificates-2026', html)

    def test_achievements_are_exhibits_in_a_shared_display_cabinet(self):
        html = (ROOT / 'index.html').read_text()
        match = re.search(r'<section\b[^>]*id="erfolge"[^>]*>(.*?)</section>', html, re.S)
        assert match is not None
        elements = Elements(match.group()).tags
        cabinet = [attrs for _, attrs in elements
                   if 'display-case' in attrs.get('class', '').split()]
        self.assertEqual(len(cabinet), 1, 'Achievements need one shared glass display cabinet')
        for class_name, expected in [('display-case__exhibit', 4),
                                     ('display-case__shelf', 4),
                                     ('display-case__plaque', 4)]:
            self.assertEqual(sum(class_name in attrs.get('class', '').split()
                                 for _, attrs in elements), expected)
        shelves = [attrs for _, attrs in elements
                   if 'display-case__shelf' in attrs.get('class', '').split()]
        self.assertTrue(all(attrs.get('aria-hidden') == 'true' for attrs in shelves))
        self.assertIn('./css/hall-of-fame.css',
                      [attrs.get('href', '').split('?', 1)[0] for tag, attrs in Elements(html).tags if tag == 'link'])
        self.assertTrue((ROOT / 'css/hall-of-fame.css').is_file())

    def test_achievements_reachable_from_desktop_mobile_and_footer(self):
        html = (ROOT / 'index.html').read_text()
        nav = re.search(r'<nav\b.*?</nav>', html, re.S)
        footer = re.search(r'<footer\b.*?</footer>', html, re.S)
        assert nav is not None and footer is not None
        self.assertEqual(nav.group().count('href="#erfolge"'), 2,
                         'Desktop and mobile navigation each need an achievements link')
        self.assertIn('href="#erfolge"', footer.group())
        mobile = re.search(r'id="mobile-menu"(.*?)</nav>', nav.group(), re.S)
        assert mobile is not None
        link = next(attrs for tag, attrs in Elements(mobile.group()).tags
                    if tag == 'a' and attrs.get('href') == '#erfolge')
        self.assertEqual(link.get('onclick'), 'closeMenu()')

    def test_hall_of_fame_shows_documented_achievements_with_full_images(self):
        html = (ROOT / 'index.html').read_text()
        match = re.search(r'<section\b[^>]*id="erfolge"[^>]*>(.*?)</section>', html, re.S)
        self.assertIsNotNone(match, 'Homepage needs a dedicated achievements section')
        assert match is not None
        section = match.group(0)
        self.assertIn('HALL OF FAME', section)
        self.assertIn('aria-labelledby="erfolge-title"', section)
        for title in ['Sterne des Sports', 'Turniersieg in Spelle', 'Sascha Weirich']:
            self.assertIn(title, section)
        elements = Elements(section).tags
        self.assertEqual(sum(tag == 'article' for tag, _ in elements), 4)
        images = [attrs for tag, attrs in elements if tag == 'img']
        self.assertEqual(len(images), 5)
        links = [attrs['href'] for tag, attrs in elements if tag == 'a']
        for image in images:
            self.assertTrue(image.get('alt'))
            self.assertEqual(image.get('loading'), 'lazy')
            self.assertIn('object-contain', image.get('class', ''))
            self.assertGreater(int(image['width']), 0)
            self.assertGreater(int(image['height']), 0)
            self.assertTrue((ROOT / image['src']).is_file())
            self.assertIn(image['src'], links, 'Original photo must be accessible at full size')
        for article in ['./news/sterne-des-sports-2026.html', './news/turniersieg-spelle-2026.html']:
            self.assertIn(article, links)
            self.assertTrue((ROOT / article).is_file())
        ids = [attrs['id'] for _, attrs in Elements(html).tags if 'id' in attrs]
        self.assertEqual(len(ids), len(set(ids)), 'Homepage IDs must be unique')


if __name__ == '__main__':
    unittest.main()
