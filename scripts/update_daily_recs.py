# -*- coding: utf-8 -*-
"""每日同步书脉推荐书单：番茄小说阅读榜 / 豆瓣 Top250 / 当当畅销榜 / 抖音读书热门。

仅使用 Python 标准库，供 GitHub Actions 每天定时运行，也可以在本地手动执行：
    python scripts/update_daily_recs.py
输出：data/daily-recommendations.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"

# 抖音热榜里不一定每天都有图书话题，用公开报道/读书博主常推书组成“抖音读书热门池”，按日期轮换。
DOUYIN_POOL = [
    ("额尔古纳河右岸", "迟子建", "董宇辉等读书博主反复推荐；鄂温克民族百年迁徙与生死。"),
    ("长安的荔枝", "马伯庸", "影视热播带动原著翻红；小人物的职场与命运。"),
    ("活着", "余华", "短视频读书区常青树；普通人的苦难与韧性。"),
    ("被讨厌的勇气", "岸见一郎 / 古贺史健", "阿德勒心理学入门，短视频情绪成长类高频推荐。"),
    ("认知觉醒", "周岭", "个人成长与元认知，抖音读书博主常讲。"),
    ("纳瓦尔宝典", "埃里克·乔根森", "财富与幸福原则，知识博主高频引用。"),
    ("蛤蟆先生去看心理医生", "罗伯特·戴博德", "心理咨询入门故事，情绪话题常推。"),
    ("置身事内", "兰小欢", "理解地方政府与经济的通俗读本，财经博主常推。"),
    ("一句顶一万句", "刘震云", "中国式孤独与说话的艺术，文学博主常讲。"),
    ("明朝那些事儿", "当年明月", "历史普及经典，短视频历史区长期热门。"),
    ("小巷人家", "大米", "年代生活与家庭群像，影视化带动原著热销。"),
    ("我的母亲做保洁", "张小满", "素人写作与母亲叙事，2025—2026 年话题度很高。"),
    ("少年世界史", "押沙龙", "董宇辉直播间推荐，青少年世界史入门。"),
    ("暗夜星河：人物志", "王小窗", "抖音创作者出书代表，晚清到民国人物命运。"),
    ("重返狼群", "李微漪", "纪录片解读出圈后再度翻红的人与狼故事。"),
    ("亲爱的女儿", "阮梅", "母亲节热点短视频带动翻红，母女书信。"),
    ("泥潭", "张明朗", "作者获奖热点带动热销的当代小说。"),
    ("无限可能的身体", "张展晖", "直播间推荐的健身与身体管理书。"),
    ("曹德旺：心若菩提", "曹德旺", "企业家自传，商业博主常推荐。"),
    ("人类简史", "尤瓦尔·赫拉利", "大数据与知识区常推的宏观历史读本。"),
    ("思考，快与慢", "丹尼尔·卡尼曼", "行为经济学与认知偏差经典。"),
    ("原则", "瑞·达利欧", "工作与人生原则，商业成长类常推。"),
    ("平凡的世界", "路遥", "短视频文学区经久不衰的奋斗叙事。"),
    ("苏东坡传", "林语堂", "人物传记类常见推荐，讲逆境中的松弛感。"),
]


def http_get(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def decode(raw: bytes) -> str:
    for enc in ("utf-8", "gb18030", "gbk"):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "replace")


def clean_text(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", s or "")
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def norm_title(s: str) -> str:
    return re.sub(r"[\s《》〈〉“”\"'‘’·:：!！?？,，.。()（）\[\]【】\-—_]", "", s or "").lower()


def fetch_fanqie(limit_per_gender: int = 10):
    items = []
    for rank_code, label in (("read_male", "男频阅读榜"), ("read_female", "女频阅读榜")):
        url = ("https://data.wordflower.cn/api/export?platform=fanqie&rankCode=" + rank_code +
               "&type=rankings&format=json")
        data = json.loads(decode(http_get(url)))
        groups = data.get("groups") or []
        if not groups:
            continue
        for it in (groups[0].get("items") or [])[:limit_per_gender]:
            title = (it.get("title") or "").strip()
            if not title:
                continue
            m = {}
            for x in it.get("metrics") or []:
                if x.get("code"):
                    m[x["code"]] = x.get("displayText") or x.get("value")
            category = it.get("category") or "番茄小说"
            heat = m.get("readers_14day") or m.get("readers_daily") or ""
            reason = f"{label}第 {it.get('rank', '?')} 名 · {category}"
            if heat:
                reason += f" · 14天在读 {heat}"
            desc = re.sub(r"\s+", " ", (it.get("synopsis") or "")).strip()[:140]
            items.append({
                "id": "fq-" + str(it.get("work", {}).get("externalId") or norm_title(title)),
                "title": title,
                "author": it.get("authorOrCreator") or "",
                "source": "fanqie",
                "sourceName": "番茄小说",
                "category": category,
                "reason": reason,
                "heat": str(heat or ""),
                "desc": desc,
                "url": "https://fanqienovel.com/search/" + urllib.parse.quote(title),
                "tags": it.get("tags") or [],
            })
    return items


def fetch_douban(limit: int = 12):
    html_text = decode(http_get("https://book.douban.com/top250?start=0"))
    blocks = re.split(r'<div class="pl2">', html_text)[1:]
    items = []
    for i, b in enumerate(blocks[:limit]):
        m = re.search(r'<a\s+href="([^"]+)"[^>]*?title="([^"]*)"', b, re.S)
        if not m:
            m = re.search(r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
            if not m:
                continue
            url, title = m.group(1), clean_text(m.group(2))
        else:
            url, title = m.group(1), clean_text(m.group(2))
        if not title:
            continue
        p = re.search(r'<p class="pl">(.*?)</p>', b, re.S)
        meta = clean_text(p.group(1)) if p else ""
        author = meta.split("/")[0].strip() if meta else ""
        rating = re.search(r'<span class="rating_nums">\s*([\d.]+)\s*</span>', b, re.S)
        score = rating.group(1) if rating else ""
        reason = f"豆瓣读书 Top250 第 {i + 1} 名" + (f" · 评分 {score}" if score else "")
        items.append({
            "id": "db-" + re.sub(r"\D", "", url)[-12:],
            "title": title,
            "author": author,
            "source": "douban",
            "sourceName": "豆瓣",
            "category": "豆瓣 Top250",
            "reason": reason,
            "heat": score,
            "desc": meta[:100],
            "url": url,
            "tags": [],
        })
    return items


def fetch_dangdang(limit: int = 12):
    html_text = decode(http_get("http://bang.dangdang.com/books/bestsellers/01.00.00.00.00.00-recent7-0-0-1-1"))
    m = re.search(r'<ul class="bang_list clearfix[^"]*">(.*?)</ul>', html_text, re.S)
    if not m:
        return []
    items = []
    for block in re.findall(r"<li>(.*?)</li>", m.group(1), re.S):
        if len(items) >= limit:
            break
        nm = re.search(r'<div class="name"><a[^>]*href="([^"]+)"[^>]*title="([^"]+)"', block, re.S)
        if not nm:
            continue
        url, title = nm.group(1), clean_text(nm.group(2))
        title = re.sub(r"\s*(石明推荐|当当自营|正版包邮|正版现货|当当专享).*$", "", title).strip()
        if len(title) > 26:
            short = re.sub(r"[（(][^）)]*[）)]", "", title).strip()
            if len(short) >= 4:
                title = short
            if len(title) > 34:
                title = title[:34] + "…"
        rank_m = re.search(r'<div class="list_num[^"]*">\s*([\d.]+)', block)
        rank = int(float(rank_m.group(1))) if rank_m else len(items) + 1
        pub = re.search(r'<div class="publisher_info">(.*?)</div>', block, re.S)
        author = clean_text(pub.group(1)) if pub else ""
        comment = re.search(r'<a[^>]*>(\d+条评论)</a>', block)
        reason = f"当当图书近7日畅销榜第 {rank} 名" + (f" · {comment.group(1)}" if comment else "")
        items.append({
            "id": "dd-" + re.sub(r"\D", "", url)[-12:],
            "title": title,
            "author": author,
            "source": "dangdang",
            "sourceName": "当当",
            "category": "畅销榜",
            "reason": reason,
            "heat": "",
            "desc": "",
            "url": url.replace("http://", "https://", 1),
            "tags": [],
        })
    return items


def fetch_douyin(limit: int = 10):
    found = []
    try:
        data = json.loads(decode(http_get("https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/", timeout=10)))
        words = data.get("word_list") or []
        book_re = re.compile(r"书|读|小说|文学|诗|作者|传记|历史|心理|哲学|成长|思维|经典")
        for i, w in enumerate(words):
            word = str(w.get("word") or "").strip()
            if not word or not book_re.search(word):
                continue
            # 热榜词条不一定就是书名，用“话题词”展示，避免虚构书名
            found.append({
                "id": "dy-hot-" + str(i),
                "title": word,
                "author": "",
                "source": "douyin",
                "sourceName": "抖音",
                "category": "抖音热榜话题",
                "reason": f"抖音热榜第 {i + 1} 位 · 热度 {round((w.get('hot_value') or 0) / 10000)} 万",
                "heat": "",
                "desc": "来自抖音公开热榜中的读书/文化相关话题，可点开搜索相关书籍。",
                "url": "https://www.douyin.com/search/" + urllib.parse.quote(word) + "?type=general",
                "tags": ["热榜话题"],
                "edited": False,
            })
    except Exception as e:
        print("douyin hot fail:", e, file=sys.stderr)

    pool = list(DOUYIN_POOL)
    # 按日期轮换，保证每天展示不同的一批；热榜里已有的书名先去重
    day = dt.date.today().toordinal()
    offset = day % len(pool)
    rotated = pool[offset:] + pool[:offset]
    have = {norm_title(x["title"]) for x in found}
    for i, (title, author, reason) in enumerate(rotated):
        if len(found) >= limit:
            break
        if norm_title(title) in have:
            continue
        have.add(norm_title(title))
        found.append({
            "id": "dy-pool-" + norm_title(title)[:20],
            "title": title,
            "author": author,
            "source": "douyin",
            "sourceName": "抖音",
            "category": "抖音读书热门",
            "reason": "抖音读书热门池 · 每日轮换：" + reason,
            "heat": "",
            "desc": reason,
            "url": "https://www.douyin.com/search/" + urllib.parse.quote(title + " 书") + "?type=general",
            "tags": ["每日轮换"],
            "edited": False,
        })
    return found[:limit]


def load_existing_edited(path: str):
    if not path or not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        out = []
        for s in data.get("sources") or []:
            for it in s.get("items") or []:
                if it.get("edited"):
                    it = dict(it)
                    it["source"] = s.get("id") or it.get("source") or "douyin"
                    it["sourceName"] = s.get("name") or it.get("sourceName") or "我的推荐"
                    out.append(it)
        return out
    except Exception:
        return []


def merge_edited(sources, edited, per_source_cap: int = 24):
    if not edited:
        return sources
    by_id = {s["id"]: s for s in sources}
    for it in edited:
        sid = it.get("source") or "douyin"
        if sid not in by_id:
            s = {"id": sid, "name": it.get("sourceName") or "我的推荐", "sub": "手机编辑/已同步", "items": []}
            sources.append(s)
            by_id[sid] = s
        s = by_id[sid]
        have = {norm_title(x.get("title", "")) for x in s["items"]}
        if norm_title(it.get("title", "")) not in have:
            it = dict(it)
            it["edited"] = True
            s["items"].insert(0, it)
        s["items"] = s["items"][:per_source_cap]
    return sources


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/daily-recommendations.json")
    args = ap.parse_args()
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    sources = []

    def run(name, sub, fn):
        try:
            items = fn()
            if items:
                sources.append({"id": name, "name": name, "sub": sub, "items": items})
                print(f"{name}: {len(items)} items")
            else:
                print(f"{name}: empty", file=sys.stderr)
        except Exception as e:
            print(f"{name} failed: {e}", file=sys.stderr)

    dy = fetch_douyin()
    if dy:
        sources.append({"id": "douyin", "name": "抖音", "sub": "抖音读书热门 · 每日轮换", "items": dy})
    run("fanqie", "番茄小说阅读榜（男频+女频）", fetch_fanqie)
    run("douban", "豆瓣读书 Top250", fetch_douban)
    run("dangdang", "当当图书近7日畅销榜", fetch_dangdang)
    for s in sources:
        if s["id"] == "fanqie":
            s["name"] = "番茄小说"
        elif s["id"] == "douban":
            s["name"] = "豆瓣"
        elif s["id"] == "dangdang":
            s["name"] = "当当"

    # 保留手机编辑并发布到云端的条目
    edited = load_existing_edited(args.out)
    sources = merge_edited(sources, edited)
    feed = {
        "updatedAt": today.isoformat(timespec="seconds"),
        "date": today.strftime("%Y-%m-%d"),
        "sources": sources,
        "notes": "数据来自公开榜单/话题（番茄小说阅读榜、豆瓣读书 Top250、当当近7日畅销榜、抖音热榜与读书热门池），仅供发现好书；可在书脉内点「编辑」调整并发布到 GitHub。",
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(feed, f, ensure_ascii=False, indent=2)
    print("wrote", args.out, "sources:", [(s["id"], len(s["items"])) for s in sources])


if __name__ == "__main__":
    main()