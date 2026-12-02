"""Build the offline HTML and source ZIP. Run: python3 tools/build_swish20.py"""
from pathlib import Path
import base64
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'downloads'


def data_url(path, mime):
    return 'data:' + mime + ';base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def build():
    OUT.mkdir(exist_ok=True)
    html = (ROOT / 'swish20.html').read_text()
    css = (ROOT / 'css/swish20.css').read_text()
    for font in ['oswald-latin.woff2', 'inter-latin.woff2']:
        css = css.replace('../fonts/' + font, data_url(ROOT / 'fonts' / font, 'font/woff2'))
    licenses = '\n\n'.join((ROOT / 'fonts' / name).read_text() for name in ['Oswald-OFL.txt', 'Inter-OFL.txt'])
    licenses = '\n'.join(line.rstrip() for line in licenses.splitlines())
    css = '/* Embedded font licenses:\n' + licenses.replace('*/', '* /') + '\n*/\n' + css
    html = html.replace('<link rel="stylesheet" href="./css/swish20.css">', '<style>\n' + css + '\n</style>')
    html = html.replace('./favicon.ico', data_url(ROOT / 'favicon.ico', 'image/x-icon'))
    for script in ['swish20-core.js', 'swish20-ui.js']:
        source = (ROOT / 'js' / script).read_text()
        assert not re.search(r'</script', source, re.I), 'Escape inline script terminators before bundling'
        html = html.replace('<script defer src="./js/' + script + '"></script>', '')
        # Execute after the DOM exists, matching defer semantics of the editable source.
        html = html.replace('</body>', '<script>\n' + source + '\n</script>\n</body>')
    assert 'src="./js/' not in html and "../fonts/" not in html
    html = '\n'.join(line.rstrip() for line in html.splitlines()) + '\n'
    (OUT / 'NBC-SWISH20.html').write_text(html)
    files = ['swish20.html', 'css/swish20.css', 'js/swish20-core.js', 'js/swish20-ui.js',
             'fonts/oswald-latin.woff2', 'fonts/inter-latin.woff2',
             'fonts/Oswald-OFL.txt', 'fonts/Inter-OFL.txt', 'favicon.ico',
             'tests/swish20-core.test.cjs', 'SWISH20-README.md', 'tools/build_swish20.py']
    with zipfile.ZipFile(OUT / 'NBC-SWISH20-Quellcode.zip', 'w') as archive:
        for name in files + ['NBC-SWISH20.html']:
            path = OUT / name if name == 'NBC-SWISH20.html' else ROOT / name
            info = zipfile.ZipInfo(name)  # Stable DOS epoch; reproducible archive metadata.
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes())
    print('Built offline HTML:', (OUT / 'NBC-SWISH20.html').stat().st_size, 'bytes')
    print('Built source ZIP:', (OUT / 'NBC-SWISH20-Quellcode.zip').stat().st_size, 'bytes')


if __name__ == '__main__':
    build()
