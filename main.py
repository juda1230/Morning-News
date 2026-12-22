import os
import time
import datetime
import feedparser
from google import genai

# 1. GitHub Secrets에 저장한 Gemini API 키 불러오기
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)

# 2. 관심 분야별 해외 언론사 RSS 주소 (원하는 곳을 추가/삭제하세요)
RSS_FEEDS = {
    "국제뉴스 (BBC World)": "http://feeds.bbci.co.uk/news/world/rss.xml",
    "국제뉴스 (New York Times)": "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "국제뉴스 (The Guardian)": "https://www.theguardian.com/world/rss",
    "세계경제 (CNBC)": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "세계경제 (BBC Business)": "http://feeds.bbci.co.uk/news/business/rss.xml",
    "한국 정치 외신 반응 (주요 외신)": (
        "https://news.google.com/rss/search?"
        "q=South+Korea+politics+(site:bbc.com+OR+site:reuters.com+OR+site:apnews.com+OR+site:nytimes.com+OR+site:theguardian.com+OR+site:ft.com)"
        "&hl=en-US&gl=US&ceid=US:en"
    ),
}

# 제외할 국내 언론사 키워드 목록 (소문자 기준)
EXCLUDED_SOURCES = [
    "yonhap", "korea herald", "korea times", "joongang",
    "chosun", "donga", "hani.co.kr", "hankyoreh", "arirang",
    "kbs world", "mbc", "sbs", "korea.net", "mk.co.kr", "sedaily"
]

def is_korean_media(title, link):
    text = f"{title} {link}".lower()
    return any(keyword in text for keyword in EXCLUDED_SOURCES)

def translate_and_summarize(title, summary):
    """Gemini API로 영문 기사를 한국어 제목과 2~3줄 요약으로 분리해 반환"""
    prompt = f"""
    다음은 해외 언론사의 영문 뉴스 기사입니다.
    제목과 내용을 자연스러운 한국어로 번역하고, 핵심만 2~3줄로 명확하게 요약해 주세요.
    반드시 아래 형식을 지켜주세요.

    제목: (한국어 제목)
    요약: (2~3줄 요약)

    [원문 제목]
    {title}

    [원문 내용]
    {summary}
    """
    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        text = response.text.strip()
        ko_title = title
        ko_summary = text

        for line in text.splitlines():
            if line.startswith("제목:"):
                ko_title = line.replace("제목:", "").strip()
            elif line.startswith("요약:"):
                ko_summary = line.replace("요약:", "").strip()

        # 요약이 여러 줄일 경우를 대비해 '요약:' 이후 전체 추출
        if "요약:" in text:
            ko_summary = text.split("요약:", 1)[1].strip()

        return ko_title, ko_summary
    except Exception as e:
        return title, f"번역 중 오류가 발생했습니다. ({e})"

def build_html(news_sections):
    """수집된 뉴스를 깔끔한 반응형 웹페이지(index.html)로 변환"""
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    date_str = now.strftime("%Y년 %m월 %d일 %H:%M 업데이트")

    sections_html = ""
    for category, articles in news_sections.items():
        if not articles:
            continue
        cards_html = ""
        for art in articles:
            cards_html += f"""
            <article class="card">
                <h3 class="card-title">{art['title']}</h3>
                <p class="card-summary">{art['summary'].replace(chr(10), '<br>')}</p>
                <a href="{art['link']}" target="_blank" rel="noopener noreferrer" class="read-more">원문 기사 읽기 →</a>
            </article>
            """
        sections_html += f"""
        <section class="section">
            <div class="section-header">
                <span class="badge">FOREIGN PRESS</span>
                <h2>{category}</h2>
            </div>
            <div class="grid">
                {cards_html}
            </div>
        </section>
        """

    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>나만의 아침 외신 브리핑</title>
    <style>
        :root {{
            --bg: #f8fafc;
            --surface: #ffffff;
            --text: #0f172a;
            --muted: #64748b;
            --accent: #1d4ed8;
            --border: #e2e8f0;
        }}
        * {{ box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif;
            background: var(--bg);
            color: var(--text);
            margin: 0;
            padding: 32px 16px 60px;
            line-height: 1.65;
        }}
        .container {{ max-width: 1040px; margin: 0 auto; }}
        header {{
            text-align: center;
            padding-bottom: 24px;
            margin-bottom: 36px;
            border-bottom: 2px solid var(--text);
        }}
        .brand {{ font-size: 12px; font-weight: 700; letter-spacing: 0.14em; color: var(--accent); text-transform: uppercase; }}
        h1 {{ margin: 8px 0 6px; font-size: 32px; letter-spacing: -0.02em; }}
        .date {{ color: var(--muted); font-size: 14px; }}
        .section {{ margin-bottom: 44px; }}
        .section-header {{ margin-bottom: 16px; }}
        .badge {{
            display: inline-block;
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: var(--accent);
            background: #eff6ff;
            padding: 3px 8px;
            border-radius: 999px;
            margin-bottom: 6px;
        }}
        h2 {{ margin: 0; font-size: 21px; color: var(--text); }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 18px;
        }}
        .card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 22px;
            display: flex;
            flex-direction: column;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }}
        .card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 10px 24px rgba(15, 23, 42, 0.06);
        }}
        .card-title {{ margin: 0 0 10px; font-size: 17px; line-height: 1.45; color: var(--text); }}
        .card-summary {{ margin: 0 0 16px; font-size: 14.5px; color: #334155; flex-grow: 1; }}
        .read-more {{
            font-size: 13px;
            font-weight: 600;
            color: var(--accent);
            text-decoration: none;
            align-self: flex-start;
        }}
        .read-more:hover {{ text-decoration: underline; }}
        footer {{ text-align: center; color: var(--muted); font-size: 13px; margin-top: 48px; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="brand">Daily Morning Briefing</div>
            <h1>🌍 나만의 아침 외신 브리핑</h1>
            <div class="date">{date_str}</div>
        </header>
        {sections_html}
        <footer>자동 번역·요약된 해외 주요 언론사 브리핑입니다.</footer>
    </div>
</body>
</html>
"""
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)

def main():
    news_sections = {}
    for category, url in RSS_FEEDS.items():
        feed = feedparser.parse(url)
        articles = []
        for entry in feed.entries:
            if len(articles) >= 3:
                break
            title = entry.get("title", "")
            link = entry.get("link", "#")

            if is_korean_media(title, link):
                continue

            summary = entry.get("summary", "") or entry.get("description", "")
            ko_title, ko_summary = translate_and_summarize(title, summary)
            articles.append({"title": ko_title, "summary": ko_summary, "link": link})
            time.sleep(1.5)  # 무료 API 호출 제한 방지를 위한 짧은 대기
        news_sections[category] = articles

    build_html(news_sections)

if __name__ == "__main__":
    main()
