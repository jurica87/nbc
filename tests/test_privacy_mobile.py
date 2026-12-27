"""Regression guards for privacy readability and non-obscuring mobile CTAs.

Actual computed contrast and overlap are also exercised in the browser release checks.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class PrivacyMobileTests(unittest.TestCase):
    def test_provider_details_replace_placeholder_without_hiding_pages_hosting(self):
        html = (ROOT / 'Datenschutz.html').read_text()
        for value in ['checkdomain GmbH', 'Große Burgstraße 27/29', '23552 Lübeck', 'GitHub Pages']:
            self.assertTrue(value in html, f'Missing provider detail: {value}')
        self.assertFalse(re.search(r'\[[^\]]*(?:Hoster|Hosters)[^\]]*\]', html))
        self.assertIn('https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement', html)

    def test_privacy_headings_have_scoped_dark_style_and_wrap_on_mobile(self):
        html = (ROOT / 'Datenschutz.html').read_text()
        self.assertIn('privacy-content', html)
        rule = re.search(r'\.privacy-content h2\s*\{([^}]+)\}', html)
        assert rule is not None, 'Privacy heading rule must override preflight and legacy white headings'
        self.assertRegex(rule.group(1), r'color:\s*#1a1a2e\b')
        title = re.search(r'\.privacy-content h1\s*\{([^}]+)\}', html)
        assert title is not None
        self.assertIn('overflow-wrap: anywhere', title.group(1))

    def test_home_and_privacy_use_shared_nonfloating_mobile_membership_control(self):
        for page in ['index.html', 'Datenschutz.html']:
            html = (ROOT / page).read_text()
            self.assertIn('href="./css/member-cta.css?v=mobile-flow-1"', html)
            self.assertRegex(html, r'<a\b[^>]*href="\./Mitgliedschaft.html"[^>]*class="member-btn"')
            self.assertEqual(html.count('class="member-btn"'), 1)
        css = (ROOT / 'css/member-cta.css').read_text()
        self.assertIn('@media (max-width: 1023px)', css)
        mobile = css.split('@media (max-width: 1023px)', 1)[1]
        for rule in ['position: static', 'animation: none', 'transform: none', 'min-height: 44px']:
            self.assertIn(rule, mobile)
        self.assertNotIn('display: none', mobile)


if __name__ == '__main__':
    unittest.main()
