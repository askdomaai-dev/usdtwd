# USD/TWD 換匯比價

每 30 分鐘由 GitHub Actions 抓取 6 家銀行的美元匯率，存到 `data/rates.json`，用 GitHub Pages 顯示比價網頁。

| 銀行 | 採用匯率 |
|---|---|
| 兆豐 | 即期牌告 |
| 玉山 | 網銀/App 優惠（非優惠時段官網顯示「-」時改用即期牌告） |
| 台新 Richart | Richart 匯率 |
| 國泰世華 | 數位通路優惠 |
| LINE Bank | 即期牌告 |
| 元大 | 數位通路優惠（即期 ± 官網公告讓分） |

## 檔案
- `scrape.py`：抓取各銀行匯率，輸出一筆 JSON（只用 Python 標準函式庫）
- `update.py`：執行 `scrape.py`，把結果寫入 `data/rates.json`（每 30 分鐘一格，保留 60 天）
- `.github/workflows/scrape.yml`：排程（每小時 :07、:37）與手動「Run workflow」
- `index.html`：比價網頁，讀取 `data/rates.json`

## 啟用 GitHub Pages
Settings → Pages → Source 選「Deploy from a branch」，Branch 選 `main`、資料夾 `/ (root)`。
