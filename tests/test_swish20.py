"""SWISH20 delivery checks; interactive acceptance is exercised in a real browser."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Tags(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class Swish20Tests(unittest.TestCase):
    def test_standalone_download_is_offline_and_source_archive_is_complete(self):
        import zipfile
        portable = ROOT / 'downloads/NBC-SWISH20.html'
        self.assertTrue(portable.is_file(), 'Deliver a complete single-file game')
        html = portable.read_text()
        tags = Tags(html).tags
        self.assertFalse(any(t == 'script' and a.get('src') for t, a in tags))
        self.assertFalse(any(t == 'link' and a.get('rel') == 'stylesheet' for t, a in tags))
        self.assertIn('data:font/woff2;base64,', html)
        self.assertFalse(any(line.endswith((' ', '\t')) for line in html.splitlines()),
                         'Generated font-license comments should not introduce trailing whitespace')
        self.assertIn('SwishCore', html)
        ids = [a['id'] for _, a in tags if a.get('id')]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sum(t == 'h1' for t, _ in tags), 1)
        with zipfile.ZipFile(ROOT / 'downloads/NBC-SWISH20-Quellcode.zip') as archive:
            self.assertIsNone(archive.testzip())
            for name in ['swish20.html', 'css/swish20.css', 'js/swish20-core.js', 'js/swish20-ui.js',
                         'fonts/Inter-OFL.txt', 'fonts/Oswald-OFL.txt', 'NBC-SWISH20.html', 'SWISH20-README.md']:
                self.assertIn(name, archive.namelist())

    def test_playable_page_has_one_control_visible_scores_and_only_local_assets(self):
        path = ROOT / 'swish20.html'
        self.assertTrue(path.is_file(), 'Deliver the playable game, not only a concept')
        html = path.read_text()
        tags = Tags(html).tags
        ids = {a.get('id'): (t, a) for t, a in tags if a.get('id')}
        for name in ['court', 'game-canvas', 'score', 'clock', 'best', 'feedback', 'save-note']:
            self.assertIn(name, ids)
        self.assertEqual(ids['court'][0], 'button')
        self.assertEqual(ids['court'][1].get('type'), 'button')
        self.assertEqual(ids['feedback'][1].get('aria-live'), 'polite')
        self.assertFalse(any(t == 'input' for t, _ in tags), 'No name or account form')
        scripts = [a['src'] for t, a in tags if t == 'script' and a.get('src')]
        self.assertEqual(scripts, ['./js/swish20-core.js', './js/swish20-ui.js'])
        for asset in scripts + [a['href'] for t, a in tags if t == 'link' and a.get('rel') == 'stylesheet']:
            self.assertNotIn('://', asset)
            self.assertTrue((ROOT / asset).is_file())
        self.assertNotIn('user-scalable=no', html)
        css = (ROOT / 'css/swish20.css').read_text()
        self.assertIn('prefers-reduced-motion', css)
        self.assertIn('focus-visible', css)
        self.assertIn('touch-action: manipulation', css)
        self.assertNotIn('https://', css)
        ui = (ROOT / 'js/swish20-ui.js').read_text()
        self.assertIn('visibilitychange', ui)
        self.assertIn('ResizeObserver', ui)
        self.assertNotIn('fetch(', ui)
        self.assertNotIn('XMLHttpRequest', ui)
        self.assertNotIn('eval(', ui)


if __name__ == '__main__':
    unittest.main()
