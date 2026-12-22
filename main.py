import os
import datetime
import feedparser
from google import genai

# 1. GitHub Secrets에 저장한 Gemini API 키 불러오기
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=GEMINI_API_KEY)

# 2. 관심 분야별 해외 언론사 RSS 주소
RSS_FEEDS = {
    "국제뉴스 (BBC World)": "http://feeds.bbci.co.uk/news/world/rss.xml",
    "세계경제 (CNBC)": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
   "한국 정치 외신 반응 (Google News 영문)": (
        "https://news.google.com/rss/search?"
        "q=South+Korea+politics+-site:koreaherald.com+-site:koreatimes.co.kr+-site:yna.co.kr+-site:koreajoongangdaily.joins.com+-site:english.chosun.com+-site:donga.com+-site:arirang.com"
        "&hl=en-US&gl=US&ceid=US:en"
    )
}

def translate_and_summarize(title, summary):
    """Gemini API로 영문 기사를 한국어로 번역 및 요약"""
    prompt = f"""
    다음은 해외 언론사의 영문 뉴스 기사입니다.
    제목과 내용을 자연스러운 한국어로 번역하고, 핵심만 2~3줄로 명확하게 요약해 주세요.
    
    형식:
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
        return response.text.strip()
    except Exception as e:
        return f"제목: {title}\n요약: 번역 중 오류가 발생했습니다. ({e})"

def build_html(news_sections):
    """수집된 뉴스를 보기 좋은 웹페이지(index.html)로 변환"""
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    date_str = now.strftime("%Y년 %m월 %d일 %H:%M 업데이트")

    sections_html = ""
    for category, articles in news_sections.items():
        cards_html = ""
        for art in articles:
            cards_html += f"""
            <div class="card">
                <p class="content">{art['translated'].replace(chr(10), '<br>')}</p>
                <a href="{art['link']}" target="_blank" class="link">원문 기사 읽기 →</a>
            </div>
            """
        sections_html += f"""
        <section>
            <h2>{category}</h2>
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
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Malgun Gothic", sans-serif; background: #f4f6f8; color: #222; margin: 0; padding: 20px; }}
        .container {{ max-width: 900px; margin: 0 auto; }}
        header {{ text-align: center; margin-bottom: 30px; }}
        h1 {{ margin: 0; color: #1a365d; }}
        .date {{ color: #666; font-size: 14px; margin-top: 6px; }}
        h2 {{ border-bottom: 2px solid #1a365d; padding-bottom: 6px; color: #1a365d; margin-top: 30px; }}
        .grid {{ display: grid; gap: 15px; }}
        .card {{ background: #fff; padding: 18px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }}
        .content {{ line-height: 1.6; margin: 0 0 12px 0; font-size: 15px; }}
        .link {{ color: #2563eb; text-decoration: none; font-size: 13px; font-weight: bold; }}
        .link:hover {{ text-decoration: underline; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🌍 나만의 아침 외신 브리핑</h1>
            <div class="date">{date_str}</div>
        </header>
        {sections_html}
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
        # 분야별로 최신 기사 3개씩 가져오기
        for entry in feed.entries[:3]:
            title = entry.get("title", "")
            summary = entry.get("summary", "") or entry.get("description", "")
            link = entry.get("link", "#")
            translated = translate_and_summarize(title, summary)
            articles.append({"translated": translated, "link": link})
        news_sections[category] = articles

    build_html(news_sections)

if __name__ == "__main__":
    main()
