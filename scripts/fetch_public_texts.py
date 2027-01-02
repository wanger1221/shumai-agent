# -*- coding: utf-8 -*-
"""Fetch public-domain Chinese classics from zh.wikisource and build data/public-texts.json.
Only public-domain texts are stored; modern in-copyright books are not included."""
import urllib.request, urllib.parse, json, re, time, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'public-texts.json')
API = 'https://zh.wikisource.org/w/api.php'
UA = {'User-Agent': 'ShumaiReader/1.0 (educational reading app; contact: local)'}

CACHE = os.path.join(ROOT, 'data', '.wikitext-cache')
os.makedirs(CACHE, exist_ok=True)
def cache_path(title):
    import hashlib
    return os.path.join(CACHE, hashlib.md5(title.encode('utf-8')).hexdigest() + '.txt')

def api_raw(title):
    cp = cache_path(title)
    if os.path.exists(cp):
        return open(cp, encoding='utf-8').read()
    q = urllib.parse.urlencode({'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'format': 'json', 'redirects': '1', 'titles': title})
    for attempt in range(6):
        try:
            req = urllib.request.Request(API + '?' + q, headers=UA)
            j = json.loads(urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace'))
            break
        except Exception as e:
            if '429' in str(e) or 'timed out' in str(e):
                time.sleep(10 * (attempt + 1)); continue
            raise
    else:
        return ''
    pages = j.get('query', {}).get('pages', {})
    for p in pages.values():
        if 'revisions' in p:
            txt = p['revisions'][0]['slots']['main'].get('*', '')
            open(cp, 'w', encoding='utf-8').write(txt)
            time.sleep(1.0)
            return txt
    return ''

def api_batch(titles):
    out = {}
    for i in range(0, len(titles), 30):
        chunk = titles[i:i+30]
        uncached = [t for t in chunk if not os.path.exists(cache_path(t))]
        if uncached:
            data = urllib.parse.urlencode({'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'format': 'json', 'redirects': '1', 'titles': '|'.join(uncached)}).encode('utf-8')
            for attempt in range(6):
                try:
                    req = urllib.request.Request(API, data=data, headers=UA)
                    j = json.loads(urllib.request.urlopen(req, timeout=45).read().decode('utf-8', 'replace'))
                    break
                except Exception as e:
                    if '429' in str(e) or 'timed out' in str(e):
                        time.sleep(10 * (attempt + 1)); continue
                    raise
            else:
                continue
            norm = {}
            for n in j.get('query', {}).get('normalized', []) or []: norm[n['to']] = n['from']
            for r in j.get('query', {}).get('redirects', []) or []: norm[r['to']] = norm.get(r['from'], r['from'])
            for p in j.get('query', {}).get('pages', {}).values():
                if 'revisions' in p:
                    t = p['title']
                    content = p['revisions'][0]['slots']['main'].get('*', '')
                    open(cache_path(t), 'w', encoding='utf-8').write(content)
                    if t in norm: open(cache_path(norm[t]), 'w', encoding='utf-8').write(content)
        for t in chunk:
            cp = cache_path(t)
            if os.path.exists(cp): out[t] = open(cp, encoding='utf-8').read()
        time.sleep(1.5)
    return out

def subpage_titles(index_title, only_display=None, limit=None):
    raw = api_raw(index_title)
    links = re.findall(r'\[\[/' + re.escape(index_title.split('/')[-1]) + r'/([^\]|#]+)(?:\|([^\]]+))?\]\]', raw)
    if not links:
        links = re.findall(r'\[\[/([^\]|#]+)(?:\|([^\]]+))?\]\]', raw)
    seen = set(); out = []
    for target, disp in links:
        t = index_title + '/' + target.strip()
        if t in seen: continue
        seen.add(t)
        out.append((t, (disp or target).strip()))
    if only_display:
        out = [x for x in out if x[1] in only_display]
    if limit: out = out[:limit]
    return out

def strip_templates(s):
    # keep first param of common inline templates
    for _ in range(6):
        s = re.sub(r'\{\{(?:另2|另|参\d?|參\d?|ruby|Ruby|nowrap)\|([^\n{}]+?)(?:\|[^\n{}]*)?\}\}', r'\1', s)
        s = re.sub(r'\{\{[^{}]*\}\}', '', s, flags=re.S)
    s = s.replace('{{', '').replace('}}', '')
    return s

def clean_wikitext(raw):
    s = raw or ''
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<ref[^>]*/>', '', s)
    s = re.sub(r'<ref[^>]*>.*?</ref>', '', s, flags=re.S)
    s = re.sub(r'<pages[^>]*/>', '', s)
    s = re.sub(r'\[\[(?:File|檔案|Image|图像|圖像):[^\]]*\]\]', '', s, flags=re.I)
    s = re.sub(r'-\{[Hh]\|[^\n]*\}-', '', s)
    # variant markup -{...}- -> plain text (prefer last pipe segment)
    for _ in range(3):
        s = re.sub(r'-\{([^{}]*)\}-', lambda m: (m.group(1).split('|')[-1] if '|' in m.group(1) else m.group(1)), s)
    s = re.sub(r'\{\|.*?\|\}', '', s, flags=re.S)
    s = re.sub(r'\{\{(?:header|Header|header2|Collection header|Textquality|檢索|wikipedia|Wikipedia|wjd|s2t|further|medical|醫療|Pd/[^}]+|pd-old[^}]*|versions|Textquality)[^{}]*\}\}', '', s, flags=re.S)
    s = strip_templates(s)
    # links
    def link_repl(m):
        inner = m.group(1)
        if ':' in inner.split('|')[0] and not inner.startswith('/'):
            # namespace link like [[作者:孔子|孔子]] or [[:w:...|...]]
            parts = inner.split('|', 1)
            return parts[1] if len(parts) > 1 else ''
        parts = inner.split('|', 1)
        if len(parts) == 2: return parts[1]
        target = parts[0].split('#')[-1]
        return target
    for _ in range(4):
        s = re.sub(r'\[\[([^\[\]]+)\]\]', link_repl, s)
    s = re.sub(r'\[\[([^\[\]]+)\]\]', '', s)
    # external links [url text]
    s = re.sub(r'\[https?://\S+\s+([^\]]+)\]', r'\1', s)
    s = re.sub(r'\[https?://\S+\]', '', s)
    # html
    s = re.sub(r'<br\s*/?>', '\n', s, flags=re.I)
    s = re.sub(r'</?(?:div|span|font|center|small|big|b|i|u|sup|sub|p|poem|onlyinclude|includeonly|noinclude|gallery|blockquote|ruby|rb|rt|rp|table|tr|td|th|ul|ol|li)[^>]*>', '', s, flags=re.I)
    s = re.sub(r'<[^>]+>', '', s)
    s = s.replace('__TOC__', '').replace("'''", '').replace("''", '')
    s = s.replace('{{', '').replace('}}', '')
    s = re.sub(r'(?m)^=+\s*(.*?)\s*=+$', r'\1', s)
    # remove category lines and file lines
    lines = []
    for ln in s.split('\n'):
        st = ln.strip()
        if not st: lines.append(''); continue
        if re.match(r'^(?:\[\[)?(?:Category|分類|分类):', st, re.I): continue
        if re.search(r'上一篇|下一篇|回目录|本作品在全世界都属于公有领域|此页面最后编辑', st): continue
        if re.fullmatch(r'-{2,}', st): continue
        st = re.sub(r'^[\*:#;]+\s*', '', st)
        st = re.sub(r'^[|!].*$', '', st)
        lines.append(st)
    s = '\n'.join(lines)
    s = re.sub(r'[ \t\u3000]+', ' ', s)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s.strip()

def split_sections(raw, fallback_title):
    raw = raw or ''
    # headings == x == or = x = or === x ===
    pat = re.compile(r'^([=]{1,4})\s*([^=\n]+?)\s*\1\s*$', re.M)
    ms = list(pat.finditer(raw))
    secs = []
    if ms:
        pre = raw[:ms[0].start()]
        # keep meaningful preface only if enough text
        if len(clean_wikitext(pre)) >= 30:
            secs.append((fallback_title, clean_wikitext(pre)))
        for i, m in enumerate(ms):
            title = clean_wikitext(m.group(2)).strip(' =')
            body = raw[m.end(): ms[i+1].start() if i+1 < len(ms) else len(raw)]
            txt = clean_wikitext(body)
            if txt: secs.append((title or fallback_title, txt))
    else:
        txt = clean_wikitext(raw)
        if txt: secs.append((fallback_title, txt))
    return secs

def join_sections(secs, source_note):
    # merge too-short fragments into one section and drop annotations/nav leftovers
    out = []
    for t, x in secs:
        x = re.sub(r'\n{2,}', '\n', x).strip()
        if len(x) < 2: continue
        if t in ('序', '自序', '小引', '後記', '后记', 'notes', '目錄', '目录'): continue
        out.append({'t': t.strip(), 'text': x})
    return out

def build():
    result = {}
    def add(book_id, title, secs, source='维基文库（公版古籍）'):
        result[book_id] = {'title': title, 'source': source, 'sections': join_sections(secs, source)}
        print(book_id, title, 'sections', len(result[book_id]['sections']), 'chars', sum(len(x['text']) for x in result[book_id]['sections']))

    # single-page books
    singles = [
        ('daodejing', '道德经', '老子 (匯校版)', '维基文库《老子（匯校版）》'),
        ('daxue', '大学', '禮記/大學', '维基文库《礼记·大学》'),
        ('zhongyong', '中庸', '禮記/中庸', '维基文库《礼记·中庸》'),
        ('sunzi', '孙子兵法', '孫子兵法', '维基文库《孙子兵法》'),
        ('hanlong', '撼龙经', '撼龍經', '维基文库《撼龙经》'),
        ('shennong', '神农本草经', '神農本草經', '维基文库《神农本草经》'),
        ('jinkui', '金匮要略', '金匱要略', '维基文库《金匮要略》'),
        ('nanjing', '难经', '難經', '维基文库《难经》'),
        ('shanghan', '伤寒论', '傷寒論', '维基文库《伤寒论（宋本）》'),
    ]
    for bid, title, page, src in singles:
        raw = api_raw(page)
        if not raw:
            print('MISS', bid, page); continue
        secs = split_sections(raw, title)
        add(bid, title, secs, src)

    # subpage collections
    collections = [
        ('lunyu', '论语', '論語', None, None),
        ('mengzi', '孟子', '孟子', None, None),
        ('zhuangzi', '庄子·内篇', '莊子', ['逍遙遊第一','齊物論第二','養生主第三','人間世第四','德充符第五','大宗師第六','應帝王第七','逍遥游第一','齐物论第二','养生主第三','人间世第四','德充符第五','大宗师第六','应帝王第七'], 7),
        ('zhouyi', '周易', '周易', None, 80),
        ('chuanxilu', '传习录', '傳習錄', ['卷上','卷中','卷下'], 3),
        ('zhaijing', '黄帝宅经', '宅經', ['卷上','卷下'], 2),
        ('wenbing', '温病条辨', '溫病條辨', None, 12),
    ]
    for bid, title, index, only, limit in collections:
        items = subpage_titles(index, only_display=only)
        if bid == 'lunyu': items = [x for x in items if '序说' not in x[1] and '序說' not in x[1] and '知道第' not in x[1]]
        items = [x for x in items if '全览' not in x[1] and x[1].strip() not in ('目录','目錄','全覽')]
        if limit: items = items[:limit]
        if not items:
            print('MISS', bid, index); continue
        titles = [t for t, _ in items]
        raws = api_batch(titles)
        secs = []
        for t, disp in items:
            raw = raws.get(t, '')
            if not raw:
                # try normalized title without prefix differences
                print('  no raw', bid, t)
                continue
            if bid == 'zhouyi':
                raw = raw.replace('-{干}-', '乾').replace('-{乾}-', '乾')
            disp_clean = '乾卦' if bid == 'zhouyi' and disp in ('干', '乾', '-{干}-') else clean_wikitext(disp)
            txt = clean_wikitext(raw)
            if txt: secs.append((disp_clean or disp, txt))
        add(bid, title, secs, '维基文库（公版古籍，多篇合订）')

    try:
        import zhconv
        conv = lambda s: zhconv.convert(s, 'zh-hans')
    except Exception:
        conv = lambda s: s
    for bid, obj in result.items():
        for sec in obj['sections']:
            if bid == 'zhouyi':
                sec['t'] = conv(sec['t'].replace('乾', '\u0001')).replace('\u0001', '乾')
                sec['text'] = conv(sec['text'].replace('乾', '\u0001')).replace('\u0001', '乾')
            else:
                sec['t'] = conv(sec['t'])
                sec['text'] = conv(sec['text'])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, separators=(',', ':'))
    print('TOTAL books', len(result), 'bytes', os.path.getsize(OUT))

if __name__ == '__main__':
    build()
