import re, html, datetime as dt, urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

G = "https://news.google.com/rss/search?hl=en-US&gl=US&ceid=US:en&q="

FEEDS = {
  "mn": [("MONTSAME", G + "site:montsame.mn/en+when:2d"),
         ("Google News", G + "Mongolia+when:1d")],
  "cn": [("SCMP", "https://www.scmp.com/rss/4/feed"),
         ("Google News", G + "China+economy+when:1d")],
  "ai": [("Fireship", "https://www.youtube.com/feeds/videos.xml?channel_id=UCsBjURrPoezykLs9EqgamOA"),
         ("Bloomberg", "https://www.bloomberg.com/feeds/technology/news.rss"),
         ("TechCrunch", "https://techcrunch.com/category/artificial-intelligence/feed/")],
  "biz": [("TechCrunch Startups", "https://techcrunch.com/category/startups/feed/"),
          ("Bloomberg", "https://www.bloomberg.com/feeds/business/news.rss")],
}
TITLES = {"mn": "Mongolia", "cn": "China", "ai": "AI & Tech", "biz": "New Business Opportunities"}

USE_CASES = [
  "Paste a long report into an AI chat and ask for 5 key points and 3 risks.",
  "Ask AI to turn your rough notes into a polite email.",
  "Practise a Chinese conversation with AI at HSK4 level and ask it to correct you.",
  "Ask AI to list 10 customer complaints a business idea could solve.",
  "Ask AI to compare two options in a table before you decide.",
  "Ask AI to plan your week from a messy to-do list.",
  "Ask AI to act as a sceptical investor and question your idea.",
]

PHRASES = [
  ("我最近对人工智能很感兴趣。", "Wǒ zuìjìn duì réngōng zhìnéng hěn gǎn xìngqù.", "I've been very interested in AI lately."),
  ("这是一个很好的机会。", "Zhè shì yí ge hěn hǎo de jīhuì.", "This is a great opportunity."),
  ("你对这件事有什么看法？", "Nǐ duì zhè jiàn shì yǒu shénme kànfǎ?", "What's your view on this?"),
  ("经济发展得越来越快。", "Jīngjì fāzhǎn de yuèláiyuè kuài.", "The economy is developing faster and faster."),
  ("虽然很难，但是我不想放弃。", "Suīrán hěn nán, dànshì wǒ bù xiǎng fàngqì.", "Although it's hard, I don't want to give up."),
  ("只要努力，就会进步。", "Zhǐyào nǔlì, jiù huì jìnbù.", "As long as you work hard, you'll improve."),
  ("我们应该先做一个计划。", "Wǒmen yīnggāi xiān zuò yí ge jìhuà.", "We should make a plan first."),
  ("这个产品的质量不错。", "Zhège chǎnpǐn de zhìliàng búcuò.", "This product's quality is good."),
  ("请你再解释一下。", "Qǐng nǐ zài jiěshì yíxià.", "Please explain it once more."),
  ("价格能不能便宜一点儿？", "Jiàgé néng bu néng piányi yìdiǎnr?", "Could the price be a bit lower?"),
]

QUOTES = [
  ("千里之行，始于足下", "Qiān lǐ zhī xíng, shǐ yú zú xià", "A long journey starts with one step. (Laozi)"),
  ("学而不思则罔，思而不学则殆", "Xué ér bù sī zé wǎng, sī ér bù xué zé dài", "Study without thought confuses; thought without study is risky. (Confucius)"),
  ("知己知彼，百战不殆", "Zhī jǐ zhī bǐ, bǎi zhàn bú dài", "Know yourself and your rival to stay out of danger. (Sunzi)"),
  ("三人行，必有我师焉", "Sān rén xíng, bì yǒu wǒ shī yān", "Among any three people, one can teach me. (Confucius)"),
  ("有志者事竟成", "Yǒu zhì zhě shì jìng chéng", "Where there is a will, there is a way. (Proverb)"),
]

now = dt.datetime.now(ZoneInfo("Asia/Ulaanbaatar"))

def local(tag):
    return tag.split("}")[-1]

def read_feed(name, url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
    stories = []
    for item in root.iter():
        if local(item.tag) not in ("item", "entry"):
            continue
        f = {}
        for child in item:
            key = local(child.tag)
            if key == "link" and child.get("href"):
                f["link"] = child.get("href")
            else:
                f[key] = (child.text or "").strip()
        date = f.get("pubDate") or f.get("published")
        try:
            try:
                when = parsedate_to_datetime(date)
            except ValueError:
                when = dt.datetime.fromisoformat(date.replace("Z", "+00:00"))
            if (now - when).days > 3:
                continue
        except Exception:
            pass
        title, link = f.get("title", ""), f.get("link", "")
        if not title or not link.startswith("http"):
            continue
        preview = ""
        if "news.google" not in url:
            preview = html.unescape(re.sub("<[^>]+>", "", f.get("description", "")))[:140]
        stories.append((title, link, name, preview))
    return stories

def card(title, text, link=""):
    inner = f"<b>{html.escape(title)}</b><span>{html.escape(text)}</span>"
    if link:
        return f'<a class="card" style="display:block;color:inherit;text-decoration:none" href="{html.escape(link)}">{inner}</a>'
    return f'<div class="card">{inner}</div>'

def fill(page, key, content):
    pattern = rf'(<section id="{key}"[^>]*>).*?(</section>)'
    return re.sub(pattern, lambda m: m[1] + content + m[2], page, flags=re.S)

FEEDS["biz"] = [
  ("Google News", G + "AI+startup+launches+when:2d"),
  ("TechCrunch", "https://techcrunch.com/category/startups/feed/"),
  ("Google News", G + "AI+small+business+opportunity+when:3d"),
]
BLOCK = r"betting|gambl|casino|sportsbook|wager|lotter|prediction market|polymarket|kalshi"
AI_WORDS = r"\bAI\b|A\.I\.|artificial intelligence|chatbot|generative"
BIZ_URLS = [url for name, url in FEEDS["biz"]]
original_read_feed = read_feed

def read_feed(name, url):
    stories = original_read_feed(name, url)
    stories = [s for s in stories if not re.search(BLOCK, s[0] + s[3], re.I)]
    if url in BIZ_URLS:
        stories = [s for s in stories if re.search(AI_WORDS, s[0] + " " + s[3])]
    return stories
  
IMAGES = {}

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=15).read()

base_read_feed = read_feed

def read_feed(name, url):
    stories = base_read_feed(name, url)
    if "news.google" in url:
        return stories
    try:
        for item in ET.fromstring(fetch(url)).iter():
            if local(item.tag) not in ("item", "entry"):
                continue
            link = image = ""
            for el in item.iter():
                tag, src = local(el.tag), el.get("url", "")
                if tag == "link":
                    link = el.get("href") or (el.text or "").strip() or link
                is_picture = ("image" in el.get("type", "") or el.get("medium") == "image"
                              or re.search(r"\.(jpe?g|png|webp)", src, re.I))
                if tag == "thumbnail" or (tag in ("content", "enclosure") and is_picture):
                    image = image or src
            IMAGES[link] = image
    except Exception as error:
        print("NO IMAGES", name, error)
    return stories

def find_image(link):
    if IMAGES.get(link) or "news.google" in link:
        return IMAGES.get(link, "")
    try:
        text = fetch(link).decode("utf-8", "ignore")
        match = re.search(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', text)
        return html.unescape(match[1]) if match else ""
    except Exception:
        return ""

base_card = card

def card(title, text, link=""):
    result = base_card(title, text, link)
    image = find_image(link) if link else ""
    if image.startswith("http"):
        picture = (f'<img src="{html.escape(image)}" alt="" referrerpolicy="no-referrer" '
                   'onerror="this.remove()" style="float:right;width:76px;height:76px;'
                   'object-fit:cover;border-radius:10px;margin-left:12px">')
        result = result.replace("<b>", picture + "<b>", 1)
    return result

page = open("index.html", encoding="utf-8").read()
day = now.toordinal()

for key, sources in FEEDS.items():
    lists = []
    for name, url in sources:
        try:
            found = read_feed(name, url)
            print("OK", name, key, len(found))
            lists.append(found)
        except Exception as error:
            print("FAILED", name, key, error)
    picked, seen = [], set()
    for i in range(20):
        for stories in lists:
            if i < len(stories) and stories[i][0] not in seen and len(picked) < 5:
                seen.add(stories[i][0])
                picked.append(stories[i])
    cards = "".join(card(t, f"{n} · {p}" if p else n, l) for t, l, n, p in picked)
    if key == "ai":
        cards += card("💡 Use case of the day", USE_CASES[day % len(USE_CASES)])
    cards = cards or card("No new stories", "Check again tomorrow.")
    page = fill(page, key, f"<h2>{TITLES[key]}</h2>{cards}")

def chinese(entry):
    zh, pinyin, english = entry
    return f'<div class="card"><b class="zh">{zh}</b><span>{pinyin}<br>{english}</span></div>'

zh_html = ("<h2>Chinese of the day</h2>"
           + chinese(PHRASES[day % len(PHRASES)])
           + chinese(PHRASES[(day + 5) % len(PHRASES)])
           + "<h2>Quote</h2>" + chinese(QUOTES[day % len(QUOTES)]))
page = fill(page, "zh", zh_html)
page = page.replace('id="date"></p>', f'id="date"></p><p class="date">Updated {now:%d %b, %H:%M}</p>')

import os
os.makedirs("_site", exist_ok=True)
open("_site/index.html", "w", encoding="utf-8").write(page)
