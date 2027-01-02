# -*- coding: utf-8 -*-
"""Append more public-domain classics (诗经/史记/葬书/黄帝内经/本草纲目选卷) to data/public-texts.json."""
import os, sys, json, re, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch_public_texts as f

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'public-texts.json')
try:
    from zhconv import convert as _conv
    conv = lambda s: _conv(s, 'zh-hans')
except Exception:
    conv = lambda s: s

def add_book(result, bid, title, secs, source):
    clean = []
    for t, txt in secs:
        t2 = conv(str(t or '').strip()) or t
        x2 = conv(str(txt or '').strip())
        if x2 and len(x2) >= 8:
            clean.append({'t': t2, 'text': x2})
    result[bid] = {'title': title, 'source': source, 'sections': clean}
    print(bid, title, len(clean), sum(len(s['text']) for s in clean), flush=True)

def main():
    result = json.load(open(OUT, encoding='utf-8'))
    # 1) 诗经选读
    if 'shijing' not in result:
        raw = f.api_raw('詩經')
        links = dict((disp.strip(), target.strip()) for target, disp in re.findall(r'\[\[/([^\]|#]+)(?:\|([^\]]+))?\]\]', raw))
        wanted = ['關雎','桃夭','靜女','氓','木瓜','黍離','君子于役','伐檀','碩鼠','無衣','蒹葭','采薇','鹿鳴','文王','清廟']
        secs = []
        for name in wanted:
            # handle duplicate 無衣（唐風/秦風）
            t = links.get(name)
            if not t:
                continue
            page = '詩經/' + t
            body = f.api_raw(page)
            txt = f.clean_wikitext(body)
            if txt:
                secs.append((name, txt))
            time.sleep(1.2)
        # 秦风无衣 separately if needed
        try:
            body = f.api_raw('詩經/無衣 (秦風)')
            txt = f.clean_wikitext(body)
            if txt and all(s[0] != '無衣（秦風）' for s in secs):
                secs.append(('無衣（秦風）', txt))
        except Exception:
            pass
        add_book(result, 'shijing', '诗经·选读', secs, '维基文库《诗经》（公版古籍，选读 15 首）')
    # 2) 史记选读
    if 'shiji' not in result:
        picks = [('卷007','项羽本纪'),('卷008','高祖本纪'),('卷047','孔子世家'),('卷055','留侯世家'),('卷063','老子韩非列传'),('卷081','廉颇蔺相如列传'),('卷084','屈原贾生列传'),('卷086','刺客列传'),('卷092','淮阴侯列传'),('卷130','太史公自序')]
        secs = []
        for num, name in picks:
            body = f.api_raw('史記 (維基文庫點校本)/' + num)
            txt = f.clean_wikitext(body)
            if txt:
                secs.append((name + '（' + num + '）', txt))
            time.sleep(1.2)
        add_book(result, 'shiji', '史记·选读', secs, '维基文库《史记（点校本）》（公版古籍，选读 10 篇）')
    # 3) 葬书
    if 'zangshu' not in result:
        secs = []
        for disp, page in [('内篇','葬書/內篇'),('外篇','葬書/外篇'),('杂篇','葬書/雜篇')]:
            body = f.api_raw(page)
            txt = f.clean_wikitext(body)
            if txt:
                secs.append((disp, txt))
            time.sleep(1.2)
        add_book(result, 'zangshu', '葬书', secs, '维基文库《葬书》（公版古籍，内篇/外篇/杂篇）')
    # 4) 黄帝内经（素问前 8 卷 + 灵枢前 2 卷）
    if not result.get('huangdi', {}).get('sections'):
        secs = []
        vol_names = {
            '素問第一卷':'素问·卷一（上古天真论、四气调神大论、生气通天论、金匮真言论）',
            '素問第二卷':'素问·卷二（阴阳应象大论、阴阳离合论、阴阳别论）',
            '素問第三卷':'素问·卷三（灵兰秘典论、六节藏象论、五藏生成、五藏别论）',
            '素問第四卷':'素问·卷四（异法方宜论、移精变气论、汤液醪醴论、玉版论要、诊要经终论）',
            '素問第五卷':'素问·卷五（脉要精微论、平人气象论）',
            '素問第六卷':'素问·卷六（玉机真藏论、三部九候论）',
            '素問第七卷':'素问·卷七（经脉别论、藏气法时论、宣明五气、血气形志）',
            '素問第八卷':'素问·卷八（宝命全形论、八正神明论、离合真邪论、通评虚实论、太阴阳明论、阳明脉解）',
            '靈樞第一卷':'灵枢·卷一（九针十二原、本输、小针解、邪气藏府病形）',
            '靈樞第二卷':'灵枢·卷二（根结、寿夭刚柔、官针、本神、终始）',
        }
        for page, name in vol_names.items():
            body = f.api_raw('黃帝內經/' + page)
            txt = f.clean_wikitext(body)
            if txt:
                secs.append((name, txt))
            time.sleep(1.2)
        add_book(result, 'huangdi', '黄帝内经', secs, '维基文库《黄帝内经》（公版古籍，素问卷一至卷八 + 灵枢卷一至卷二）')
    # 5) 本草纲目选卷
    if 'bencao' not in result:
        picks = [('序例上','序例上'),('草之一','草部·一'),('草之二','草部·二'),('草之三','草部·三'),('果之一','果部·一'),('木之一','木部·一')]
        secs = []
        for sub, name in picks:
            body = f.api_raw('本草綱目 (維基文庫點校本)/' + sub)
            txt = f.clean_wikitext(body)
            if txt:
                secs.append((name, txt))
            time.sleep(1.2)
        add_book(result, 'bencao', '本草纲目', secs, '维基文库《本草纲目（点校本）》（公版古籍，序例与草/果/木部选卷）')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fp:
        json.dump(result, fp, ensure_ascii=False, separators=(',', ':'))
    print('TOTAL', len(result), 'bytes', os.path.getsize(OUT), 'keys', list(result.keys()))

if __name__ == '__main__':
    main()
