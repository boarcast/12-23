# ⚾ boarcast — MLB Statcast 數據分析平台

一個以 MLB Statcast 逐球數據為基礎的球員分析工具，包含互動式 Streamlit 儀表板與每日自動增量更新的資料管線。

## 專案結構

```
.
├── mlb_dashboard.py                  # 主程式：Streamlit 互動儀表板
├── .streamlit/config.toml            # 深色主題（少了它，部分文字會看不清楚）
├── rumor_radar.py                    # 傳聞雷達模組（需和主程式放同一層）
├── scripts/
│   └── daily_update_20260731.py      # 每日增量更新腳本（Module 1）
├── .github/workflows/
│   └── daily_update.yml              # GitHub Actions 每日自動排程
├── requirements.txt                  # Python 相依套件
└── assets/                           # （自行建立）中文字型檔，供 PNG 報告卡使用
    ├── NotoSansTC-Regular.ttf
    └── NotoSansTC-Bold.ttf
```

`mlb_dashboard.py` 與 `daily_update_20260731.py` 是兩條各自獨立的路徑：前者每次都即時向 Baseball Savant 抓取資料供互動使用，後者則是把每天的逐球資料累積寫進 `data/statcast_{year}.parquet`，供尚未建置的模組二（異常偵測）／模組三（Matchup Edge）／模組四（Custom Stuff+）之後讀取。

## 功能總覽

- **落點圖**：警示區、距離弧線、牆距、可顯示非安打球、拉打／中間／反方向比例、框選看平均初速與距離
- **📰 傳聞雷達**：可切換大聯盟／小聯盟／日職／韓職／中職／其他聯盟，含 DFA 與國際簽約，自動蒐集簽約、續約、跳出合約、交易、傷病、封館等消息（Google News、MLB Trade Rumors，30 分鐘更新），新聞一律標為「可能性」並分可信度；MLB 官方異動另外列出
- **球員搜尋**：輸入姓名或使用熱門球員快捷鍵，支援去重音符號／世代後綴（Jr. 等）容錯比對
- **逐場區間篩選**：1~162 場雙頭滑桿，另有「近 7/15/30 場」快捷鍵
- **162 場外推模擬**：等比例放大至全賽季預測，含樣本量防呆（門檻 + 倍率上限雙重保護）
- **左右投拆分／球種過濾**
- **完整打擊數據面板**：傳統成績（AVG/OBP/SLG/OPS/ISO/HR 等）+ Statcast 進階數據（xBA/xSLG/xwOBA/Barrel%/HardHit% 等）
- **擊球落點圖（Spray Chart）**：依主場球場真實外野牆距離繪製
- **打擊熱區**：依 Statcast 官方好球帶 zone 分類，AVG／SLG／wOBA 三種指標可切換
- **全賽季手感起伏圖**：15 場滾動 OPS 走勢
- **雙球員 PK 對比模式**
- **PNG 報告卡 / IG 限動圖卡匯出**，含品牌浮水印
- **🤖 Cyber Baseball AI Analyst**：透過 Anthropic API 的球探總監人設 AI 助手，可分析目前載入球員的數據、回答一般棒球知識問題，並支援 MiLB 升大聯盟成績預估（限對話視窗內觸發）。每個工作階段上限 30 問、單則 2000 字；公開部署請另設 API 花費上限

## 安裝與執行

### 需求
- Python 3.10+

### 安裝
```bash
pip install -r requirements.txt
```

### 執行儀表板
```bash
streamlit run mlb_dashboard.py
```

### AI 助手設定（選用）
「🤖 Cyber Baseball AI Analyst」需要 Anthropic API 金鑰，未設定時不影響其餘功能。

本機開發，於專案根目錄建立 `.streamlit/secrets.toml`：
```toml
ANTHROPIC_API_KEY = "your-api-key-here"
```

部署到 Streamlit Community Cloud 時，於 App 的 **Settings → Secrets** 貼上同樣內容即可。

### 中文字型（PNG 報告卡用）
匯出的報告卡若要正確顯示中文，需將 `NotoSansTC-Regular.ttf`（及 Bold 版本）放進 `assets/` 資料夾；沒有的話，側邊欄會顯示提醒，且圖卡標題可能出現缺字方塊。

部署到 Streamlit Community Cloud 時，根目錄的 `packages.txt` 會安裝 Noto CJK 字型。

## 每日自動更新（GitHub Actions）

`.github/workflows/daily_update.yml` 會在美東時間每天約 05:00（依當前是否夏令時間，UTC 09:00 或 10:00 都會排上去，腳本本身用時區判斷「昨天」，重複觸發不會抓錯日期）自動執行 `scripts/daily_update_20260731.py`，把前一天的例行賽逐球資料增量合併進 `data/statcast_{year}.parquet` 並自動 commit。

使用前確認：
- Repo 的 Actions 有 **read and write permissions**（workflow 內已設定 `permissions: contents: write`，但 repo 層級的預設權限設定也要允許）
- 3~10 月以外的月份（休賽季）預設會自動跳過，避免浪費 Actions 額度；可用 `workflow_dispatch` 手動觸發不受此限制

手動補抓範例：
```bash
python scripts/daily_update_20260731.py --season 2026      # 補抓整季至今
python scripts/daily_update_20260731.py --date 2026-04-01   # 補抓單日
python scripts/daily_update_20260731.py --force             # 忽略休賽季保護強制執行
```

## 資料來源與已知限制

這幾點是目前資料來源（`pybaseball`／Baseball Savant）架構上的限制，不是本專案能單方面「修好」的 bug，這裡列出來避免日後誤以為是缺陷：

- **xSLG（估計長打率）**：Statcast 逐球資料本身沒有這個欄位，只有在選擇「完整賽季、無任何篩選」時，才會顯示 Baseball Savant 官方賽季彙總排行榜的真實數字；篩選了場次區間/左右投/球種後會顯示「此篩選不提供」，不會拿整季數字冒充篩選後子集合的數字。
- **xOBP / xOPS**：不是 Statcast 官方逐球指標，目前未提供。xOBP 存在於 Baseball Savant 的自訂排行榜工具，但沒有穩定的 pybaseball 函式可以抓，需要額外的客製化 HTTP 請求才能實作（尚未加入，風險是網址格式異動就會失效）。
- **傳統成績**：整季且未套任何篩選時採用 MLB Stats API 官方數字（抓取失敗會退回推算值並在畫面標示）；篩選後的數字由逐球資料推算，RBI 為近似值，盜壘／盜壘失敗顯示「—」。
- **打擊熱區**：目前僅支援 AVG／SLG／wOBA 三種指標（皆用打席結果資料即可計算），不支援 Whiff%（追打空揮率）——那需要每個打席「所有球」的逐球資料，目前的資料抓取架構只保留打席結果那一球，要支援需要額外調整。
- **資料更新頻率**：即時查詢結果快取 3 小時、賽季彙總數據快取 6 小時（見 `mlb_dashboard.py` 內 `PLAYER_DATA_CACHE_TTL_SECONDS` / `SEASON_EXPECTED_STATS_CACHE_TTL_SECONDS`），非即時秒級更新；`pybaseball` 本身的磁碟快取已停用，避免資料被凍結超過設定的存活時間。

## 開發紀錄

程式碼內以 `[Rev N]`、`[Fix N]`、`[Debug 年份-月份]` 等標記詳細記錄每一版的修正與設計理由，直接搜尋這些標記即可看到對應的完整脈絡，此處不重複列出。
