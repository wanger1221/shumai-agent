# -*- coding: utf-8 -*-
"""每日同步书脉「每日好书推荐」：编辑精选 / 抖音读书热门 / 豆瓣 Top250 / 当当文学榜。

只收经典、通识与口碑好书，不收番茄小说等网文爽文榜单。
仅使用 Python 标准库，供 GitHub Actions 每天定时运行，也可以本地手动执行：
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

# 编辑精选好书池：只选公认经典 / 口碑好书，按日期轮换；书名与书脉内置书库一致的可直接加入书架精读。
CURATED_BOOKS = [
    ("活着", "余华", "中国当代文学", "普通人的苦难与韧性，余华代表作。"),
    ("百年孤独", "加西亚·马尔克斯", "世界文学", "魔幻现实主义经典，布恩迪亚家族七代人的孤独。"),
    ("红楼梦", "曹雪芹", "中国古典文学", "中国古典小说巅峰，一部封建家族的兴衰史。"),
    ("我与地坛", "史铁生", "中国当代散文", "在残缺与苦难中重新思考生命意义。"),
    ("围城", "钱锺书", "中国现代文学", "婚姻与人生的围城，机锋与幽默并存。"),
    ("平凡的世界", "路遥", "中国当代文学", "普通人在时代变迁中的奋斗与尊严。"),
    ("白鹿原", "陈忠实", "中国当代文学", "渭河平原五十年变迁的厚重史诗。"),
    ("三体", "刘慈欣", "科幻经典", "中国科幻里程碑，宇宙尺度的文明想象。"),
    ("我们仨", "杨绛", "散文回忆", "一家三口相守相助的温情回忆。"),
    ("目送", "龙应台", "散文", "关于父母子女与离别的生命笔记。"),
    ("万历十五年", "黄仁宇", "历史", "从一个平常年份看明代制度与人物命运。"),
    ("国史大纲", "钱穆", "历史", "带着温情与敬意的中国通史经典。"),
    ("美的历程", "李泽厚", "美学", "一条简明的中国审美与艺术史脉络。"),
    ("乡土中国", "费孝通", "社会学", "理解中国基层社会的经典概念：差序格局。"),
    ("人类简史", "尤瓦尔·赫拉利", "历史", "从认知革命到现代社会的宏观历史叙事。"),
    ("圆圈正义", "罗翔", "法律与公共思考", "在现实中追问公平、正义与人的尊严。"),
    ("思考，快与慢", "丹尼尔·卡尼曼", "心理学", "认识直觉与理性两套思维系统。"),
    ("原则", "瑞·达利欧", "成长思维", "把人生和工作中的经验转化为可复用原则。"),
    ("原子习惯", "詹姆斯·克利尔", "自我管理", "微小习惯如何带来长期复利。"),
    ("反脆弱", "纳西姆·塔勒布", "思维", "从不确定性中受益的思维方式。"),
    ("论语", "孔子及弟子", "传统经典", "儒家思想的原点，附历代注疏。"),
    ("道德经", "老子", "传统经典", "五千言里的自然、无为与处世智慧。"),
    ("庄子·内篇", "庄周", "传统经典", "逍遥、齐物与自由的哲学想象。"),
    ("史记·选读", "司马迁", "传统经典", "史家之绝唱，纪传体历史文学典范。"),
    ("额尔古纳河右岸", "迟子建", "中国当代文学", "鄂温克民族百年迁徙与生死，茅盾文学奖作品。"),
    ("悉达多", "赫尔曼·黑塞", "世界文学", "一个人寻求自我觉醒的一生。"),
    ("月亮与六便士", "毛姆", "世界文学", "在世俗生活与理想之间抬头看月亮。"),
    ("局外人", "加缪", "世界文学", "关于荒诞与真实存在的经典小说。"),
    ("杀死一只知更鸟", "哈珀·李", "世界文学", "关于偏见、勇气与教养的成长故事。"),
    ("1984", "乔治·奥威尔", "世界文学", "反乌托邦文学经典。"),
    ("动物农场", "乔治·奥威尔", "世界文学", "用寓言审视权力与群体。"),
    ("置身事内", "兰小欢", "社科经济", "理解地方政府与中国经济的通俗读本。"),
    ("被讨厌的勇气", "岸见一郎 / 古贺史健", "心理成长", "阿德勒心理学的对话体入门。"),
    ("蛤蟆先生去看心理医生", "罗伯特·戴博德", "心理成长", "用故事讲清心理咨询与自我成长。"),
    ("长安的荔枝", "马伯庸", "历史小说", "小人物在宏大任务里的职场与命运。"),
    ("明朝那些事儿", "当年明月", "历史", "轻松好读的明代历史普及经典。"),
    ("枪炮、病菌与钢铁", "贾雷德·戴蒙德", "社科历史", "从地理与环境解释人类社会的差异。"),
    ("苏东坡传", "林语堂", "人物传记", "看苏东坡如何在逆境中保持旷达。"),
    ("昨日的世界", "斯蒂芬·茨威格", "回忆录", "一个欧洲知识分子对旧世界的追忆。"),
    ("沉默的大多数", "王小波", "中国当代杂文", "独立思考与常识的杂文经典。"),
]

# 抖音热榜里不一定每天都有图书话题，用公开报道/读书博主常推的经典好书组成“抖音读书热门池”，按日期轮换。
DOUYIN_POOL = [
    ("活着", "余华", "短视频读书区常青树；普通人的苦难与韧性。"),
    ("长安的荔枝", "马伯庸", "影视热播带动原著翻红；小人物的职场与命运。"),
    ("额尔古纳河右岸", "迟子建", "董宇辉等读书博主反复推荐；鄂温克民族百年迁徙与生死。"),
    ("被讨厌的勇气", "岸见一郎 / 古贺史健", "阿德勒心理学入门，短视频情绪成长类高频推荐。"),
    ("认知觉醒", "周岭", "个人成长与元认知，抖音读书博主常讲。"),
    ("纳瓦尔宝典", "埃里克·乔根森", "财富与幸福原则，知识博主高频引用。"),
    ("蛤蟆先生去看心理医生", "罗伯特·戴博德", "心理咨询入门故事，情绪话题常推。"),
    ("置身事内", "兰小欢", "理解地方政府与经济的通俗读本，财经博主常推。"),
    ("一句顶一万句", "刘震云", "中国式孤独与说话的艺术，文学博主常讲。"),
    ("明朝那些事儿", "当年明月", "历史普及经典，短视频历史区长期热门。"),
    ("我的母亲做保洁", "张小满", "素人写作与母亲叙事，近两年话题度很高。"),
    ("少年世界史", "押沙龙", "董宇辉直播间推荐，青少年世界史入门。"),
    ("暗夜星河：人物志", "王小窗", "抖音创作者出书代表，晚清到民国人物命运。"),
    ("重返狼群", "李微漪", "纪录片解读出圈后再度翻红的人与狼故事。"),
    ("苏东坡传", "林语堂", "人物传记类常见推荐，讲逆境中的松弛感。"),
    ("人类简史", "尤瓦尔·赫拉利", "知识区常推的宏观历史读本。"),
    ("思考，快与慢", "丹尼尔·卡尼曼", "行为经济学与认知偏差经典。"),
    ("原则", "瑞·达利欧", "工作与人生原则，商业成长类常推。"),
    ("平凡的世界", "路遥", "短视频文学区经久不衰的奋斗叙事。"),
    ("月亮与六便士", "毛姆", "理想与现实话题的常推经典。"),
    ("悉达多", "赫尔曼·黑塞", "自我探索主题的短片热门书。"),
    ("小王子", "安托万·德·圣-埃克苏佩里", "成人童话经典，短视频金句高频出处。"),
    ("围城", "钱锺书", "婚姻与人生话题的文学常青树。"),
    ("我与地坛", "史铁生", "生命与亲情主题，短视频朗读常客。"),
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


def search_url(title: str) -> str:
    return "https://book.douban.com/subject_search?search_text=" + urllib.parse.quote(title)


def fetch_curated(limit: int = 12):
    day = dt.date.today().toordinal()
    off = day % len(CURATED_BOOKS)
    picked = (CURATED_BOOKS[off:] + CURATED_BOOKS[:off])[:limit]
    items = []
    for i, (title, author, cat, blurb) in enumerate(picked):
        items.append({
            "id": "cur-" + norm_title(title)[:18],
            "title": title,
            "author": author,
            "source": "curated",
            "sourceName": "好书推荐",
            "category": cat,
            "reason": f"好书推荐 · {cat} · 编辑精选",
            "heat": "",
            "desc": blurb,
            "url": search_url(title),
            "tags": ["好书推荐"],
        })
    return items


def fetch_douyin(limit: int = 10):
    found = []
    # 只有热榜里出现明确图书/读书话题时才采用，避免把无关社会热词当成书
    try:
        data = json.loads(decode(http_get("https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/", timeout=8)))
        words = data.get("word_list") or []
        book_re = re.compile(r"读书|好书|书单|读完|这本书|一本书|读一本")
        pool_titles = {norm_title(x[0]) for x in DOUYIN_POOL} | {norm_title(x[0]) for x in CURATED_BOOKS}
        for i, w in enumerate(words):
            word = str(w.get("word") or "").strip()
            if not word:
                continue
            if book_re.search(word) or norm_title(word) in pool_titles:
                found.append({
                    "id": "dy-hot-" + str(i),
                    "title": word,
                    "author": "",
                    "source": "douyin",
                    "sourceName": "抖音",
                    "category": "抖音读书话题",
                    "reason": f"抖音热榜第 {i + 1} 位 · 热度 {round((w.get('hot_value') or 0) / 10000)} 万",
                    "heat": "",
                    "desc": "来自抖音公开热榜中的读书/好书相关话题，可点开搜索相关书籍。",
                    "url": "https://www.douyin.com/search/" + urllib.parse.quote(word + " 读书") + "?type=general",
                    "tags": ["热榜话题"],
                    "edited": False,
                })
    except Exception as e:
        print("douyin hot fail:", e, file=sys.stderr)

    pool = list(DOUYIN_POOL)
    day = dt.date.today().toordinal()
    off = day % len(pool)
    rotated = pool[off:] + pool[:off]
    have = {norm_title(x["title"]) for x in found}
    for title, author, reason in rotated:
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
            "url": "https://www.douyin.com/search/" + urllib.parse.quote(title + " 读书") + "?type=general",
            "tags": ["每日轮换"],
            "edited": False,
        })
    return found[:limit]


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
    # 当当「文学」近7日畅销榜，避免少儿/教辅/成功学
    url = "http://bang.dangdang.com/books/bestsellers/01.03.00.00.00.00-recent7-0-0-1-1"
    html_text = decode(http_get(url))
    m = re.search(r'<ul class="bang_list clearfix[^"]*">(.*?)</ul>', html_text, re.S)
    if not m:
        return []
    skip_re = re.compile(r"教材|教辅|试卷|真题|字帖|绘本|儿童|小学生|幼儿园|中考|高考|四级|六级|注会|公考|刷题|同步练习|年级|上册|下册|课外阅读|名著书目|全本|无删减|原著|青少年|学生版|十日终焉|重生|穿越|网游")
    items = []
    for block in re.findall(r"<li>(.*?)</li>", m.group(1), re.S):
        if len(items) >= limit:
            break
        nm = re.search(r'<div class="name"><a[^>]*href="([^"]+)"[^>]*title="([^"]+)"', block, re.S)
        if not nm:
            continue
        url, title = nm.group(1), clean_text(nm.group(2))
        if skip_re.search(title):
            continue
        title = re.sub(r"\s*(石明推荐|当当自营|正版包邮|正版现货|当当专享|人民日报推荐).*$", "", title).strip()
        # 去掉书名后的营销括号（如「（余华代表作，精装，…）」）
        if "（" in title or "(" in title:
            short = re.sub(r"[（(][^）)]*[）)]", "", title).strip()
            if len(short) >= 2:
                title = short
        title = re.sub(r"^(毛不易推荐书单|人民日报推荐书单|董宇辉推荐书单|[^\s]{1,6}推荐书单)\s*", "", title).strip()
        title = re.sub(r"\s*(精装|平装|套装|全\d+册|典藏版|纪念版|毛不易推荐书单|.+推荐书单).*$", "", title).strip()
        title = re.sub(r"\s+.*(推荐|书单|获奖|作品全集|茅盾文学奖).*$", "", title).strip()
        if len(title) < 2:
            continue
        if len(title) > 34:
            title = title[:34] + "…"
        rank_m = re.search(r'<div class="list_num[^"]*">\s*([\d.]+)', block)
        rank = int(float(rank_m.group(1))) if rank_m else len(items) + 1
        pub = re.search(r'<div class="publisher_info">(.*?)</div>', block, re.S)
        author = clean_text(pub.group(1)) if pub else ""
        comment = re.search(r'<a[^>]*>(\d+条评论)</a>', block)
        reason = f"当当文学榜近7日第 {rank} 名" + (f" · {comment.group(1)}" if comment else "")
        items.append({
            "id": "dd-" + re.sub(r"\D", "", url)[-12:],
            "title": title,
            "author": author,
            "source": "dangdang",
            "sourceName": "当当文学榜",
            "category": "文学畅销",
            "reason": reason,
            "heat": "",
            "desc": "",
            "url": url.replace("http://", "https://", 1),
            "tags": [],
        })
    return items


def load_existing_edited(path: str):
    if not path or not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        out = []
        for s in data.get("sources") or []:
            if s.get("id") == "fanqie":
                continue
            for it in s.get("items") or []:
                if it.get("edited"):
                    it = dict(it)
                    it["source"] = s.get("id") or it.get("source") or "curated"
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
        sid = it.get("source") or "curated"
        if sid == "fanqie":
            sid = "curated"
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

    def add(sid, name, sub, fn):
        try:
            items = fn()
            if items:
                sources.append({"id": sid, "name": name, "sub": sub, "items": items})
                print(f"{sid}: {len(items)} items")
            else:
                print(f"{sid}: empty", file=sys.stderr)
        except Exception as e:
            print(f"{sid} failed: {e}", file=sys.stderr)

    add("curated", "好书推荐", "经典好书 · 每日精选（编辑整理）", fetch_curated)
    add("douyin", "抖音读书", "抖音读书热门 · 每日轮换", fetch_douyin)
    add("douban", "豆瓣", "豆瓣读书 Top250", fetch_douban)
    add("dangdang", "当当文学榜", "当当文学近7日畅销榜", fetch_dangdang)

    edited = load_existing_edited(args.out)
    sources = merge_edited(sources, edited)
    feed = {
        "updatedAt": today.isoformat(timespec="seconds"),
        "date": today.strftime("%Y-%m-%d"),
        "sources": sources,
        "notes": "只推荐经典、通识与口碑好书（不再收录番茄小说等网文爽文榜）。来源：编辑精选、抖音读书热门、豆瓣 Top250、当当文学榜；仅供发现好书，可在书脉里勾选后加入书库，也可点「编辑」调整并发布到 GitHub。",
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(feed, f, ensure_ascii=False, indent=2)
    print("wrote", args.out, "sources:", [(s["id"], len(s["items"])) for s in sources])


if __name__ == "__main__":
    main()