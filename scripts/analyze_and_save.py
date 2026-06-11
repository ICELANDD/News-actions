import os
import json
import requests
from datetime import datetime, timezone, timedelta
from openai import OpenAI
from google.oauth2 import service_account
from googleapiclient.discovery import build

# ── CONFIG ──────────────────────────────────────────────────
OPENAI_API_KEY   = os.environ["OPENAI_API_KEY"]
NEWS_API_KEY     = os.environ["NEWS_API_KEY"]
SHEET_ID         = os.environ["GOOGLE_SHEET_ID"]
SA_JSON          = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]

SHEET_NAME       = "News Signal"   # ชื่อ tab ใน Google Sheet
SCOPES           = ["https://www.googleapis.com/auth/spreadsheets"]

# Bangkok timezone (UTC+7)
TZ_BKK = timezone(timedelta(hours=7))
TODAY  = datetime.now(TZ_BKK).strftime("%Y-%m-%d")

# ── 1. FETCH NEWS ────────────────────────────────────────────
def fetch_news():
    """ดึงข่าว Tech/AI จาก NewsAPI"""
    queries = [
        "artificial intelligence investment",
        "tech startup funding",
        "semiconductor AI chip",
        "large language model GPT",
        "tech regulation policy",
    ]

    articles = []
    for q in queries:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": q,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 3,
            "from": TODAY,
            "apiKey": NEWS_API_KEY,
        }
        res = requests.get(url, params=params, timeout=10)
        data = res.json()
        for a in data.get("articles", []):
            articles.append({
                "title":       a.get("title", ""),
                "description": a.get("description", ""),
                "url":         a.get("url", ""),
                "source":      a.get("source", {}).get("name", ""),
                "publishedAt": a.get("publishedAt", ""),
            })

    # ตัด duplicate ด้วย title
    seen, unique = set(), []
    for a in articles:
        if a["title"] not in seen:
            seen.add(a["title"])
            unique.append(a)

    print(f"✅ Fetched {len(unique)} unique articles")
    return unique[:15]  # ส่งสูงสุด 15 บทความไปให้ GPT


# ── 2. ANALYZE WITH GPT-4o ───────────────────────────────────
def analyze_news(articles):
    """ให้ GPT-4o วิเคราะห์ investment signal จากข่าว"""
    client = OpenAI(api_key=OPENAI_API_KEY)

    news_text = "\n\n".join([
        f"[{i+1}] {a['title']}\n{a['description']}\nSource: {a['source']} | {a['publishedAt']}"
        for i, a in enumerate(articles)
    ])

    prompt = f"""You are an expert tech investment analyst. Today is {TODAY}.

Analyze the following tech/AI news headlines and return a JSON array.
Each item must have these exact keys:
- "title": short news title (max 80 chars)
- "category": one of ["AI/LLM", "Semiconductor", "SaaS/Cloud", "Regulation", "Funding/M&A", "Macro/Market"]
- "signal": one of ["BULLISH", "BEARISH", "NEUTRAL"]
- "signal_strength": integer 1-5 (5 = very strong signal)
- "summary_th": 1-2 sentence summary in Thai
- "investment_implication": what this means for investors (1 sentence, English)
- "related_sectors": comma-separated list of affected sectors/companies (e.g. "NVDA, AMD, AI ETFs")
- "source": news source name
- "url": article url

NEWS:
{news_text}

Return ONLY a valid JSON array, no markdown, no explanation."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        response_format={"type": "json_object"},
    )

    raw = response.choices[0].message.content
    # รองรับทั้ง {"items": [...]} และ [...] โดยตรง
    parsed = json.loads(raw)
    if isinstance(parsed, dict):
        for v in parsed.values():
            if isinstance(v, list):
                return v
    return parsed


# ── 3. SAVE TO GOOGLE SHEETS ─────────────────────────────────
def save_to_sheet(rows):
    """เขียนข้อมูลลง Google Sheets"""
    sa_info = json.loads(SA_JSON)
    creds   = service_account.Credentials.from_service_account_info(sa_info, scopes=SCOPES)
    service = build("sheets", "v4", credentials=creds)
    sheet   = service.spreadsheets()

    # สร้าง header ถ้ายังไม่มี (เช็คจาก row แรก)
    header = [
        "Date", "Title", "Category", "Signal", "Strength (1-5)",
        "Summary (TH)", "Investment Implication", "Related Sectors",
        "Source", "URL"
    ]

    # ดึงข้อมูลปัจจุบันเพื่อเช็คว่ามี header แล้วหรือยัง
    result = sheet.values().get(
        spreadsheetId=SHEET_ID,
        range=f"{SHEET_NAME}!A1:A1"
    ).execute()
    existing = result.get("values", [])

    values_to_append = []
    if not existing:
        values_to_append.append(header)

    for r in rows:
        values_to_append.append([
            TODAY,
            r.get("title", ""),
            r.get("category", ""),
            r.get("signal", ""),
            r.get("signal_strength", ""),
            r.get("summary_th", ""),
            r.get("investment_implication", ""),
            r.get("related_sectors", ""),
            r.get("source", ""),
            r.get("url", ""),
        ])

    sheet.values().append(
        spreadsheetId=SHEET_ID,
        range=f"{SHEET_NAME}!A1",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": values_to_append},
    ).execute()

    print(f"✅ Saved {len(rows)} rows to Google Sheet (tab: {SHEET_NAME})")


# ── MAIN ─────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"🗞️  Fetching news for {TODAY}...")
    articles = fetch_news()

    print("🤖 Analyzing with GPT-4o...")
    analyzed = analyze_news(articles)
    print(f"   → Got {len(analyzed)} analyzed items")

    print("📊 Saving to Google Sheet...")
    save_to_sheet(analyzed)

    print("🎉 Done!")
