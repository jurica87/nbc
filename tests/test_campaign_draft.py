from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / 'entwuerfe' / 'vrielmann-bulli.html'
SLUG = 'entwuerfe/vrielmann-bulli.html'
TITLE = 'Von 88 auf 180: Unsere Energie braucht einen Vereinsbulli'
PARAGRAPHS = [
    'Beim Vereinswechsel waren wir 88 Mitglieder. Sieben Monate später sind wir genau 180. Unsere Mitgliederzahl hat sich mehr als verdoppelt. Das ist für uns nicht nur ein Erfolg, sondern auch ein Auftrag, soziale Verantwortung zu übernehmen: Wir wollen einen Verein aufbauen, in dem Kinder, Jugendliche und Erwachsene ihren Platz im Team finden.',
    'Ein Auswärtsspiel beginnt lange vor dem Sprungball: Die Mannschaft muss zur Halle kommen, die Ausrüstung muss mit. Unser nächstes Ziel ist deshalb ein eigener Vereinsbulli. Mit ihm möchten wir gemeinsame Fahrten zu Spielen und Turnieren besser planen. Er soll unseren Teams helfen und die Organisation im Vereinsalltag erleichtern.',
    'Als neuer Verein stehen wir finanziell noch am Anfang. Für unseren Aufbau waren bereits teure Anschaffungen notwendig; Rücklagen konnten wir bisher noch nicht aufbauen. Große Vereine, die über viele Jahre finanzielle Reserven bilden konnten, starten hier mit anderen Voraussetzungen. Eine Förderung würde uns deshalb besonders helfen.',
    'Die Nachfrage bei den Kindern ist hoch. Wir haben bereits viele Jugendteams und einen vollen, eng getakteten Spielplan. Schon unsere U12 muss für Auswärtsspiele beispielsweise nach Vechta, Lohne oder Dinklage fahren. Ein Vereinsbulli würde uns deshalb nicht nur bei einzelnen besonderen Fahrten helfen, sondern im laufenden Spielbetrieb.',
    'Soziale Verantwortung bedeutet für uns, Teilhabe zu fördern. Mit dem Bulli wollen wir dazu beitragen, dass der Weg zum Auswärtsspiel nicht von den Fahrmöglichkeiten einzelner Familien abhängt. So möchten wir Eltern und Ehrenamtliche entlasten und das Miteinander über das Training hinaus stärken.',
    'Dafür bewerben wir uns bei Vrielmanns Vereinsaktion „Volt ihr Bares?!“ um 10.000 Euro. Die Förderung möchten wir für die Anschaffung des Fahrzeugs einsetzen. So würde aus der Unterstützung etwas, das unserem Verein über viele Spieltage hinweg zugutekommt.',
    'Was Vrielmann „Energie im Verein“ nennt, erleben wir beim NBC jede Woche: Menschen kommen zum Training, lernen miteinander und setzen sich für ihre Mannschaft ein. Genau diese Energie wollen wir mitnehmen, wenn es zur nächsten Halle geht.',
    'Schaut euch unser Bewerbungsvideo an und teilt es mit Menschen, die den Basketball in Nordhorn unterstützen möchten. Über den weiteren Verlauf der Aktion informieren wir euch hier.',
]


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.handle_starttag = lambda tag, attrs: self.tags.append((tag, dict(attrs)))
        self.feed(html)


class CampaignDraftTests(unittest.TestCase):
    def test_isolated_draft_has_clear_status_and_is_not_indexable(self):
        html = DRAFT.read_text()
        tags = Tags(html).tags
        robots = next(a['content'] for t, a in tags if t == 'meta' and a.get('name') == 'robots')
        self.assertEqual(robots, 'noindex, nofollow, noarchive')
        self.assertFalse(any(t == 'link' and a.get('rel') == 'canonical' for t, a in tags))
        self.assertFalse(any(t == 'meta' and a.get('property', '').startswith('og:') for t, a in tags))
        self.assertNotIn('application/ld+json', html)
        self.assertIn('Textentwurf zur Ansicht', html)
        self.assertIn('Der Beitrag ist veröffentlicht', html)
        self.assertIn('../news/vrielmann-vereinsbulli-2026.html', html)
        self.assertEqual(sum(t == 'h1' for t, _ in tags), 1)
        self.assertIn('<h1', html)
        self.assertIn(TITLE, html)
        self.assertIn('Soziale Verantwortung · Teilhabe · Gemeinschaft', html)
        self.assertIn('Unser Wachstum ist auch ein Auftrag, Teilhabe zu fördern und Familien sowie Ehrenamtliche zu entlasten.', html)
        self.assertIn('<h2>Mehr als ein Fahrzeug: Teilhabe fördern</h2>', html)
        self.assertIn('<p class="social-highlight">Soziale Verantwortung bedeutet für uns, Teilhabe zu fördern.', html)

    def test_approved_article_copy_and_supplied_growth_facts_are_complete(self):
        html = DRAFT.read_text()
        body = re.search(r'<div class="prose[^>]*>(.*?)</div>', html, re.S)
        self.assertIsNotNone(body)
        assert body is not None
        paragraphs = re.findall(r'<p(?:\s+class="[^"]*")?>(.*?)</p>', body.group(1), re.S)
        self.assertEqual(paragraphs, PARAGRAPHS)
        self.assertIn('>88<', html)
        self.assertIn('Mitglieder beim Vereinswechsel', html)
        self.assertNotIn('Mitglieder beim Start', html)
        self.assertIn('>180<', html)
        self.assertIn('7 Monate', html)
        self.assertIn('10.000 Euro', html)
        for unsupported in ['gewonnen', 'Endrunde erreicht', '180 aktive', '180 Kinder']:
            self.assertNotIn(unsupported, html)

    def test_no_fake_instagram_or_voting_link_and_no_campaign_integration(self):
        html = DRAFT.read_text()
        self.assertNotIn('href="#"', html)
        self.assertNotIn('instagram.com', html)
        self.assertNotIn('Jetzt abstimmen', html)
        self.assertNotIn('Voting', html)
        for name in ['index.html', 'news.html', 'sitemap.xml']:
            self.assertNotIn(SLUG, (ROOT / name).read_text())
        self.assertIn('../js/cookie-consent.js', html)
        self.assertIn('../css/cookie-consent.css', html)


if __name__ == '__main__':
    unittest.main()
