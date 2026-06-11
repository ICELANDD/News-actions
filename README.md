# 📊 Tech & AI News Signal — Setup Guide

Workflow นี้จะดึงข่าว Tech/AI ทุกเช้า → วิเคราะห์ด้วย GPT-4o → บันทึกลง Google Sheet อัตโนมัติ

---

## โครงสร้างไฟล์

```
.github/
  workflows/
    daily-news-signal.yml   ← GitHub Actions workflow
scripts/
  analyze_and_save.py       ← Python script หลัก
```

---

## ขั้นตอนการ Setup

### 1. สมัคร NewsAPI (ฟรี)
1. ไปที่ https://newsapi.org → สมัครฟรี
2. Copy API Key ไว้

### 2. Google Sheet + Service Account
1. สร้าง Google Sheet ใหม่
2. จด **Sheet ID** จาก URL:
   `https://docs.google.com/spreadsheets/d/`**`THIS_IS_THE_ID`**`/edit`
3. สร้าง tab ชื่อ `News Signal`
4. ไปที่ https://console.cloud.google.com
   - สร้าง project ใหม่
   - เปิด **Google Sheets API**
   - ไปที่ IAM & Admin → Service Accounts → สร้างใหม่
   - กด "Create Key" → เลือก JSON → Download ไฟล์
5. กลับไปที่ Google Sheet → Share → ใส่ email ของ Service Account (ลงท้าย `@...iam.gserviceaccount.com`) → Editor

### 3. ตั้งค่า GitHub Secrets
ใน GitHub repo ไปที่ **Settings → Secrets and variables → Actions → New repository secret**

| Secret Name | ค่า |
|---|---|
| `OPENAI_API_KEY` | sk-... จาก platform.openai.com |
| `NEWS_API_KEY` | key จาก newsapi.org |
| `GOOGLE_SHEET_ID` | ID จาก URL ของ Sheet |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | วาง **ทั้งไฟล์ JSON** ที่ download มา |

### 4. Push ขึ้น GitHub
```bash
git add .
git commit -m "add: daily tech news signal workflow"
git push
```

### 5. ทดสอบรันเลย
ไปที่ **Actions tab → Daily Tech & AI News Signal → Run workflow**

---

## ผลลัพธ์ใน Google Sheet

| Date | Title | Category | Signal | Strength | Summary (TH) | Investment Implication | Related Sectors | Source | URL |
|---|---|---|---|---|---|---|---|---|---|
| 2025-01-15 | Nvidia announces... | Semiconductor | BULLISH | 5 | เอ็นวิเดียประกาศ... | Strong buy signal for... | NVDA, AMD | Reuters | https://... |

---

## ปรับแต่งเพิ่มเติม

**เปลี่ยนเวลารัน** — แก้ใน `daily-news-signal.yml`:
```yaml
- cron: '0 0 * * *'   # 07:00 น. ทุกวัน (Bangkok)
- cron: '0 22 * * *'  # 05:00 น. ทุกวัน (Bangkok)
- cron: '0 0 * * 1-5' # เฉพาะวันจันทร์-ศุกร์
```

**เพิ่ม/ลด keyword ข่าว** — แก้ใน `scripts/analyze_and_save.py` หัวข้อ `queries`
