# -*- coding: utf-8 -*-
"""Inline data/scholar-guides.json and data/public-texts.json into src/index.html."""
import os, json, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'src', 'index.html')
GUIDES = os.path.join(ROOT, 'data', 'scholar-guides.json')
TEXTS = os.path.join(ROOT, 'data', 'public-texts.json')
START = '/*__SHUMAI_EMBED_START__*/'
END = '/*__SHUMAI_EMBED_END__*/'

def js_json(path):
    obj = json.load(open(path, encoding='utf-8'))
    s = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    s = s.replace('</', '<\\/').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
    return s

def main():
    html = open(HTML, encoding='utf-8').read()
    block = (START + '\n'
             + 'const SCHOLAR_GUIDES = ' + js_json(GUIDES) + ';\n'
             + 'const PUBLIC_TEXTS = ' + js_json(TEXTS) + ';\n'
             + END)
    if START in html and END in html:
        html = re.sub(re.escape(START) + r'.*?' + re.escape(END), lambda m: block, html, flags=re.S)
    else:
        anchor = 'function getPublicText(id){'
        i = html.index(anchor)
        html = html[:i] + block + '\n' + html[i:]
    open(HTML, 'w', encoding='utf-8', newline='').write(html)
    print('embedded guides/texts; index bytes', os.path.getsize(HTML))

if __name__ == '__main__':
    main()
