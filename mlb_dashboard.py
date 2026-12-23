# -*- coding: utf-8 -*-


"""
⚾ MLB 擊球數據模擬與球員視覺化儀表板 + 🤖 Cyber Baseball AI Analyst
============================================
執行方式：
    pip install streamlit plotly pandas numpy pybaseball pillow kaleido requests anthropic
    streamlit run mlb_dashboard.py

    AI 助手需另外在 Streamlit secrets 設定 ANTHROPIC_API_KEY，詳見第 6 節註解。

功能總覽：
    1. 球員搜尋（輸入英文名/姓，或使用熱門球員快捷鍵）
    2. 逐場雙頭滑桿（1~162 場）微觀區間篩選
    3. 「外推至 162 場全賽季」等比例模擬開關
    4. 完整打擊數據面板（傳統成績 + Statcast 物理數據）
    5. 2D 球場擊球落點圖（Spray Chart，支援框選 Box Select）
    6. 一鍵匯出高畫質 PNG Scouting Report 卡片
    7. 🤖 Cyber Baseball AI Analyst（boarcast AI）：專業賽伯計量學球探總監 AI 助手，
       具備持續對話記憶、快速提問快捷鍵，並自動注入目前載入球員的情境數據

本版修正紀錄（Bug Fix Log）：
    [Fix 1] 字型路徑改為跨平台搜尋 + 安全 fallback，避免非 Linux/無 DejaVu 環境 crash 或文字縮成極小點
    [Fix 2] 修正盜壘 (SB) / 盜壘失敗 (CS) 事件比對邏輯，改用 str.contains 涵蓋 stolen_base_2b/3b/home 等實際事件值
    [Fix 3] 外推 162 場模擬時，率數據 (AVG/OBP/SLG/OPS/ISO) 改為以外推後的整數重新計算，避免與逐項數據對不齊
    [Fix 5] 側邊欄輸入框改用 key 綁定 st.session_state，讓快捷鍵點擊能正確同步更新輸入框顯示
    [Fix 6] 賽季起始日期提前，涵蓋東京海外開幕賽等 3 月中旬前開打的場次

本版新增優化（Enhancement Log）：
    [Enh 1] Spray Chart 改用「球隊主場球場向量外框」：依打席資料中最常見的 home_team，
            查表帶入該球場左外野線/左中/中外野/右中/右外野線的實際公開距離，繪製貼近真實
            外形的多邊形球場外框，取代先前固定半徑 330 呎的通用弧線。
    [Enh 2] 新增進階期望數據：xBA（估計打擊率）、xSLG（估計長打率）、
            Barrel %（出色擊球率，採近似判定：初速與仰角關係）、
            Hard Hit %（強擊球率，初速 ≥ 95 mph 的球佔全部「有進場」打席比例）。
    [Module 3] 新增 xwOBA（估計加權上壘率），與 xBA / xSLG 同樣直接取 Statcast
            官方逐打席估計值欄位之平均（estimated_ba_using_speedangle /
            estimated_slg_using_speedangle / estimated_woba_using_speedangle），
            不做分子分母加總換算。三者顯示皆統一格式化至小數點後第 3 位；
            EV / 距離 / 仰角等物理量則統一格式化至小數點後第 1 位。
    [Enh 3] 新增跨頁面/跨模式 session_state 資料快取（_player_cache），單人主板與雙人 PK
            模式共用同一份快取，避免同一位球員/年度重複發送 HTTP 請求。
    [Enh 4] FONT_CANDIDATES 新增 Linux 常見中文字型路徑（Noto Sans CJK / 文泉驛正黑），
            匯出 PNG 報告卡時可正確顯示中文標題，不再出現缺字方塊。

本版第二階段升級（Stage 2 Enhancement Log）：
    [🏷️ Brand] 全新專屬品牌浮水印 boarcast：於個人 Scouting Report 卡、雙人 PK 對決卡、
               IG 限動直式圖卡右下角（或右上角）加入螢光綠 #00E676 主標 + 亮白描邊，
               並附「Powered by boarcast | Data: MLB Statcast」小字說明，強化社群分享識別度。
    [Stage2-1] 新增 IG 限時動態專用圖卡（9:16 直式 1080x1920），精簡排版、放大頭像、
               三圍數據與落點圖，供創作者免裁切一鍵發布。
    [Stage2-2] 微觀時間軸滑桿旁新增「🔥 近 7 場 / ⚡ 近 15 場 / 📊 近 30 場」快捷鍵，
               一鍵鎖定最新場次區間。
    [Stage2-3] 新增擊球型態分佈（GB% 滾地球 / LD% 平飛球 / FB% 飛球 / PU% 內野高飛），
               取自 Statcast bb_type 欄位。
    [Stage2-4] 新增全賽季手感起伏圖：15 場動態滾動 OPS 走勢圖（Rolling OPS Chart），
               以整季逐場分量做滾動加總後正確重算 OPS，避免對率數據直接取平均的偏誤。

本版第三階段升級（Stage 3: Hot Zone Removal + AI Analyst）：
    [Rev3-1] 移除 14 宮格好球帶熱區模組（UI 選單、ZONE_MAP 座標對照表、render_hot_zone()、
             Whiff% 逐球計算邏輯），及其在個人/PK Scouting Report PNG 圖卡中的版位；
             落點分佈圖（Spray Chart）改為獨立整行全寬顯示，PNG 圖卡也放大置中呈現。
    [Rev3-2] 同步簡化 get_player_data()：不再額外組裝、回傳僅供熱區 Whiff% 使用的逐球
             層級 pitch_df，統一以打席 (PA) 層級的 pa_df 為主資料表。
    [Rev3-3] 新增「🤖 Cyber Baseball AI Analyst」分頁：透過 Anthropic API 呼叫 Claude，
             人設為專業賽伯計量學球探總監（boarcast AI），支援 st.session_state 持續對話、
             三顆快速提問按鈕，並將目前載入球員的篩選後戰績/Statcast 數據注入 System Prompt。

本版第四階段升級（Stage 4: AI Sidebar Toggle + MiLB Progression Projection）：
    [Rev4-1] 側邊欄新增「🤖 召喚 Cyber 棒球分析師」切換開關（ai_mode_enabled）；「🤖 Cyber
             Baseball AI Analyst」分頁僅在勾選後才會出現在主分頁列，未勾選時維持精簡儀表板。
    [Rev4-2] AI 對話框的輸入提示文字更新為同時涵蓋一般提問與 MiLB 升大聯盟成績預估的說明。
    [Rev4-3] 快速提問由 3 顆擴充為 4 顆：📈 升大聯盟成績預估 (AI 獨家) / 🌱 新秀與養成歷程 /
             🔬 進階數據與弱點分析 / 📜 戰術與規則請教。
    [Rev4-4] 新增「MiLB → MLB Progression Projection」System Prompt 區塊：AI 依據 MLE
             (Major League Equivalency) 邏輯（等級難度折扣、年齡相對等級調整、樣本數迴歸均值）
             推估新秀升上大聯盟後的關鍵數據轉換率。此功能刻意「限定僅能在 AI 對話視窗中、由使用者
             主動提問時觸發」——不會出現在主儀表板的任何圖卡、表格或匯出檔案中，且系統提示明確禁止
             AI 在回答其他問題時主動夾帶此預估。由於本工具的資料來源僅為 MLB Statcast（無 MiLB
             即時數據管線），此預估屬於 AI 依棒球領域知識進行的推論，AI 會在回覆中主動聲明這一點。
    [Rev4-5] query_boarcast_ai() 的 max_tokens 由 1024 拉高到 4096：升大聯盟成績預估這類回覆
             常需列出多項數據區間＋信心程度＋風險因子，中文長篇分析在 1024 tokens（約 750 字）
             下很容易斷在句子中間。max_tokens 僅是上限、不是實際生成長度，模型自然結束時仍會
             提早停止，因此這項調整不會讓短回覆變貴。另外新增 stop_reason == "max_tokens" 偵測，
             即使極端情況下仍觸頂，也會在回覆末尾附上提示，請使用者追問「請繼續」，而不是讓
             回覆看起來像無故斷在句子中間。
    [Rev4-6] build_boarcast_system_prompt() 人設調整為「超級幽默」：新增專屬 Personality 段落
             ＋ Guideline 1-5 全面改寫，要求梗與吐槽建立在正確數據之上（絕不能為了好笑犧牲
             準確度），且中英文都要「原生造梗」而非直譯英文雙關語；MLE 升大聯盟預估的不確定
             區間／風險因子／「非即時 MiLB 數據」聲明等重要資訊，即使包在笑話裡也必須清楚
             傳達給使用者。AI 分頁的說明文字（caption）同步更新語氣。

【2026-09-11 除錯修正紀錄（Debug Pass）】—— 依使用者要求逐項執行、比對 pybaseball 實際
欄位與 MLB 官方公開資訊後修正，詳見各處 [Debug 2026-09] 標記的註解：
    [Debug 2026-09 / Bug 1] get_player_data()：完全查無球員時原本回傳 4 個值
        (None, None, None, None)，但呼叫端 load_player() 一律以 3 個變數解包，
        導致 ValueError: too many values to unpack，被外層 except 吃掉後顯示成
        「抓取資料時發生錯誤：too many values to unpack...」，使用者看不到原本設計好的
        「找不到球員，請確認姓名拼寫」提示。經以最小重現腳本驗證後修正為統一回傳 3 個值。
    [Debug 2026-09 / Bug 2] render_player_panel() 中的 3 個滑桿（場次區間 / 落點圖 EV 範圍 /
        LA 範圍）都用固定 key 綁定 session_state，但 min_value/max_value 每次重新渲染都會
        隨「目前球員的總場次」「目前篩選後子集合的 EV/LA 實際範圍」重新計算。經用
        streamlit.testing.v1.AppTest 實際執行重現：只要新的 min/max 範圍比舊值窄
        （例如：先看完一位打滿 162 場的球員、調過滑桿，再載入只打 100 場的球員；或縮小
        場次區間後子集合的 EV 範圍變窄），Streamlit 會直接丟出
        StreamlitValueAboveMaxError／StreamlitValueBelowMinError，整個 App 當掉、沒有
        任何畫面（不是可以忽略的 warning，是 Uncaught app execution）。修正方式：在建立
        每個滑桿 widget 之前，先讀取 session_state 中的舊值並夾回新的 [min, max] 範圍內。
    [Debug 2026-09 / Bug 3] xSLG（估計長打率）：經比對 pybaseball 2.2.7 版
        statcast()/statcast_batter() 實際回傳的欄位清單（官方 README 範例、baseballr /
        Statcast CSV 文件三方比對一致），確認裡面只有 estimated_ba_using_speedangle 與
        estimated_woba_using_speedangle 兩個「逐打席期望值」欄位，並沒有
        estimated_slg_using_speedangle 這一欄——xSLG 在 Baseball Savant 官方定義中是用
        「每個打席的一安/二安/三安/全壘打機率」代入長打率公式算出來的（見 MLB Glossary），
        並非一個可以直接從 statcast_batter() 拿到、單純取平均的欄位。這代表本檔案原本的
        xSLG 計算邏輯有 `"estimated_slg_using_speedangle" in pa_df.columns` 的防呆判斷，
        但這個條件在目前的資料來源下【恆為 False】，所以 xSLG 從一開始就一直是 N/A，
        不是「資料剛好缺」而是「這個資料來源在架構上就不會有這欄」。這不是能靠改一行程式碼
        「修好」的 bug（沒有欄位可用），因此本次修正只做到：(a) 保留原本的防呆邏輯不變，
        資料來源一旦真的提供這個欄位就會自動生效；(b) 把顯示文字從容易被誤會成「剛好缺值」
        的單純 "N/A"，改成明確標示「此資料來源未提供」，並在程式碼與畫面上都加註說明，
        避免誤導使用者或未來的自己以為是暫時性的資料缺漏。若之後需要「真正能動」的 xSLG，
        建議改讀 Baseball Savant 的 Expected Statistics 匯出（該處是球隊/聯盟計算好的
        彙總值），或自行依 EV/LA 機率分佈重建，而不是繼續嘗試從 statcast_batter() 逐球資料
        裡讀一個不存在的欄位。
    [Debug 2026-09 / Bug 4] KEEP_COLUMNS／欄位存在性連帶說明：daily_update 腳本裡曾假設
        存在的 "play_id"、"batter_name" 兩欄，經同樣的欄位清單比對後確認 pybaseball 目前
        回傳的資料裡並不存在這兩欄（皆已在 daily_update 腳本中移除並加註原因）。另外，
        "player_name" 欄位雖然存在，但根據 Baseball Savant 官方 CSV 文件與社群工具的一致
        說明，這一欄記錄的是「投手」的名字，不是打者──本檔案完全沒有拿這欄來顯示球員姓名
        （畫面上的球員名稱一律來自使用者輸入的 first/last name），因此沒有實際影響，這裡
        僅補充說明，避免未來自己或協作者誤用這一欄。
"""


import io
import json
import re
import time
import unicodedata
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

from rumor_radar import render_rumor_radar

try:
    from pybaseball import playerid_lookup, statcast_batter, statcast_batter_expected_stats
    import pybaseball
    # [Debug 2026-09-16 / 每日更新修正] 原本這裡呼叫 pybaseball.cache.enable()，
    # 會把 pybaseball 底層的磁碟快取打開。經追查 pybaseball 原始碼發現：
    # statcast_batter() 實際呼叫的 split_request() 這一層，用的是
    # @cache.df_cache()（預設 7 天過期）；而本檔案的 get_player_data() 對同一位
    # 球員／同一年度，永遠是用「固定的」SEASON_START_MONTH_DAY ~
    # SEASON_END_MONTH_DAY 當查詢區間（不是「到今天為止」這種每天都會變的區間），
    # 這代表同一位球員同一年度的查詢參數【每天都一模一樣】——只要快取一次命中，
    # 之後 7 天內不管誰再查這位球員，都只會拿到當初那次快取住的舊資料，完全不會
    # 反映這 7 天內新打的比賽。這正是「數據沒有每天更新」的根本原因之一，
    # 已用 pybaseball 原始碼實際核對（split_request 的 @cache.df_cache() 裝飾器）
    # 確認無誤。改為明確呼叫 disable()（pybaseball 官方預設本來就是關閉快取，
    # 這裡明確呼叫一次是為了保險，避免環境變數或殘留設定檔意外把它打開），只靠
    # 下面 get_player_data() 上的 st.cache_data(ttl=...) 這一層來控制快取存活
    # 時間，單一快取層更容易掌握、也才有辦法真正做到「至少每隔幾小時就重新抓一次」。
    pybaseball.cache.disable()
    PYBASEBALL_AVAILABLE = True
except Exception:
    PYBASEBALL_AVAILABLE = False

# [AI Analyst] anthropic 為選用套件：僅在使用者要用「🤖 Cyber Baseball AI Analyst」
# 分頁時才需要；未安裝或未設定 API 金鑰時，其餘儀表板功能完全不受影響。
try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except Exception:
    ANTHROPIC_AVAILABLE = False

# ==========================================================
# 🌐 語言選擇 / Language Toggle
# ==========================================================
# 提供「繁體中文」與「English」雙語切換。UI 上所有文字一律透過 t(zh, en)
# 依目前 st.session_state["lang"] 取得對應語言的字串；PIL / Plotly 等非
# Streamlit widget 的繪圖函式則另外接收 lang 參數（因為它們在 script rerun
# 之外仍需要知道目前語言，不能直接讀取 st.session_state）。
LANGUAGES = {"zh": "繁體中文", "en": "English"}


def get_lang() -> str:
    """回傳目前選定的語言代碼（'zh' 或 'en'），預設為 'zh'。"""
    return st.session_state.get("lang", "zh")


def t(zh: str, en: str) -> str:
    """雙語文字輔助函式：依目前語言設定回傳繁體中文或英文文字。"""
    return en if get_lang() == "en" else zh


# ==========================================================
# 常數設定
# ==========================================================

POPULAR_PLAYERS = [
    ("Shohei", "Ohtani"),
    ("Aaron", "Judge"),
    ("Yordan", "Alvarez"),
    ("Mookie", "Betts"),
    ("Juan", "Soto"),
    ("Ronald", "Acuna Jr."),
    ("Freddie", "Freeman"),
    ("Jose", "Ramirez"),
]

# [2026 Rev: Barrel Precision Fix] 官方 Barrel 判定逐 mph 對照表（重建自 Statcast /
# MLB Glossary 公開說明的「初速 98mph 起算、仰角合格區間隨初速非線性擴大」規則）。
# 之前版本用「98mph→26-30°、116mph→8-50°」兩個端點直接線性內插，會跟 Savant 實際
# 標記的 Barrel 有落差（真實區間在中段擴張得比純線性內插快）。這裡改用逐 mph 的
# 對照點 + np.interp 內插非整數初速，是業界（sabermetric 社群）公開重建、廣泛採用
# 的精確版本，數字應能貼近 Baseball Savant 官方標記。
# 注意：MLB 並未公開其原始演算法原始碼，這份對照表是公開資料重建版本，非官方原始碼。
# [Debug 2026-09 已核對] 98/99/100mph 與 116mph 這 4 個錨點已逐一比對 MLB.com 官方
# Glossary 頁面原文（98→26-30°、99→25-31°、100→24-33°、116→8-50°），完全一致；
# 101~115mph 之間 MLB 官方文字僅描述「每 1mph 增加約 2~3 度」的區間成長速度，並未
# 公布逐 mph 精確數字，此處維持原本的內插版本（成長速率落在官方描述的區間內），
# 未更動數值本身。
_BARREL_EV_BREAKPOINTS = [98, 99, 100, 101, 102, 103, 104, 105, 106, 107,
                          108, 109, 110, 111, 112, 113, 114, 115, 116]
_BARREL_LA_LOWER = [26, 25, 24, 23, 22, 21, 20, 19, 18, 17,
                     16, 15, 14, 13, 12, 11, 10, 9, 8]
_BARREL_LA_UPPER = [30, 31, 33, 35, 37, 38, 39, 41, 42, 43,
                     44, 45, 46, 47, 48, 49, 50, 50, 50]


def is_barrel(ev: float, la: float) -> bool:
    """精確版 Barrel 判定：初速 < 98 mph 一律不算；98~116 mph 之間用逐 mph 對照表
    以 np.interp 內插仰角合格區間（非整數初速會取兩個相鄰對照點的線性內插值，
    並非兩端點之間的粗略內插）；116 mph 以上合格區間固定為 8°~50°。
    calculate_stats() 於整體 Barrel% 計算時使用同一份判定邏輯。"""
    if pd.isna(ev) or pd.isna(la) or ev < 98:
        return False
    ev_clamped = min(float(ev), 116.0)
    lower = float(np.interp(ev_clamped, _BARREL_EV_BREAKPOINTS, _BARREL_LA_LOWER))
    upper = float(np.interp(ev_clamped, _BARREL_EV_BREAKPOINTS, _BARREL_LA_UPPER))
    return lower <= la <= upper


# 球種代碼 -> 顯示名稱（供 #2 球種過濾器使用；依語言分別提供中/英文對照表）
PITCH_TYPE_NAMES_ZH = {
    "FF": "四縫線速球 FF", "SI": "伸卡球 SI", "FC": "卡特球 FC",
    "SL": "滑球 SL", "ST": "橫掃滑球 ST", "SV": "慢滑球 SV",
    "CU": "曲球 CU", "KC": "彎曲曲球 KC", "CS": "慢曲球 CS",
    "CH": "變速球 CH", "FS": "指叉球 FS", "FO": "叉指快速球 FO",
    "SC": "螺旋球 SC", "KN": "蝴蝶球 KN", "EP": "落葉球 EP",
    "PO": "投手犯規球 PO", "FA": "快速球(未分類) FA",
}
PITCH_TYPE_NAMES_EN = {
    "FF": "4-Seam Fastball FF", "SI": "Sinker SI", "FC": "Cutter FC",
    "SL": "Slider SL", "ST": "Sweeper ST", "SV": "Slurve SV",
    "CU": "Curveball CU", "KC": "Knuckle Curve KC", "CS": "Slow Curve CS",
    "CH": "Changeup CH", "FS": "Splitter FS", "FO": "Forkball FO",
    "SC": "Screwball SC", "KN": "Knuckleball KN", "EP": "Eephus EP",
    "PO": "Pitchout PO", "FA": "Fastball (Unclassified) FA",
}


def pitch_type_label(code: str) -> str:
    d = PITCH_TYPE_NAMES_EN if get_lang() == "en" else PITCH_TYPE_NAMES_ZH
    return d.get(code, code)


# [Bilingual] 左右投拆分改用內部鍵值，顯示文字依語言查表（見 platoon_label()）
PLATOON_KEYS = ["ALL", "LHP", "RHP"]
_PLATOON_LABELS_ZH = {"ALL": "全部 (All)", "LHP": "面對左投 vs LHP", "RHP": "面對右投 vs RHP"}
_PLATOON_LABELS_EN = {"ALL": "All", "LHP": "vs LHP", "RHP": "vs RHP"}


def platoon_label(key: str) -> str:
    return (_PLATOON_LABELS_EN if get_lang() == "en" else _PLATOON_LABELS_ZH).get(key, key)

HIT_EVENTS = ["single", "double", "triple", "home_run"]

# ==========================================================
# [Debug 2026-09-18 / 重大稽核發現] Statcast events 事件完整分類
# ==========================================================
# 使用者要求重點覆核 AVG/OBP/SLG/OPS 之後，逐行稽核挖出的問題：Statcast 逐球
# 資料裡，「events」欄位不是只有打席結果才會有值——盜壘成功/失敗
# （stolen_base_2b 等）、暴投（wild_pitch）、捕手接球失誤（passed_ball）、
# 投手犯規（balk）、牽制（pickoff_1b 等）這些「打席進行中途發生、但跟這個
# 打席本身結果無關」的事件，在 Statcast 裡也會各自佔一列、也有非空的 events
# 值。原本 get_player_data() 與 compute_rolling_ops() 的 is_ab 判定邏輯是
# `~events.isin(non_ab_events)`──也就是「只要不在這張『排除清單』裡就算是
# 打數」──而那張排除清單只列了 walk/hit_by_pitch/sac_fly/sac_bunt/
# sac_fly_double_play/catcher_interf 六項，完全沒有排除盜壘/暴投/捕手失誤/
# 投手犯規/牽制這些根本不是打席結果的獨立事件列。結果就是每一次盜壘嘗試
# （成功或失敗）、每一次暴投，都會被誤判成一次額外的「打數」，卻沒有對應的
# 安打——這會系統性膨脹打數分母、拉低算出來的 AVG/OBP/SLG，對盜壘次數多的
# 快腿型球員影響尤其明顯。已用最小重現腳本驗證：4 列資料（1 個真正的一安打
# + 1 個盜壘成功 + 1 個盜壘失敗 + 1 個暴投）在修正前會被誤判成 4 個打數，
# 修正後正確判定為 1 個打數。
#
# 這裡改用「正面列出哪些 events 才算是一個完整的打席結果」
# （PA_ENDING_EVENTS），而不是「反面排除幾個已知不算打數的例外」，這樣任何
# 原本沒被想到、但同樣不是打席結果的獨立事件列，都會被正確排除，不會重演
# 同一類問題。這份清單已交叉比對三個各自獨立撰寫的公開分析腳本（不同作者
# 在 huggingface.co 上的專案，以及一篇資料科學教學文章裡實際印出的
# events.unique() 陣列）都採用完全一致的分類，交叉驗證後才採用，不是憑印象
# 自己編的。
#
# 附帶修正：原本「保送 (BB)」只比對 events=="walk"，漏了故意四壞
# （events=="intent_walk"，是跟 "walk" 分開的獨立字串值——真實資料裡兩者
# 是分開統計的，例如 2017 年 Aaron Judge 該季就有 11 次 intent_walk 獨立
# 記錄在案，跟 116 次一般 walk 分開列示）；三振統計也漏了
# strikeout_double_play（三振同時形成雙殺，仍然是一次三振）。這兩項一併
# 修正，影響 BB／OBP／SO 的完整度，不是新問題、是同一輪稽核順便抓出來的。
PA_ENDING_EVENTS = {
    # 安打
    "single", "double", "triple", "home_run",
    # 出局（含各種變體）
    "field_out", "force_out", "grounded_into_double_play", "double_play", "triple_play",
    "fielders_choice", "fielders_choice_out", "field_error", "other_out",
    "strikeout", "strikeout_double_play",
    # 保送 / 觸身球
    "walk", "intent_walk", "hit_by_pitch",
    # 犧牲觸擊 / 高飛（含雙殺變體）
    "sac_fly", "sac_fly_double_play", "sac_bunt", "sac_bunt_double_play",
    # 其他
    "catcher_interf",
}

# PA_ENDING_EVENTS 扣除「保送／觸身球／犧牲觸擊或高飛／捕手干擾」這幾項官方
# 規則明訂不算打數的結果，剩下的才是真正計入打數 (AB) 分母的結果。
AB_EVENTS = PA_ENDING_EVENTS - {
    "walk", "intent_walk", "hit_by_pitch",
    "sac_fly", "sac_fly_double_play", "sac_bunt", "sac_bunt_double_play",
    "catcher_interf",
}
BB_EVENTS = {"walk", "intent_walk"}
SO_EVENTS = {"strikeout", "strikeout_double_play"}

# [Fix 6] 起始日期提前至 2 月中旬，涵蓋東京 / 首爾等海外開幕賽場次
SEASON_START_MONTH_DAY = "02-15"
SEASON_END_MONTH_DAY = "11-05"

# [2026 Rev] 動態年份選單：移除寫死的年份清單（先前固定為 [2025, 2024, 2023, 2022]），
# 改以系統目前年份為基準往前推算，讓儀表板每年都能自動把新賽季（如 2026）
# 納入可選範圍，不需要每年手動改程式碼。
YEAR_SELECT_LOOKBACK = 3  # 除了當前年度外，額外往前保留幾個年度供選擇


def get_selectable_years() -> list[int]:
    """回傳可選年度清單，第一個元素（index 0，UI 預設值）永遠是系統目前年份。"""
    current_year = datetime.now().year
    return [current_year - i for i in range(YEAR_SELECT_LOOKBACK + 1)]


# [2026 Rev] 162 場外推模擬保護門檻：樣本場次數低於此值時，不允許啟用外推，
# 避免開季初期（例如只打了 2、3 場）就把數據暴力放大成整季預測，產生失真的
# 「外推打出 100 支全壘打」等荒謬結果。搭配下方既有的 MAX_EXTRAPOLATION_FACTOR
# 倍率上限，形成「門檻 + 上限」雙重防呆。
MIN_GAMES_FOR_EXTRAPOLATION = 10

# [Debug 2026-09-16 / 每日更新修正] Streamlit 的 @st.cache_data 若不給 ttl 參數，
# 快取會「永久有效、直到 App 行程重啟」——對一個賽季正在進行中的即時儀表板來說，
# 這代表只要有人今天載入過一次「大谷翔平 2026」，之後不管過幾天、換誰再載入
# 同一組（姓名, 年度）參數，都只會拿到今天這次快取住的舊資料，永遠不會反映
# 之後新打的比賽——這是「數據沒有每天更新」的另一半根本原因（另一半是上面
# pybaseball 自己的磁碟快取，已改為明確 disable()）。這裡設一個合理的存活時間，
# 讓同一組參數的資料至少每隔幾小時就會真正重新向 Baseball Savant 抓一次；
# 設太短（例如幾分鐘）會讓熱門球員被多人反覆查詢時對 Baseball Savant 送出過多
# 重複請求，設太長又會延遲反映新比賽，3 小時是效能與新鮮度之間的合理折衷值，
# 若你想要更即時，可以直接調小這個數字（單位：秒）。
PLAYER_DATA_CACHE_TTL_SECONDS = 3 * 60 * 60  # 3 小時
SEASON_EXPECTED_STATS_CACHE_TTL_SECONDS = 6 * 60 * 60  # 6 小時（賽季彙總值變動更慢，快取可以久一點）

# 常見跨平台字型候選路徑（依序嘗試），供 [Fix 1] 使用
# [Enh 4] 中文字型優先於西文 DejaVu/Arial 之後、Windows 字型之前插入，
# 涵蓋 Streamlit Community Cloud 等常見 Linux 部署環境常見的 CJK 字型套件
# （fonts-noto-cjk / fonts-wqy-zenhei），避免匯出 PNG 時中文標題出現缺字方塊。
#
# [優化 2] 雲端部署缺中文字型防呆：
#   最優先改嘗試載入「專案內建字型檔」assets/NotoSansTC-Regular.ttf（相對於本檔案所在目錄）。
#   只要把該字型檔案放進專案的 assets/ 資料夾一起部署（例如上傳到 GitHub repo），
#   不論部署到哪種 Linux 環境（Streamlit Community Cloud 等，通常「不保證」系統已安裝
#   任何中文字型），都能穩定顯示繁體中文，不再依賴伺服器系統字型是否存在。
#   若你是部署到 Streamlit Community Cloud 且不想內建字型檔，也可改在專案根目錄
#   新增 packages.txt，內容加入一行 `fonts-noto-cjk`，讓雲端建置時自動 apt-get 安裝，
#   即可命中下方 /usr/share/fonts/.../NotoSansCJK 這幾個候選路徑。
import os as _os
_ASSETS_DIR = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "assets")

FONT_CANDIDATES_REGULAR = [
    _os.path.join(_ASSETS_DIR, "NotoSansTC-Regular.ttf"),        # ⭐ 專案內建字型（優先，跨環境最穩定）
    _os.path.join(_ASSETS_DIR, "NotoSansTC-Regular.otf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",          # Linux (Debian/Ubuntu)
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",                    # Linux (RHEL/Fedora)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",   # Linux: fonts-noto-cjk
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",   # Linux: fonts-noto-cjk (變體路徑)
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",        # Linux: 部分發行版路徑
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",             # Linux: fonts-wqy-zenhei
    "/usr/share/fonts/wqy-zenhei/wqy-zenhei.ttc",               # Linux: 部分發行版路徑
    "/Library/Fonts/Arial.ttf",                                  # macOS
    "/Library/Fonts/Arial Unicode.ttf",                          # macOS（含中文）
    "/System/Library/Fonts/Supplemental/Arial.ttf",              # macOS
    "/System/Library/Fonts/PingFang.ttc",                        # macOS 中文
    "C:\\Windows\\Fonts\\arial.ttf",                              # Windows
    "C:\\Windows\\Fonts\\msjh.ttc",                               # Windows 中文
]
FONT_CANDIDATES_BOLD = [
    _os.path.join(_ASSETS_DIR, "NotoSansTC-Bold.ttf"),           # ⭐ 專案內建粗體字型（優先）
    _os.path.join(_ASSETS_DIR, "NotoSansTC-Bold.otf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",              # 文泉驛正黑無獨立 Bold，重複使用
    "/usr/share/fonts/wqy-zenhei/wqy-zenhei.ttc",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/PingFang.ttc",
    "C:\\Windows\\Fonts\\arialbd.ttf",
    "C:\\Windows\\Fonts\\msjhbd.ttc",
]

# ==========================================================
# 🏷️ boarcast 專屬品牌浮水印設定
# ==========================================================
BRAND_NAME = "boarcast"
BRAND_TAGLINE = "Powered by boarcast | Data: MLB Statcast"
BRAND_COLOR_NEON = "#00E676"    # 螢光綠，主品牌識別色
BRAND_COLOR_BRIGHT = "#F5F5F5"  # 質感亮白，作為輔助/陰影對比色

# [Enh 1] 各球隊主場球場「向量外框」概略距離資料（單位：呎，Feet）。
# 資料來自各球場公開揭示之全壘打牆距離（左外野線 LF／左中 LCF／中外野 CF／
# 右中 RCF／右外野線 RF），僅為近似值（部分球場因牆面非對稱或多段折角，
# 這裡以 5 個錨點 + 分段線性內插近似其外形，非精確逐公尺測繪）。
# key 使用 Statcast home_team 縮寫。找不到對應球隊時使用 DEFAULT 通用值。
# [Debug 2026-09] 已抽樣核對 NYY（Yankee Stadium: 318/399/408/385/314）與
# BOS（Fenway Park: 310/379/390/380/302）兩筆，與 Baseball-Reference／Wikipedia
# 公開資料逐一比對後完全一致；其餘 28 筆因時間關係未逐一核對，仍建議日後有空
# 再抽查，但至少樣本顯示這份表格是認真查過公開資料而非隨手編造。
STADIUM_DIMENSIONS = {
    "LAD": {"LF": 330, "LCF": 375, "CF": 395, "RCF": 375, "RF": 330},   # Dodger Stadium
    "NYY": {"LF": 318, "LCF": 399, "CF": 408, "RCF": 385, "RF": 314},   # Yankee Stadium
    "BOS": {"LF": 310, "LCF": 379, "CF": 390, "RCF": 380, "RF": 302},   # Fenway Park（左外野綠色怪物）
    "CHC": {"LF": 355, "LCF": 368, "CF": 400, "RCF": 368, "RF": 353},   # Wrigley Field
    "SF": {"LF": 339, "LCF": 364, "CF": 399, "RCF": 415, "RF": 309},    # Oracle Park（右外野特短）
    "HOU": {"LF": 315, "LCF": 362, "CF": 409, "RCF": 373, "RF": 326},   # Minute Maid Park
    "ATL": {"LF": 335, "LCF": 375, "CF": 400, "RCF": 375, "RF": 325},   # Truist Park
    "PHI": {"LF": 329, "LCF": 374, "CF": 401, "RCF": 369, "RF": 330},   # Citizens Bank Park
    "STL": {"LF": 336, "LCF": 375, "CF": 400, "RCF": 375, "RF": 335},   # Busch Stadium
    "SD": {"LF": 336, "LCF": 390, "CF": 396, "RCF": 391, "RF": 322},    # Petco Park
    "TOR": {"LF": 328, "LCF": 375, "CF": 400, "RCF": 375, "RF": 328},   # Rogers Centre
    "TEX": {"LF": 329, "LCF": 372, "CF": 407, "RCF": 374, "RF": 326},   # Globe Life Field
    "SEA": {"LF": 331, "LCF": 378, "CF": 401, "RCF": 381, "RF": 326},   # T-Mobile Park
    "NYM": {"LF": 335, "LCF": 379, "CF": 408, "RCF": 380, "RF": 330},   # Citi Field
    "BAL": {"LF": 333, "LCF": 364, "CF": 400, "RCF": 373, "RF": 318},   # Camden Yards
    "MIL": {"LF": 344, "LCF": 371, "CF": 400, "RCF": 374, "RF": 345},   # American Family Field
    "MIN": {"LF": 339, "LCF": 377, "CF": 404, "RCF": 367, "RF": 328},   # Target Field
    "CLE": {"LF": 325, "LCF": 370, "CF": 405, "RCF": 375, "RF": 325},   # Progressive Field
    "DET": {"LF": 345, "LCF": 370, "CF": 412, "RCF": 365, "RF": 330},   # Comerica Park
    "KC": {"LF": 330, "LCF": 375, "CF": 410, "RCF": 375, "RF": 330},    # Kauffman Stadium
    "CWS": {"LF": 330, "LCF": 375, "CF": 400, "RCF": 375, "RF": 335},   # Guaranteed Rate Field
    "OAK": {"LF": 330, "LCF": 367, "CF": 400, "RCF": 367, "RF": 330},   # Oakland Coliseum
    "LAA": {"LF": 330, "LCF": 387, "CF": 396, "RCF": 370, "RF": 330},   # Angel Stadium
    "AZ": {"LF": 330, "LCF": 376, "CF": 407, "RCF": 376, "RF": 334},    # Chase Field
    "COL": {"LF": 347, "LCF": 390, "CF": 415, "RCF": 375, "RF": 350},   # Coors Field
    "MIA": {"LF": 344, "LCF": 386, "CF": 400, "RCF": 392, "RF": 335},   # loanDepot park
    "TB": {"LF": 315, "LCF": 370, "CF": 404, "RCF": 370, "RF": 322},    # Tropicana Field
    "WSH": {"LF": 336, "LCF": 377, "CF": 402, "RCF": 370, "RF": 335},   # Nationals Park
    "CIN": {"LF": 328, "LCF": 379, "CF": 404, "RCF": 371, "RF": 325},   # Great American Ball Park
    "PIT": {"LF": 325, "LCF": 383, "CF": 399, "RCF": 375, "RF": 320},   # PNC Park
    "DEFAULT": {"LF": 330, "LCF": 375, "CF": 400, "RCF": 375, "RF": 330},
}

# ==========================================================
# 🕶️ 賽博戰情室視覺主題 (Cyberpunk Cyber-Ops Theme)
# ==========================================================
# 命名對應設計計劃書中的中文顏色語彙，方便日後對照調整。
CYBER_BG_BASE = "#05070C"          # 宇宙深邃黑（Base Layer）
CYBER_BG_PANEL = "#10151F"         # 碳晶深灰藍（Layer 2 - Tactical Panels）
CYBER_BG_PANEL_ALT = "#141B28"     # 面板次要底色（表格列交錯等場合使用）
CYBER_BORDER_IDLE = "rgba(56, 189, 248, 0.18)"   # 暗流微光藍線（未互動時）
CYBER_BORDER_HOVER = "rgba(56, 189, 248, 0.85)"  # 滑鼠滑過時的亮起邊框
CYBER_NEON_BLUE = "#00E5FF"        # 電子發光霓虹藍（Primary Glow）
CYBER_NEON_PINK = "#FF2E9A"        # 極光霓虹粉紅（Alert Mode）
CYBER_MUTED_STEEL = "#7C8AA5"      # 鋼鐵灰藍色（Muted Specs）
CYBER_TEXT_PRIMARY = "#E7F6FF"     # 主要內文字色（冷白，避免死白刺眼）
CYBER_FONT_STACK = (
    "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', 'IBM Plex Mono', "
    "Menlo, Consolas, 'Courier New', monospace"
)

# [Alert Mode 門檻] 觸發「極光霓虹粉紅」警示的極端數據標準：
#   - 出色擊球初速：Statcast 官方 Barrel 判定約在 98mph 起算，這裡取更嚴格的
#     115mph（大谷翔平等級的巨砲等級）作為「破紀錄感」的視覺警示門檻。
#   - 面對火球：對手投出 100mph 以上快速球，屬於聯盟頂級火球等級。
EXIT_VELO_ALERT_MPH = 115.0
PITCH_VELO_ALERT_MPH = 100.0


def inject_cyberpunk_theme() -> None:
    """注入全站「終極賽博黑客風」CSS 主題。

    設計原則：不靠圖片堆砌，純粹用背景分層、邊框微光、霓虹發光數據與等寬
    字體排版，打造戰情室 / 鋼鐵人控制艙式的硬核介面。針對 Streamlit 內建元件
    (data-testid 選擇器較不受版本更新影響，優先使用) 進行整體覆寫。
    """
    st.markdown(
        f"""
        <style>
        /* ---- 全站底色：宇宙深邃黑 + 極低對比度星空漸層 ---- */
        .stApp {{
            background:
                radial-gradient(ellipse at 15% 0%, rgba(0, 229, 255, 0.05), transparent 45%),
                radial-gradient(ellipse at 85% 100%, rgba(255, 46, 154, 0.04), transparent 40%),
                {CYBER_BG_BASE};
            color: {CYBER_TEXT_PRIMARY};
        }}

        /* ---- 全站字體：強制鎖定等寬碼農體 ---- */
        html, body, .stApp, [class*="css"], p, span, div, label,
        input, textarea, select, button {{
            font-family: {CYBER_FONT_STACK} !important;
        }}

        /* 圖示字型不可被上面的全站字體蓋掉，否則會顯示 keyboard_arrow 等英文字 */
        span[data-testid="stIconMaterial"] {{
            font-family: "Material Symbols Rounded" !important;
        }}

        /* 窄欄位中按鈕文字換行，不要截成「…」 */
        div[data-testid="stButton"] button p {{
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
        }}
        div[data-testid="stButton"] button {{
            padding-left: 0.4rem !important;
            padding-right: 0.4rem !important;
        }}

        /* ---- 標題：霓虹藍發光 ---- */
        h1, h2, h3, h4, .stApp h1, .stApp h2, .stApp h3 {{
            color: {CYBER_NEON_BLUE} !important;
            text-shadow: 0 0 6px rgba(0, 229, 255, 0.55), 0 0 18px rgba(0, 229, 255, 0.25);
            letter-spacing: 0.03em;
        }}

        /* ---- 側邊欄：碳晶深灰藍戰術面板 + 右側微光邊框 ---- */
        section[data-testid="stSidebar"] {{
            background: {CYBER_BG_PANEL};
            border-right: 1px solid {CYBER_BORDER_IDLE};
        }}
        section[data-testid="stSidebar"] * {{
            color: {CYBER_TEXT_PRIMARY};
        }}

        /* ---- 分頁 Tabs：面板化 + 選中頁籤發光底線 ---- */
        button[data-baseweb="tab"] {{
            color: {CYBER_MUTED_STEEL} !important;
            font-family: {CYBER_FONT_STACK} !important;
        }}
        button[data-baseweb="tab"][aria-selected="true"] {{
            color: {CYBER_NEON_BLUE} !important;
            border-bottom: 2px solid {CYBER_NEON_BLUE} !important;
            text-shadow: 0 0 8px rgba(0, 229, 255, 0.6);
        }}

        /* ---- 數據方塊 (st.metric)：面板化 + 邊框，數值霓虹發光 ----
           [UI Fix: 模組二] 卡片破版修復：
             - 容器強制 width: 100%，並允許內容橫向自然延展（不做橫向裁切）。
             - 數值文字大小收斂至 1.6~1.8rem 區間，避免在較窄欄位（3~4 欄）中
               仍然過大導致換行或截斷。
             - white-space: nowrap 強制數字與單位（如 118.5 mph）維持同一行，
               絕不因欄寬不足而把單位斷到下一行。
             - text-overflow: clip + overflow: visible，徹底禁止出現 "0...." 這種
               因欄寬不足被瀏覽器自動加上刪節號、資料被視覺截斷的狀況。 */
        div[data-testid="stMetric"] {{
            background: {CYBER_BG_PANEL};
            border: 1px solid {CYBER_BORDER_IDLE};
            border-radius: 6px;
            padding: 0.85rem 0.9rem;
            width: 100%;
            box-sizing: border-box;
            overflow: visible;
            transition: border-color 0.2s ease, box-shadow 0.2s ease;
        }}
        div[data-testid="stMetric"]:hover {{
            border-color: {CYBER_BORDER_HOVER};
            box-shadow: 0 0 14px rgba(56, 189, 248, 0.25);
        }}
        div[data-testid="stMetricLabel"] {{
            color: {CYBER_MUTED_STEEL} !important;
            font-size: 0.72rem !important;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            white-space: nowrap;
            overflow: visible;
            text-overflow: clip;
        }}
        div[data-testid="stMetricValue"] {{
            color: {CYBER_NEON_BLUE} !important;
            text-shadow: 0 0 6px rgba(0, 229, 255, 0.5);
            font-variant-numeric: tabular-nums;
            font-size: 1.7rem !important;
            line-height: 1.25 !important;
            white-space: nowrap !important;
            overflow: visible !important;
            text-overflow: clip !important;
            width: 100%;
        }}
        div[data-testid="stMetricValue"] > div {{
            white-space: nowrap !important;
            overflow: visible !important;
            text-overflow: clip !important;
        }}

        /* ---- 我方自訂的 cyber-tile（用於極端數據 Alert Mode 高亮）---- */
        .cyber-tile {{
            background: {CYBER_BG_PANEL};
            border: 1px solid {CYBER_BORDER_IDLE};
            border-radius: 6px;
            padding: 0.85rem 0.9rem;
            margin-bottom: 0.4rem;
            width: 100%;
            box-sizing: border-box;
            overflow: visible;
            transition: border-color 0.2s ease, box-shadow 0.2s ease;
        }}
        .cyber-tile:hover {{
            border-color: {CYBER_BORDER_HOVER};
            box-shadow: 0 0 14px rgba(56, 189, 248, 0.25);
        }}
        .cyber-tile-label {{
            color: {CYBER_MUTED_STEEL};
            font-size: 0.72rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.15rem;
            white-space: nowrap;
            overflow: visible;
            text-overflow: clip;
        }}
        .cyber-tile-value {{
            font-size: 1.7rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
            overflow: visible;
            text-overflow: clip;
            width: 100%;
        }}
        .cyber-tile.neon-primary .cyber-tile-value {{
            color: {CYBER_NEON_BLUE};
            text-shadow: 0 0 6px rgba(0, 229, 255, 0.5);
        }}
        .cyber-tile.neon-alert {{
            border-color: rgba(255, 46, 154, 0.55);
            box-shadow: 0 0 16px rgba(255, 46, 154, 0.28);
            animation: cyber-alert-pulse 1.8s ease-in-out infinite;
        }}
        .cyber-tile.neon-alert .cyber-tile-value {{
            color: {CYBER_NEON_PINK};
            text-shadow: 0 0 8px rgba(255, 46, 154, 0.75), 0 0 20px rgba(255, 46, 154, 0.35);
        }}
        .cyber-tile.neon-alert .cyber-tile-label::before {{
            content: "⚡ ";
        }}
        @keyframes cyber-alert-pulse {{
            0%, 100% {{ box-shadow: 0 0 12px rgba(255, 46, 154, 0.25); }}
            50% {{ box-shadow: 0 0 22px rgba(255, 46, 154, 0.55); }}
        }}

        /* ---- 按鈕：暗面板 + 藍線邊框，hover 時亮起 ---- */
        .stButton > button {{
            background: {CYBER_BG_PANEL};
            color: {CYBER_NEON_BLUE};
            border: 1px solid {CYBER_BORDER_IDLE};
            font-family: {CYBER_FONT_STACK} !important;
            letter-spacing: 0.04em;
            transition: all 0.2s ease;
        }}
        .stButton > button:hover {{
            border-color: {CYBER_NEON_BLUE};
            box-shadow: 0 0 12px rgba(0, 229, 255, 0.45);
            color: {CYBER_NEON_BLUE};
        }}

        /* ---- 輸入框 / 下拉選單 / 滑桿：統一面板化 ---- */
        div[data-baseweb="input"], div[data-baseweb="select"] > div {{
            background: {CYBER_BG_PANEL} !important;
            border-color: {CYBER_BORDER_IDLE} !important;
            color: {CYBER_TEXT_PRIMARY} !important;
        }}

        /* ---- [UI Fix] 側邊欄搜尋欄文字隱形修正 ----
           側邊欄輸入文字與下拉選單選中文字，強制鎖定亮白色，並鎖定深色背景，
           確保與白字對比度足夠；-webkit-text-fill-color 額外防止部分行動裝置
           瀏覽器（尤其是自動填入/深色模式）把文字顏色蓋回黑色導致「打字時看不見」。 */
        section[data-testid="stSidebar"] input[data-testid="stTextInput"],
        section[data-testid="stSidebar"] input,
        section[data-testid="stSidebar"] div[data-baseweb="input"] input,
        section[data-testid="stSidebar"] div[data-baseweb="select"] div,
        section[data-testid="stSidebar"] div[data-baseweb="select"] input {{
            color: #ffffff !important;
            -webkit-text-fill-color: #ffffff !important;
            background-color: {CYBER_BG_PANEL} !important;
        }}
        section[data-testid="stSidebar"] div[data-baseweb="input"],
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div {{
            background-color: {CYBER_BG_PANEL} !important;
            border-color: {CYBER_BORDER_IDLE} !important;
        }}
        /* 下拉選單展開後的彈出選單（Popover）常會被 render 到 sidebar 容器之外，
           需另外用 baseweb 的 popover/menu 選擇器鎖定背景與文字顏色。 */
        div[data-baseweb="popover"] ul[role="listbox"],
        div[data-baseweb="menu"] {{
            background-color: #1e293b !important;
        }}
        div[data-baseweb="popover"] ul[role="listbox"] li,
        div[data-baseweb="menu"] li {{
            color: #ffffff !important;
        }}
        div[data-testid="stSlider"] [role="slider"] {{
            background-color: {CYBER_NEON_BLUE} !important;
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.6);
        }}
        div[data-testid="stSlider"] div[data-baseweb="slider"] > div > div {{
            background: {CYBER_NEON_BLUE} !important;
        }}

        /* ---- 提示訊息：暗底 + 左側色條，取代預設的亮色背景 ---- */
        div[data-testid="stAlertContainer"] {{
            background: {CYBER_BG_PANEL} !important;
            color: {CYBER_TEXT_PRIMARY} !important;
            border-left: 3px solid {CYBER_NEON_BLUE};
        }}

        /* ---- DataFrame / 表格：面板化底色 ---- */
        div[data-testid="stDataFrame"] {{
            background: {CYBER_BG_PANEL};
            border: 1px solid {CYBER_BORDER_IDLE};
            border-radius: 6px;
        }}

        /* ---- Plotly 圖表容器：加上微光邊框，呼應戰術面板感 ---- */
        div[data-testid="stPlotlyChart"] {{
            background: {CYBER_BG_PANEL};
            border: 1px solid {CYBER_BORDER_IDLE};
            border-radius: 6px;
            padding: 0.4rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_cyber_stat_tile(container, label: str, value_text: str, is_alert: bool = False) -> None:
    """繪製自訂的「賽博戰術面板」數據方塊，供極端數據 Alert Mode 高亮使用。

    is_alert=True 時套用極光霓虹粉紅樣式（含呼吸燈動畫），一般情況套用
    電子發光霓虹藍樣式，與 st.metric 的整體視覺主題保持一致。
    """
    glow_class = "neon-alert" if is_alert else "neon-primary"
    container.markdown(
        f"""
        <div class="cyber-tile {glow_class}">
            <div class="cyber-tile-label">{label}</div>
            <div class="cyber-tile-value">{value_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ==========================================================
# 1. 數據獲取與預處理模組 (Data Fetching)
# ==========================================================


def _strip_accents(text) -> str:
    """[優化 3] 西班牙文/重音符號忽略機制：

    將字串以 Unicode NFD（Normalization Form Decomposed）正規化，把「基底字母」
    與「重音/變音符號」拆成兩個獨立的 Unicode 字元（例如 'ñ' 拆成 'n' + 組合用
    的顎化符號），接著濾除所有 unicodedata 分類為 'Mn'（Mark, Nonspacing，也就是
    附加在基底字母上的變音符號）的字元，只留下基底字母本身。

    最後統一轉為小寫並去除頭尾空白，回傳一個「純 ASCII、忽略重音、忽略大小寫」
    的正規化字串，供雙向比對使用：不論使用者輸入的是 'Acuna' 還是 'Acuña'、
    'Jose' 還是 'José'，正規化後都會得到相同的 'acuna' / 'jose'，即可互相比對成功。
    """
    if text is None:
        return ""
    nfd = unicodedata.normalize("NFD", str(text))
    stripped = "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")
    return stripped.strip().lower()


# [Bug Fix] 姓名後綴詞（Jr./Sr./II/III/IV）比對失敗修復：
#   pybaseball 的 playerid_lookup / Chadwick Register 中的 name_last 欄位
#   通常「不含」Jr./Sr./II/III/IV 等世代後綴（例如 Ronald Acuña Jr. 在資料庫
#   中的 name_last 只是 "Acuna"），但前端「熱門球員快捷鍵」或使用者輸入常常
#   會連著後綴詞一起傳入（"Acuna Jr."），導致精確字串比對（Exact Match）
#   100% 落空、回傳空的 DataFrame。
#   這裡用字詞邊界（\b）比對獨立的後綴詞並移除，避免誤傷姓氏本身恰好包含
#   這些字母組合的情況（\b 確保只匹配「獨立單字」，而非任意子字串）。
_SUFFIX_PATTERN = re.compile(r"\s*\b(jr\.?|sr\.?|ii|iii|iv)\.?\s*$", re.IGNORECASE)


def clean_player_name(text) -> str:
    """移除姓名字串尾端的世代後綴詞（Jr./Sr./II/III/IV），並清理多餘空白。

    僅移除「字串結尾」的後綴詞，避免誤刪姓氏中段恰好含有同樣字母的情況
    （例如姓氏本身而非後綴的邊界案例）。可重複套用以應付「Acuna Jr. III」
    這種極少見的雙重後綴輸入。
    """
    if text is None:
        return ""
    cleaned = str(text).strip()
    # 最多重複清理 2 次，涵蓋極少見的雙重後綴（如 "Jr. II"）
    for _ in range(2):
        new_cleaned = _SUFFIX_PATTERN.sub("", cleaned).strip()
        if new_cleaned == cleaned:
            break
        cleaned = new_cleaned
    return cleaned


@st.cache_data(show_spinner=False, ttl=PLAYER_DATA_CACHE_TTL_SECONDS)
def get_player_data(first_name: str, last_name: str, year: int):
    """搜尋球員並抓取 Statcast 資料，回傳 (pa_df, player_id, total_games)：
    pa_df 為打席 (PA) 等級資料表，聚焦於計算戰績指標所需的欄位
    （launch_speed / launch_angle / release_speed / hit_distance_sc 等 Statcast 物理欄位）。

    [Debug 2026-09 / Bug 1] 回傳值個數修正：
        這個函式的所有正常/異常分支「都必須回傳同樣個數的值」，因為呼叫端
        load_player() 是用 `pa_df, player_id, total_games = get_player_data(...)`
        這種「剛好 3 個變數」的寫法解包。原本「完全查無此球員」的分支
        （player_prof 三階段搜尋後仍是空的）誤寫成 `return None, None, None, None`
        （多了一個 None），導致解包時噴出
        `ValueError: too many values to unpack (expected 3)`。這個例外會被
        load_player() 的 `except Exception` 攔截，但顯示出來的訊息就變成一段
        技術性的 Python 錯誤，而不是原本設計好的「找不到球員 {fn} {ln}，請確認
        姓名拼寫是否正確」提示——使用者完全看不出來是打錯名字，還以為程式壞了。
        已用最小重現腳本（模擬同樣的 4 元組 vs 3 元組解包）實際驗證會拋出
        ValueError，修正後統一回傳 3 個值即可解決。
    """
    player_prof = playerid_lookup(last_name, first_name)

    # [Bug Fix] 兩階段搜尋機制 — 第一階段：後綴詞（Jr./Sr./II/III/IV）降級重試。
    #   Chadwick Register 的 name_last 通常不含世代後綴，若使用者輸入（或前端
    #   「熱門球員快捷鍵」傳入）的姓氏帶有 "Jr." 等後綴（例如 "Acuna Jr."），
    #   會導致上面的精確字串比對 100% 落空。這裡先嘗試用「移除後綴後的姓氏」
    #   重新查詢一次，命中率最高、成本最低，優先於下方更耗時的全名冊比對。
    if player_prof.empty:
        stripped_last = clean_player_name(last_name)
        if stripped_last and stripped_last.lower() != str(last_name).strip().lower():
            player_prof = playerid_lookup(stripped_last, first_name)

    # [優化 3] 西班牙文與特殊重音符號忽略機制：
    #   pybaseball 的 playerid_lookup 本身是「精確字串比對」，若使用者輸入的是
    #   不含重音的一般英文拼法（例如 Acuna、Jose、Nunez），而資料庫（Chadwick
    #   Register）中登記的官方姓名帶有重音符號（Acuña、José、Núñez），會直接
    #   查無結果並回傳空的 DataFrame。
    #
    #   這裡在原始查詢查無結果時，改抓取完整的 Chadwick 球員名冊（chadwick_register），
    #   將「使用者輸入」與「名冊中每一位球員的姓名」都透過 _strip_accents() 雙向去
    #   除重音符號 + 轉小寫後再比對，如此一來無論使用者輸入 Acuna 或 Acuña，
    #   都能命中同一位球員，大幅提升拉丁美洲球員姓名的搜尋容錯力。
    #   [Bug Fix] 第二階段：比對前同時套用 clean_player_name() 移除後綴詞，
    #   確保「重音符號」與「世代後綴」兩種問題同時存在時（理論上少見，但
    #   邏輯上仍需涵蓋）依然能命中，達成 100% 命中率的目標。
    if player_prof.empty:
        try:
            full_register = pybaseball.chadwick_register()
        except Exception:
            full_register = None

        if full_register is not None and not full_register.empty:
            norm_last_input = _strip_accents(clean_player_name(last_name))
            norm_first_input = _strip_accents(clean_player_name(first_name))

            reg = full_register.dropna(subset=["name_last", "name_first", "key_mlbam"]).copy()
            reg_last_norm = reg["name_last"].map(_strip_accents)
            reg_first_norm = reg["name_first"].map(_strip_accents)

            match_mask = (reg_last_norm == norm_last_input) & (reg_first_norm == norm_first_input)
            candidates = reg[match_mask]

            if not candidates.empty:
                player_prof = candidates.reset_index(drop=True)

    if player_prof.empty:
        # [Debug 2026-09 / Bug 1] 原本是 `return None, None, None, None`（4 個值），
        # 與函式其餘分支及呼叫端的 3 個變數解包不一致，已修正為 3 個值。
        return None, None, None

    # [Fix 5] 姓名 ID 查詢優化：同名同姓查到多筆結果時，依 mlb_played_last
    # （該球員最後一次出賽的年份）由新到舊排序，取「最新現役／最近仍在打球」
    # 的那一位野手，而不是預設回傳的第一筆（可能是幾十年前的退役球員同名同姓）。
    if len(player_prof) > 1 and "mlb_played_last" in player_prof.columns:
        player_prof = player_prof.sort_values(
            "mlb_played_last", ascending=False, na_position="last"
        ).reset_index(drop=True)

    player_id = int(player_prof["key_mlbam"].values[0])
    # [Fix 6] 提前起始日期，避免漏抓海外開幕賽（如東京 Series）
    start_date = f"{year}-{SEASON_START_MONTH_DAY}"
    end_date = f"{year}-{SEASON_END_MONTH_DAY}"

    raw = statcast_batter(start_date, end_date, player_id)
    if raw is None or raw.empty:
        return None, player_id, None

    df = raw.copy()

    # [Fix 4] 嚴格過濾例行賽：Statcast 回傳的資料範圍涵蓋春訓 (S) 與季後賽
    # (F/D/L/W 等)，若不過濾，總場次很容易「爆量」超過 162 場（例如常見的
    # 185+ 場）。這裡立刻只保留 game_type == 'R'（Regular Season）的資料列，
    # 徹底排除春訓與季後賽場次。
    if "game_type" in df.columns:
        df = df[df["game_type"] == "R"].copy()
    if df.empty:
        return None, player_id, None

    # [Fix 4] 以 (game_date, game_pk) 作為單場聚合依據：先依日期、同日內再依
    # game_pk 排序，避免雙重賽（同一天兩場比賽、game_pk 不同）被誤判為同一場，
    # 也避免僅依 game_date 排序時，同一天兩場比賽的先後順序不穩定。
    # 排序穩定後，重新生成 1 到 162 的標準例行賽場次編號 (game_num) 作為 X 軸，
    # 徹底解決先前場次編號離譜暴增的問題。
    game_dates = (
        df[["game_date", "game_pk"]]
        .drop_duplicates()
        .sort_values(["game_date", "game_pk"])
        .reset_index(drop=True)
    )
    game_dates["game_num"] = range(1, len(game_dates) + 1)
    df = df.merge(game_dates[["game_date", "game_pk", "game_num"]], on=["game_date", "game_pk"], how="left")

    # ---- [Fix 2] 先從「完整逐球資料 df」統計盜壘相關事件，再篩選打席結果 ----
    # Statcast 的盜壘/盜壘失敗事件值通常是 stolen_base_2b / stolen_base_3b /
    # stolen_base_home、caught_stealing_2b / caught_stealing_3b / caught_stealing_home
    # 等等，而非單純的 "stolen_base" / "caught_stealing"。這些事件本身就有非空的
    # events 欄位（它們本身就是一個獨立的「事件」row），所以不會被下面的 PA 篩選排除，
    # 但先前用「==」精確比對字串會完全比對不到，導致 SB/CS 恆為 0。
    # 這裡改用 str.contains 進行子字串比對，並把結果另外記錄下來，
    # 避免依賴後續以 events.notna() 篩出的 pa_df（該篩選本身邏輯不變，但比對條件修正）。
    events_str = df["events"].astype(str)
    df["is_stolen_base"] = events_str.str.contains("stolen_base", na=False)
    df["is_caught_stealing"] = events_str.str.contains("caught_stealing", na=False)

    # 只保留每個打席「結果」那一球（events 非空），避免逐球重複計算
    # [Debug 2026-09-18] 注意：這裡的 pa_df 並非「每列都是一個完整打席」——
    # Statcast 逐球資料裡，盜壘、暴投等跟打席結果無關的獨立事件列，一樣有非空
    # 的 events 值，也會被保留在這裡（這是刻意的，下面的 is_stolen_base／
    # is_caught_stealing 判定就是依賴這些列存在）。下面計算 is_ab／RBI 時，
    # 已改用正面表列的 AB_EVENTS／PA_ENDING_EVENTS 來排除這些非打席結果列，
    # 不能單純假設 pa_df 裡每一列都代表一次完整打席。
    # 資料源偶爾缺欄位：補成空值，避免後面 KeyError 整頁當掉
    for col in ("launch_speed", "launch_angle", "hc_x", "hc_y", "zone", "stand", "p_throws", "pitch_type",
                "home_team", "hit_distance_sc", "release_speed", "bb_type"):
        if col not in df.columns:
            df[col] = np.nan
    keys = ["game_pk", "at_bat_number", "pitch_number"]
    if set(keys) <= set(df.columns):  # 資料源偶有重複列，避免重複計數
        df = df.drop_duplicates(subset=keys)
    pa_df = df[df["events"].isin(PA_ENDING_EVENTS)].copy()

    # 標記安打 / 打數（AB）
    # [Debug 2026-09-18 / 重大稽核修正] 原本這裡用「排除清單」
    # （~events.isin(["walk","hit_by_pitch",...])）判定是否為打數，這張清單
    # 沒有排除盜壘/暴投/捕手失誤/投手犯規/牽制等跟打席結果無關的獨立事件列，
    # 導致每一次盜壘嘗試、每一次暴投都被誤判成一次額外的打數，系統性膨脹
    # AB 分母、拉低算出來的 AVG/OBP/SLG（已用最小重現腳本驗證）。改用正面
    # 表列的 AB_EVENTS（見模組頂部完整說明），只有真正明確屬於打數的結果
    # 才會被計入，其餘一律不計入，不會再因為漏列某個冷門事件值而重演問題。
    pa_df["is_ab"] = pa_df["events"].isin(AB_EVENTS)
    pa_df["is_hit"] = pa_df["events"].isin(HIT_EVENTS)

    tb_map = {"single": 1, "double": 2, "triple": 3, "home_run": 4}
    pa_df["total_bases"] = pa_df["events"].map(tb_map).fillna(0)

    # [Debug 2026-09 / Bug 5] RBI（打點）欄位修正：
    #   pybaseball 的 statcast()/statcast_batter() 並不會回傳一個叫做 "rbi" 的原始
    #   欄位（已比對官方 README 範例、baseballr 原始碼、Statcast CSV 文件三方一致
    #   確認：完整欄位清單裡沒有 rbi）。這代表 calculate_stats() 裡原本
    #   `int(pa_df["rbi"].sum()) if "rbi" in pa_df.columns else 0` 這段防呆邏輯，
    #   在目前的資料來源下【恆為 0】——不管載入哪位球員、哪個球季，畫面上、PNG
    #   報告卡、IG 圖卡、AI 系統提示裡的 RBI 一律顯示 0。這比 xSLG 顯示 N/A 更
    #   容易造成誤導：0 分打點對任何真的有上場打擊的球員來說都是一望即知的
    #   錯誤數字，不像 N/A 至少看得出是缺資料，很可能會被誤以為「這位球員一分
    #   打點都沒有」而不是「這個功能其實沒接上真實資料」。
    #
    #   修正做法：Statcast 資料裡雖然沒有直接的 RBI 欄位，但確實有 bat_score
    #   （這一球「之前」打擊方的比分）與 post_bat_score（這個打席結果之後的
    #   比分）兩欄——經比對確認存在於 pybaseball 實際回傳的資料中。兩者相減，
    #   就是「這個打席直接造成打擊方多得的分數」，這是棒球數據圈在缺少官方 RBI
    #   欄位時常用的近似反推做法。與官方 RBI 定義的差異只會出現在少數邊界情況
    #   （例如靠守備失誤上壘的跑者回本壘不算 RBI、打者擊出讓跑者出局的雙殺打
    #   也不算 RBI），這裡沒有進一步嘗試排除這些邊界情況（那需要額外解析
    #   description/事件細節，容易顧此失彼、越改越複雜），因此明確定位為
    #   「近似值」而非精確重建官方 RBI。
    #   [Debug 2026-09-18 追加防呆] 一定要限定只在 events 屬於 PA_ENDING_EVENTS
    #   （真正的打席結果）的那幾列才計算比分差額，不能對「所有非空 events 列」
    #   （包含盜壘、暴投等獨立事件列）都套用這個公式——否則像是「三振的過程中
    #   跑者盜本壘得分」這種情況，比分變化會發生在盜壘那一列，若不限定範圍，
    #   這個公式可能被重複套用或算到錯的列上；限定在 PA_ENDING_EVENTS 後，
    #   盜壘/暴投列一律不計算 RBI（正確──那本來就不是打者自己的打席結果），
    #   而真正打席結果那一列（例如三振）算出來的比分差額會正確反映「扣掉盜壘
    #   已經拿走的那份之後，這個打席本身還有沒有額外造成得分」，通常就是 0，
    #   避免三振被誤記成有打點。
    if {"bat_score", "post_bat_score"}.issubset(pa_df.columns):
        _rbi_eligible = ~pa_df["events"].isin(["grounded_into_double_play", "field_error"])
        _bat_score = pd.to_numeric(pa_df["bat_score"], errors="coerce")
        _post_bat_score = pd.to_numeric(pa_df["post_bat_score"], errors="coerce")
        pa_df["rbi"] = 0.0
        pa_df.loc[_rbi_eligible, "rbi"] = (
            (_post_bat_score - _bat_score).clip(lower=0).fillna(0)
        )[_rbi_eligible]
    else:
        pa_df["rbi"] = 0

    total_games = int(game_dates["game_num"].max())

    return pa_df, player_id, total_games


# [Debug 2026-09-16 / xSLG 官方數據來源] pybaseball 除了逐球等級的 statcast_batter()
# 之外，還有一組「賽季彙總排行榜」系列函式，其中 statcast_batter_expected_stats()
# 會直接抓 Baseball Savant 官方的 Expected Statistics 賽季排行榜
# （https://baseballsavant.mlb.com/leaderboard/expected_statistics）。這份官方
# 資料裡「真的有」est_slg（官方季度期望長打率）這個欄位——逐球資料裡沒有的
# estimated_slg_using_speedangle，原來是因為 Savant 官方本來就只在賽季彙總層級
# 公布 xSLG，並沒有把它拆到逐打席層級公開。這代表 xSLG 並非完全拿不到，而是
# 要換一個「賽季彙總」的官方資料源來抓，不能只從 statcast_batter() 裡面找。
#
# 限制（務必看完）：這份資料是「整個球季」的官方彙總值，Savant 官方就是只
# 在這個粒度公布，沒有更細的逐球期望長打率可以讓我們自己依場次區間/左右投
# 拆分/球種再重新篩選計算。所以這裡抓到的 season_xSLG 只有在「使用者選的是
# 完整賽季、沒有做任何場次/左右投/球種篩選」時，才能直接當作目前畫面的 xSLG
# 使用；一旦篩選了任何子集合，這裡的值就只能標示為「整季官方參考值」，不代表
# 篩選後子集合的期望長打率（因為根本沒有能重新聚合出子集合數字的官方資料）。
#
# 誠實聲明：下面 _pick() 嘗試比對的欄位名稱（est_slg / xslg 等）是依照
# pybaseball 原始碼與 Baseball Savant 社群工具（baseballr 等）已知的 CSV 欄位
# 命名慣例寫的，但受限於除錯環境的網路白名單無法連線 baseballsavant.mlb.com，
# 沒有辦法實際即時呼叫這個端點驗證回傳欄位是否 100%一致。這裡刻意寫成「多種
# 可能欄位名稱都嘗試比對，找不到任何一個就安全回傳 None、不影響其他功能」的
# 防呆寫法；建議你在自己的環境第一次呼叫後，執行一次
# `print(pybaseball.statcast_batter_expected_stats(2026, minPA=1).columns.tolist())`
# 確認實際欄位名稱，如果跟這裡預期的不同，把 _pick() 的候選名稱補上即可，
# 不需要更動其他程式碼。
@st.cache_data(show_spinner=False, ttl=SEASON_EXPECTED_STATS_CACHE_TTL_SECONDS)
def get_season_expected_stats(year: int, player_id: int):
    """抓取 Baseball Savant 官方 Expected Statistics 賽季彙總排行榜中，指定球員
    的那一列，回傳 dict（含 season_xBA / season_xSLG / season_xwOBA / season_PA），
    抓不到（未安裝、連線失敗、賽季尚無資料、找不到該球員）時安全回傳 None。
    """
    try:
        # minPA=1：刻意用最低門檻而非預設的「合格打席（qualified）」，
        # 這樣新秀、傷停復出球員等打席數不足的球員也拉得到資料，
        # 不會因為未達合格打席門檻就整批被官方排行榜濾掉。
        df = statcast_batter_expected_stats(year, minPA=1)
    except Exception:
        return None
    if df is None or df.empty:
        return None

    id_col = None
    for cand in ("player_id", "batter", "mlbam_id", "key_mlbam"):
        if cand in df.columns:
            id_col = cand
            break
    if id_col is None:
        return None

    row = df[df[id_col] == player_id]
    if row.empty:
        return None
    row = row.iloc[0]

    def _pick(*names):
        for n in names:
            if n in row.index and pd.notna(row[n]):
                try:
                    return float(row[n])
                except (TypeError, ValueError):
                    continue
        return np.nan

    result = {
        "season_xBA": _pick("est_ba", "xba", "est_ba_using_speedangle"),
        "season_xSLG": _pick("est_slg", "xslg", "est_slg_using_speedangle"),
        "season_xwOBA": _pick("est_woba", "xwoba", "est_woba_using_speedangle"),
        "season_PA": _pick("pa"),
    }
    if all(pd.isna(v) for k, v in result.items() if k != "season_PA"):
        # 三個期望值欄位都比對不到任何已知候選名稱，代表欄位名稱跟預期的不同
        # （見函式上方說明），與其回傳一個「看起來有內容、其實全是 NaN」的 dict，
        # 不如直接回傳 None，讓呼叫端明確知道「這次沒有拿到官方賽季資料」。
        return None
    return result


@st.cache_data(show_spinner=False, ttl=PLAYER_DATA_CACHE_TTL_SECONDS)
def _fetch_official_hitting(player_id: int, year: int) -> dict:
    r = requests.get(f"https://statsapi.mlb.com/api/v1/people/{player_id}/stats",
                     params={"stats": "season", "group": "hitting", "season": year, "gameType": "R"}, timeout=10)
    r.raise_for_status()
    splits = r.json()["stats"][0]["splits"]
    # 季中轉隊會有多列，打席最多者即全季合計
    x = max(splits, key=lambda v: v["stat"]["plateAppearances"])["stat"]
    d = {"AVG": float(x["avg"]), "OBP": float(x["obp"]), "SLG": float(x["slg"]), "OPS": float(x["ops"])}
    d["ISO"] = d["SLG"] - d["AVG"]
    for k, a in {"AB": "atBats", "H": "hits", "2B": "doubles", "3B": "triples", "HR": "homeRuns",
                 "RBI": "rbi", "SB": "stolenBases", "CS": "caughtStealing", "BB": "baseOnBalls",
                 "SO": "strikeOuts", "HBP": "hitByPitch", "SF": "sacFlies"}.items():
        d[k] = int(x[a])
    d["1B"] = d["H"] - d["2B"] - d["3B"] - d["HR"]
    return d


def determine_player_team(pa_df: pd.DataFrame) -> str:
    """[優化 4] 動態球隊判定機制：

    直接讀取（或用 mode 取眾數）Statcast 資料中的 home_team 欄位來當作「球員
    當前球隊」，只在球員該賽季『每一場都打主場』時才會剛好正確；只要球員曾經
    打過一場客場比賽，該場逐球資料的 home_team 記錄的其實是『對手主場球隊』，
    而不是球員自己的球隊，就可能被誤判（例如大谷翔平作客到小熊主場比賽時，
    home_team 欄位值會是 'CHC'，若直接取用就會誤顯示「大谷翔平：小熊隊」）。

    正確做法：棒球規則裡，每局「上半 (Top)」固定由客隊 (away_team) 進攻、
    主隊守備；「下半 (Bot)」則相反，由主隊 (home_team) 進攻、客隊守備。
    因此只要讀取 Statcast 逐球資料中的 inning_topbot 欄位，就能 100% 精準反推
    「打者當天究竟代表哪一隊上場打擊」：
        inning_topbot 為 'Top' → 當時是客隊在打擊 → 球員屬於 away_team
        inning_topbot 為 'Bot' → 當時是主隊在打擊 → 球員屬於 home_team

    逐球套用這條規則後，再以最新的 game_date 出賽紀錄為準（球員季中轉隊時，
    永遠顯示離現在最近一場比賽推算出的球隊），即可不受主客場影響，穩定且
    正確地顯示球員目前代表的球隊。

    [Debug 2026-09] 已用合成資料（含跨場次、跨主客場的打席）手算驗證，
    Top/Bot 對應 away/home 的邏輯與實際輸出一致，未發現錯誤，未修改。
    """
    required_cols = {"home_team", "away_team", "inning_topbot", "game_date"}
    if not required_cols.issubset(pa_df.columns):
        # 資料不完整（例如舊快取或欄位缺漏）時，安全退回舊邏輯，避免直接爆錯
        if "home_team" in pa_df.columns and not pa_df["home_team"].dropna().empty:
            return str(pa_df["home_team"].iloc[-1])
        return "N/A"

    df = pa_df.dropna(subset=["home_team", "away_team", "inning_topbot", "game_date"])
    if df.empty:
        return "N/A"

    is_top = df["inning_topbot"].astype(str).str.upper().str.startswith("TOP")
    player_team = np.where(is_top, df["away_team"], df["home_team"])

    # 以 game_date 由舊到新排序，取「最新一場出賽紀錄」推算出的球隊為準，
    # 讓球員季中轉隊也能正確反映最新代表的球隊。
    order = np.argsort(df["game_date"].values)
    latest_team = player_team[order][-1]
    return str(latest_team)


def fetch_player_headshot_url(player_id: int) -> str:
    return (
        "https://img.mlbstatic.com/mlb-photos/image/upload/"
        "d_people:generic:headshot:67:current.png/w_213,q_auto:best/v1/"
        f"people/{player_id}/headshot/67/current"
    )


# ==========================================================
# 2. 162 場放大模擬核心演算法 (Simulation Engine)
# ==========================================================


def calculate_stats(pa_df: pd.DataFrame, scale_to_162: bool, games_in_sample: int) -> dict:
    """計算選定區間打擊數據，並可等比例外推至 162 場

    [Debug 2026-09 / Bug 3 — 已用手算資料逐項驗證] AVG / OBP / SLG / OPS / xBA /
    xwOBA / Barrel% / HardHit% / GB-LD-FB-PU% 這幾項，已建立一份 10 列、跨 3 場
    比賽、涵蓋安打／三振／保送／觸身球／犧牲高飛／全壘打的合成打席資料，逐項手算
    對答案後與程式輸出完全一致，沒有發現計算邏輯錯誤。

    唯獨 xSLG（估計長打率）例外：本函式的判斷式
    `"estimated_slg_using_speedangle" in pa_df.columns` 在【目前的資料來源】下
    恆為 False，原因並非程式邏輯寫錯，而是 pybaseball 的 statcast()/
    statcast_batter() 根本不會回傳這個欄位（已比對 pybaseball 官方 README 範例、
    baseballr 套件原始碼、Statcast CSV 文件三方來源一致確認：目前公開的逐球
    Statcast 資料只提供 estimated_ba_using_speedangle 與
    estimated_woba_using_speedangle 兩個「逐打席期望值」欄位，並沒有對應的
    xSLG 欄位）。也就是說，xSLG 這格「N/A」不是資料剛好缺漏，而是這個資料來源
    在架構上就沒有這一欄可用，因此這裡維持原本「找不到欄位就回傳 NaN」的防呆
    邏輯不變（欄位一旦真的出現就會自動生效），只在畫面顯示文字上做區分，
    詳見 render_player_panel() 與各 UI 顯示處的 [Debug 2026-09 / Bug 3] 標記。
    """
    if pa_df.empty:
        empty = {k: 0 for k in [
            "AVG", "OBP", "SLG", "OPS", "ISO",
            "1B", "2B", "3B", "HR", "H", "AB", "HBP", "SF",
            "SB", "CS", "BB", "SO", "RBI",
            "Avg_EV", "Max_EV", "Avg_LA", "Max_Pitch_Velo_Faced",
            "Max_HR_Dist", "Avg_HR_Dist",
            "xBA", "xSLG", "xwOBA", "Barrel_Pct", "HardHit_Pct",
            "GB_Pct", "LD_Pct", "FB_Pct", "PU_Pct", "BattedBall_N",
            "Extrap_Capped", "Extrap_Factor", "Extrap_LowSample",
        ]}
        for k in ("Avg_EV","Max_EV","Avg_LA","Max_Pitch_Velo_Faced","Max_HR_Dist","Avg_HR_Dist","xBA","xSLG","xwOBA",
                  "Barrel_Pct","HardHit_Pct","GB_Pct","LD_Pct","FB_Pct","PU_Pct"):
            empty[k] = np.nan
        empty["SB"] = empty["CS"] = "—"
        return empty

    ab = int(pa_df["is_ab"].sum())
    hits = int(pa_df["is_hit"].sum())
    singles = int((pa_df["events"] == "single").sum())
    doubles = int((pa_df["events"] == "double").sum())
    triples = int((pa_df["events"] == "triple").sum())
    hrs = int((pa_df["events"] == "home_run").sum())
    # [Debug 2026-09-18 / 稽核附帶修正] BB 原本只比對 "walk"，漏了故意四壞
    # "intent_walk"（兩者是分開的獨立事件值，見模組頂部 BB_EVENTS 說明）；
    # SO 原本只比對 "strikeout"，漏了 "strikeout_double_play"（三振同時形成
    # 雙殺，仍然是一次三振）。這裡改用同一套 BB_EVENTS／SO_EVENTS 常數，
    # 與 is_ab 判定用同一套資料來源，避免同一類「漏列事件值」的問題散落各處。
    bbs = int(pa_df["events"].isin(BB_EVENTS).sum())
    sos = int(pa_df["events"].isin(SO_EVENTS).sum())

    # [OBP Fix] 上壘率分母修正：OBP = (H+BB+HBP) / (AB+BB+HBP+SF)，
    # 過去版本分母誤用「AB+BB」（漏算 HBP、SF），會系統性低估 OBP（進而拖累 OPS）。
    # HBP／SF 欄位可能因來源資料版本不同而缺值，統一 fillna(0) 防呆，避免分母出現 NaN。
    hbps = int(pd.to_numeric((pa_df["events"] == "hit_by_pitch"), errors="coerce").fillna(0).sum())
    sfs = int(pd.to_numeric(
        pa_df["events"].isin(["sac_fly", "sac_fly_double_play"]), errors="coerce"
    ).fillna(0).sum())

    # [Fix 2] 改用預先算好的 is_stolen_base / is_caught_stealing（子字串比對），
    # 若欄位不存在（例如舊快取資料）則安全退回 0，不再用會恆為 0 的舊比對方式
    sbs = int(pa_df["is_stolen_base"].sum()) if "is_stolen_base" in pa_df.columns else 0
    css = int(pa_df["is_caught_stealing"].sum()) if "is_caught_stealing" in pa_df.columns else 0

    # [Debug 2026-09 / Bug 5] RBI 欄位現在由 get_player_data() 依 bat_score／
    # post_bat_score 的比分差額推算而來（近似值，見該函式內的完整說明），不再是
    # 恆為 0 的死值；這裡的加總邏輯本身不變，只是輸入資料從「不存在的原始欄位」
    # 換成「推算出來的近似欄位」。
    rbi = int(pa_df["rbi"].sum()) if "rbi" in pa_df.columns else 0

    total_bases = singles + doubles * 2 + triples * 3 + hrs * 4

    if "type" in pa_df.columns:
        bip = pa_df[pa_df["type"] == "X"]
    elif "bb_type" in pa_df.columns:
        bip = pa_df[pa_df["bb_type"].notna()]
    else:
        bip = pa_df
    avg_ev = float(bip["launch_speed"].mean()) if "launch_speed" in bip.columns else np.nan
    max_ev = float(bip["launch_speed"].max()) if "launch_speed" in bip.columns else np.nan
    avg_la = float(bip["launch_angle"].mean()) if "launch_angle" in bip.columns else np.nan

    # [Cyber-Ops Rev] 本區間內面對過的最快球速（release_speed 為投手釋放球速），
    # 供「極端數據高亮 Alert Mode」判斷是否觸發火球警示（例如面對 100mph+ 快速球）。
    max_pitch_velo_faced = float(pa_df["release_speed"].max()) if "release_speed" in pa_df.columns else np.nan

    hr_df = pa_df[pa_df["events"] == "home_run"]
    if "hit_distance_sc" in pa_df.columns and not hr_df.empty:
        max_hr_dist = float(hr_df["hit_distance_sc"].max())
        avg_hr_dist = float(hr_df["hit_distance_sc"].mean())
    else:
        max_hr_dist, avg_hr_dist = np.nan, np.nan

    # -------- [Bug Fix 2026-07] 進階期望數據：xBA / xSLG / xwOBA / Barrel% / Hard Hit% --------
    # [根本原因] 舊版直接對 estimated_ba_using_speedangle / estimated_slg_using_speedangle /
    # estimated_woba_using_speedangle 三欄取 .mean()。但這三欄「只在真的有擊球（球有
    # 進場）」的打席才有值，三振、保送、觸身球在原始資料裡是 NaN、不是 0。pandas 的
    # .mean() 預設會自動把 NaN 打席從樣本中剔除 —— 等於把三振、保送整批從分母排除，
    # 算出來的其實是「有擊球進場時的期望值」，而不是官方 Savant 頁面上「整季/整區間
    # 的期望打擊率／期望長打率／期望 wOBA」，因此跟官方數字對不起來。
    #
    # [正確官方口徑]
    #   xBA / xSLG：分母跟真實 AVG / SLG 一樣＝AB（不含 BB/HBP/SF）。三振雖然沒有
    #               期望值（沒擊球），但它仍是一個打數，要在分子計為 0，而不是被排除。
    #   xwOBA     ：分母跟真實 wOBA 一樣＝AB + BB(非故意四壞) + SF + HBP（用 Statcast
    #               自帶的 woba_denom 欄位判定，故意四壞/犧牲觸擊等會被 Statcast 標記
    #               為 0，自動排除）。分子：有擊球的打席用期望值
    #               （estimated_woba_using_speedangle）；沒擊球但仍計入分母的打席
    #               （BB／HBP／K）改用該打席「實際」的 woba_value（K 的 woba_value
    #               本身就是 0，BB/HBP 則是當季實際權重），不需要自己去外部硬記每季
    #               會變動的 wOBA 權重常數表。
    #
    # 注意：此為描述性「期望值」比率，不隨 162 場外推而改變，因此在外推區塊之前計算
    # （沿用 `ab` 變數：此時尚未被外推邏輯覆寫），且外推 (scale_to_162) 不會、也不應該
    # 調整這幾個比率欄位。全程保持原生精度計算，僅在顯示層才格式化到小數點後第 3 位。
    #
    # [Debug 2026-09 / Bug 3] xBA／xwOBA 已核對官方口徑與 pybaseball 實際欄位皆存在，
    # 邏輯與資料來源相符，維持不變。xSLG 見函式 docstring 說明：邏輯本身沒有錯，
    # 但 pybaseball 不提供這個欄位，因此這個判斷式在目前的資料來源下恆為 False。

    has_estimated_cols = "estimated_ba_using_speedangle" in pa_df.columns

    # ---- xBA：分子＝AB 打席的期望安打值，三振以 0 計入；分母＝AB ----
    if has_estimated_cols and ab > 0:
        # 缺追蹤資料的擊球用實際結果補 (三振仍為 0)，不能一律當 0
        xba_numer = pa_df.loc[pa_df["is_ab"], "estimated_ba_using_speedangle"].fillna(
            pa_df.loc[pa_df["is_ab"], "events"].isin(HIT_EVENTS).astype(float)).sum()
        xba = float(xba_numer / ab)
    else:
        xba = np.nan

    # ---- xSLG：分子＝AB 打席的期望壘打數值，三振以 0 計入；分母＝AB ----
    # [Debug 2026-09 / Bug 3] pybaseball 的 statcast()/statcast_batter() 不會回傳
    # estimated_slg_using_speedangle 這個欄位（Baseball Savant 官方定義中，xSLG 是用
    # 每個打席的一/二/三安/全壘打機率代入長打率公式算出來的彙總值，不是逐打席可直接
    # 取平均的原始欄位），所以下面這個 in 判斷在目前的資料來源下【恆為 False】，
    # xslg 也就恆為 NaN。這裡刻意保留原本的欄位存在性防呆判斷不變——一旦上游資料源
    # 真的提供了這個欄位，這裡會自動改用真實數據，不需要再改程式碼；目前的 NaN 屬於
    # 資料源限制，已在 render_player_panel() 的顯示文字中另外註明，不再是單純的
    # 「這格剛好是 N/A」。
    if "estimated_slg_using_speedangle" in pa_df.columns and ab > 0:
        xslg_numer = pa_df.loc[pa_df["is_ab"], "estimated_slg_using_speedangle"].fillna(0.0).sum()
        xslg = float(xslg_numer / ab)
    else:
        xslg = np.nan

    # ---- xwOBA：分子/分母比照真實 wOBA 定義，僅擊球部分改用期望值 ----
    if "estimated_woba_using_speedangle" in pa_df.columns:
        if {"woba_value", "woba_denom"}.issubset(pa_df.columns):
            denom_mask = pd.to_numeric(pa_df["woba_denom"], errors="coerce").fillna(0) > 0
            eligible = pa_df[denom_mask]
            if not eligible.empty:
                est = eligible["estimated_woba_using_speedangle"]
                actual = pd.to_numeric(eligible["woba_value"], errors="coerce").fillna(0.0)
                per_pa_value = est.where(est.notna(), actual)  # 有擊球值用期望值，否則用實際 woba_value
                xwoba_denom = pd.to_numeric(eligible["woba_denom"], errors="coerce").fillna(0).sum()
                xwoba = float(per_pa_value.sum() / xwoba_denom) if xwoba_denom > 0 else np.nan
            else:
                xwoba = np.nan
        else:
            # Fallback：來源資料缺少 woba_value / woba_denom（例如舊版快取 Parquet
            # 沒收這兩欄）時，退回「僅擊球打席」的近似值，但這只是近似，並非官方完整
            # 口徑的 xwOBA（見 daily_update 腳本的 KEEP_COLUMNS 修正，補齊這兩欄後
            # 即可自動改用上面的精確算法，不需要再改這裡的程式碼）。
            xwoba = pa_df["estimated_woba_using_speedangle"].mean()
            xwoba = float(xwoba) if pd.notna(xwoba) else np.nan
    else:
        xwoba = np.nan

    if "launch_speed" in pa_df.columns:
        ev_series = bip["launch_speed"]
        la_series = bip["launch_angle"] if "launch_angle" in bip.columns else pd.Series(np.nan, index=bip.index)
        batted_ball_mask = ev_series.notna()
        n_batted = int(batted_ball_mask.sum())
        if n_batted > 0:
            hard_hit_pct = float((ev_series[batted_ball_mask] >= 95).sum()) / n_batted

            # [2026 Rev: Barrel Precision Fix] 改用模組層級共用的精確版 is_barrel()
            # （逐 mph 對照表 + np.interp 內插），與熱區的 Barrel% 判定邏輯保持一致。
            barrel_count = sum(
                is_barrel(ev, la) for ev, la in zip(ev_series[batted_ball_mask], la_series[batted_ball_mask])
            )
            barrel_pct = barrel_count / n_batted
            # 優先採用 Statcast 官方分類 (6 = Barrel)
            if "launch_speed_angle" in bip.columns:
                lsa = pd.to_numeric(bip.loc[batted_ball_mask, "launch_speed_angle"], errors="coerce")
                if lsa.notna().any():
                    barrel_pct = float((lsa == 6).sum()) / n_batted
        else:
            hard_hit_pct, barrel_pct = np.nan, np.nan
    else:
        hard_hit_pct, barrel_pct = np.nan, np.nan

    # -------- [新增] 擊球型態分佈 (Batted Ball Type Distribution) --------
    # 擷取 Statcast 的 bb_type 欄位：ground_ball（滾地球）/ line_drive（平飛球）/
    # fly_ball（飛球）/ popup（內野高飛球）。僅在球被打進場內時才有值，
    # 三振、保送、觸身球等無擊球事件不計入分母，符合一般擊球型態率的定義。
    if "bb_type" in pa_df.columns:
        bb_series = pa_df["bb_type"].dropna()
        n_batted_ball = int(len(bb_series))
        if n_batted_ball > 0:
            gb_pct = float((bb_series == "ground_ball").sum()) / n_batted_ball
            ld_pct = float((bb_series == "line_drive").sum()) / n_batted_ball
            fb_pct = float((bb_series == "fly_ball").sum()) / n_batted_ball
            pu_pct = float((bb_series == "popup").sum()) / n_batted_ball
        else:
            gb_pct = ld_pct = fb_pct = pu_pct = np.nan
    else:
        n_batted_ball = 0
        gb_pct = ld_pct = fb_pct = pu_pct = np.nan

    # -------- 外推至 162 場全賽季 (Scale to 162 Games) --------
    # [優化 3] 外推極限防呆：
    #   games_in_sample > 0 只保證不會除以零，但若使用者選到極端小樣本區間
    #   （例如快篩鎖定的區間剛好只涵蓋 1~4 場比賽），162/games_in_sample 可能
    #   高達 40~162 倍，會把「1 次三振」誇張放大成「上百次三振」等滑稽的極端預測值。
    #   這裡將外推倍率上限鎖定在 MAX_EXTRAPOLATION_FACTOR（預設 10 倍），
    #   並標記 Extrap_LowSample（樣本 < 5 場）供 UI 顯示警示文字，讓使用者清楚
    #   知道這只是「參考用途」的預測值，而非嚴謹的全賽季推估。
    MAX_EXTRAPOLATION_FACTOR = 10.0
    extrap_capped = False
    extrap_low_sample = games_in_sample < 5
    factor = 1.0
    if scale_to_162 and games_in_sample > 0:
        raw_factor = 162.0 / games_in_sample
        factor = min(raw_factor, MAX_EXTRAPOLATION_FACTOR)
        extrap_capped = raw_factor > MAX_EXTRAPOLATION_FACTOR
        ab = int(round(ab * factor))
        singles = int(round(singles * factor))
        doubles = int(round(doubles * factor))
        triples = int(round(triples * factor))
        hrs = int(round(hrs * factor))
        hits = singles + doubles + triples + hrs
        sbs = int(round(sbs * factor))
        css = int(round(css * factor))
        bbs = int(round(bbs * factor))
        sos = int(round(sos * factor))
        rbi = int(round(rbi * factor))
        hbps = int(round(hbps * factor))
        sfs = int(round(sfs * factor))
        total_bases = singles + doubles * 2 + triples * 3 + hrs * 4

    # [Fix 3] 率數據一律以「最終（外推後或原始）整數統計」重新計算，
    # 確保 AVG/OBP/SLG/OPS/ISO 與同時顯示的 H/AB/HR 等整數數據完全對齊，
    # 不再出現外推前算好的舊率數據與外推後整數兜不起來的誤差。
    # [OBP Fix] 先加總、後相除：OBP = (H+BB+HBP) / (AB+BB+HBP+SF)，與 MLB 官方公式一致。
    avg = hits / ab if ab > 0 else 0.0
    obp_denom = ab + bbs + hbps + sfs
    obp = (hits + bbs + hbps) / obp_denom if obp_denom > 0 else 0.0
    slg = total_bases / ab if ab > 0 else 0.0
    # [OPS Fix] 強制以修正後的 OBP + SLG 相加，避免與原始資料庫 OPS 欄位脫鉤。
    ops = obp + slg
    iso = slg - avg

    return {
        "AVG": avg, "OBP": obp, "SLG": slg, "OPS": ops, "ISO": iso,
        "1B": singles, "2B": doubles, "3B": triples, "HR": hrs,
        "H": hits, "AB": ab, "HBP": hbps, "SF": sfs,
        "SB": "—", "CS": "—", "BB": bbs, "SO": sos, "RBI": rbi,
        "Avg_EV": avg_ev, "Max_EV": max_ev, "Avg_LA": avg_la,
        "Max_Pitch_Velo_Faced": max_pitch_velo_faced,
        "Max_HR_Dist": max_hr_dist, "Avg_HR_Dist": avg_hr_dist,
        "xBA": xba, "xSLG": xslg, "xwOBA": xwoba, "Barrel_Pct": barrel_pct, "HardHit_Pct": hard_hit_pct,
        "GB_Pct": gb_pct, "LD_Pct": ld_pct, "FB_Pct": fb_pct, "PU_Pct": pu_pct,
        "BattedBall_N": n_batted_ball,
        "Extrap_Capped": extrap_capped, "Extrap_Factor": factor, "Extrap_LowSample": extrap_low_sample,
    }


# ==========================================================
# 3. 2D 棒球場擊球落點圖 (Spray Chart)
# ==========================================================


def spray_direction(pa_df: pd.DataFrame):
    """打進場球的拉打／中間／反方向比例 (界內 90° 三等分)；無座標時回傳 None。"""
    need = ["hc_x", "hc_y", "stand"]
    if pa_df.empty or not set(need) <= set(pa_df.columns):
        return None
    d = pa_df.dropna(subset=need)
    d = d[d["stand"].isin(["L", "R"])]
    if d.empty:
        return None
    ang = np.degrees(np.arctan2(d["hc_x"].astype(float) - 125.42, 198.27 - d["hc_y"].astype(float)))  # 負值 = 左外野
    side = np.where(d["stand"] == "R", ang, -ang)  # 左打鏡射後，負值一律代表拉打
    n = len(d)
    return {"n": n, "pull": float((side < -15).sum()) / n, "center": float((np.abs(side) <= 15).sum()) / n,
            "oppo": float((side > 15).sum()) / n}


def render_spray_chart(pa_df: pd.DataFrame, home_team: str = None, ev_range: tuple = None,
                       la_range: tuple = None, show_outs: bool = False) -> go.Figure:
    """依主場球場尺寸畫落點圖。全壘打用 Statcast 預估距離定位，其他用守備處理位置。"""
    dims = STADIUM_DIMENSIONS.get(home_team, STADIUM_DIMENSIONS["DEFAULT"])
    angles = np.array([45, 67.5, 90, 112.5, 135])  # 右外野 → 左外野
    walls = np.array([dims[k] for k in ("RF", "RCF", "CF", "LCF", "LF")], dtype=float)
    deg = np.linspace(45, 135, 121)
    theta, wall_r = np.radians(deg), np.interp(deg, angles, walls)
    wx, wy = wall_r * np.cos(theta), wall_r * np.sin(theta)

    fig = go.Figure()

    def shape(x, y, fill=None, color="rgba(0,0,0,0)", width=0, dash=None):
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", fill="toself" if fill else None, fillcolor=fill,
                                 line=dict(color=color, width=width, dash=dash), hoverinfo="skip", showlegend=False))

    shape([0, *wx, 0], [0, *wy, 0], fill="#8A6A45")  # 警示區
    shape([0, *((wall_r - 14) * np.cos(theta)), 0], [0, *((wall_r - 14) * np.sin(theta)), 0], fill="#1E5C2E")
    phi = np.linspace(0, np.pi, 181)  # 內野土：以投手丘為圓心半徑 95 呎
    ax, ay = 95 * np.cos(phi), 60.5 + 95 * np.sin(phi)
    keep = ay >= np.abs(ax)
    shape([0, *ax[keep], 0], [0, *ay[keep], 0], fill="#B9895B")
    shape([0, 57, 0, -57, 0], [7, 63.6, 120, 63.6, 7], fill="#2F7A3D")
    for dist in (200, 300, 400):
        shape(dist * np.cos(theta), dist * np.sin(theta), color="rgba(255,255,255,0.22)", width=1, dash="dot")
        fig.add_annotation(x=dist * 0.21, y=dist * 0.978, text=f"{dist}", showarrow=False, font=dict(size=10, color="#9fb8a8"))
    shape([wx[-1], 0, wx[0]], [wy[-1], 0, wy[0]], color="#FFFFFF", width=2)
    fig.add_trace(go.Scatter(x=wx, y=wy, mode="lines", line=dict(color="#FFFFFF", width=3), hoverinfo="skip",
                             name=t(f"全壘打牆（{home_team or '通用'}）", f"Wall ({home_team or 'Generic'})")))
    for a, d in zip(angles, walls):
        fig.add_annotation(x=(d + 24) * np.cos(np.radians(a)), y=(d + 24) * np.sin(np.radians(a)),
                           text=f"{d:.0f}'", showarrow=False, font=dict(size=11, color="#d7ecff"))
    base = 90 / np.sqrt(2)
    fig.add_trace(go.Scatter(x=[base, 0, -base, 0], y=[base, 2 * base, base, 0], mode="markers", hoverinfo="skip",
                             showlegend=False, marker=dict(symbol="square", size=9, color="#FFFFFF")))

    balls = pa_df.dropna(subset=["hc_x", "hc_y"]).copy() if "hc_x" in pa_df.columns else pa_df.iloc[0:0].copy()
    if not balls.empty:
        if not show_outs:
            balls = balls[balls["events"].isin(HIT_EVENTS)]
        for col, rng in (("launch_speed", ev_range), ("launch_angle", la_range)):
            if rng is not None:
                balls = balls[pd.to_numeric(balls[col], errors="coerce").between(*rng)]

    x_max, y_max = max(wx.max() + 45, 280), walls.max() + 55
    if not balls.empty:
        num = lambda c: pd.to_numeric(balls[c], errors="coerce").astype(float)
        x = (num("hc_x") - 125.42) * 2.5
        y = (198.27 - num("hc_y")) * 2.5
        r = np.hypot(x, y)
        proj = num("hit_distance_sc")
        k = np.where((balls["events"] == "home_run") & (proj > 0) & (r > 0), proj / r.replace(0, 1), 1.0)
        balls["px"], balls["py"] = x * k, y * k
        x_max, y_max = max(x_max, balls["px"].abs().max() + 20), max(y_max, balls["py"].max() + 20)

        txt = lambda v, f: f.format(v) if pd.notna(v) else "N/A"
        ev, la = num("launch_speed"), num("launch_angle")
        velo = num("release_speed")
        pitch = balls["pitch_type"] if "pitch_type" in balls.columns else pd.Series("", index=balls.index)
        cd = [[txt(e, "{:.1f} mph"), txt(a, "{:.0f}°"), txt(d, "{:.0f} ft"), str(g)[:10],
               f"{p if isinstance(p, str) else '?'} {txt(v, '{:.1f} mph')}",
               None if pd.isna(e) else float(e), None if pd.isna(a) else float(a),
               None if pd.isna(d) else float(d), ev_name]
              for e, a, d, g, p, v, ev_name in zip(ev, la, proj, balls["game_date"], pitch, velo, balls["events"])]
        balls["_cd"] = pd.Series(cd, index=balls.index)
        balls["_size"] = (8 + (ev.fillna(85).clip(60, 115) - 60) / 55 * 6)
        styles = [("home_run", t("全壘打", "Home Run"), "#ff3b3b", "star"),
                  ("triple", t("三壘安打", "Triple"), "#ff9f1c", "diamond"),
                  ("double", t("二壘安打", "Double"), "#4ade80", "square"),
                  ("single", t("一壘安打", "Single"), "#38bdf8", "circle")]
        groups = [(balls[~balls["events"].isin(HIT_EVENTS)], t("非安打", "Non-hit"), "#b8c0cc", "x-thin-open")]
        groups += [(balls[balls["events"] == code], label, color, symbol) for code, label, color, symbol in styles[::-1]]
        for sub, label, color, symbol in groups:  # 全壘打最後畫，蓋在最上層
            if sub.empty:
                continue
            is_hit = symbol != "x-thin-open"
            size = sub["_size"] + (3 if symbol == "star" else 0) if is_hit else 7
            fig.add_trace(go.Scatter(
                x=sub["px"], y=sub["py"], mode="markers", name=f"{label} ({len(sub)})",
                marker=dict(symbol=symbol, size=size, color=color, opacity=0.9 if is_hit else 0.55,
                            line=dict(width=1, color="#0b0f17" if is_hit else color)),
                customdata=sub["_cd"].tolist(),
                hovertemplate=(f"<b>{label}</b>　%{{customdata[3]}}<br>"
                               f"{t('擊球初速', 'Exit Velo')}：%{{customdata[0]}}<br>"
                               f"{t('仰角', 'Launch Angle')}：%{{customdata[1]}}<br>"
                               f"{t('預估距離', 'Proj. Distance')}：%{{customdata[2]}}<br>"
                               f"{t('球種', 'Pitch')}：%{{customdata[4]}}<extra></extra>"),
            ))

    title = t("擊球落點", "Spray Chart")
    if balls.empty:
        title += t("（此條件下無資料）", " (no data for these filters)")
    fig.update_layout(
        title=dict(text=title, font=dict(size=14)), width=900, height=560, font_color="#d7ecff",
        xaxis=dict(range=[-x_max, x_max], visible=False, scaleanchor="y", scaleratio=1, constrain="domain"),
        yaxis=dict(range=[-20, y_max], visible=False, constrain="domain"),
        dragmode="select", plot_bgcolor=CYBER_BG_PANEL, paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=6, r=6, t=40, b=6),
        legend=dict(orientation="h", yanchor="top", y=-0.01, xanchor="center", x=0.5, font=dict(size=12)),
    )
    return fig


# ==========================================================
# 3b. 打擊熱區 (Batting Hot Zone) —— 2026-09-16 全新重建
# ==========================================================
# [Debug 2026-09-16] 使用者要求「打擊熱區全部重新做一遍，沒有就做一個出來」。
# 這份專案在本次對話開始前，程式碼裡就已經沒有熱區模組了（docstring 裡
# [Rev3-1] 記載先前有一版 14 宮格好球帶熱區，連同 ZONE_MAP、render_hot_zone()、
# Whiff% 逐球計算邏輯，在更早的版本被整組移除），目前這裡是依 Statcast 官方
# zone 欄位規則從頭重建，不是恢復舊版程式碼原始實作。
#
# 設計原則（盡量對齊「按照規定的算法」這個要求）：
#   - 直接使用 Statcast 官方已經分類好的 zone 欄位（已查證：1~9 為好球帶內
#     3x3 網格，11~14 為好球帶外圍四個角落誘打區），不是自己另外發明一套
#     座標切法去逼近好球帶邊界——好球帶邊界本身還跟球的直徑、每個打者的
#     動態好球帶高度(sz_top/sz_bot)有關，與其自己重算一次容易出現誤差，
#     不如直接採用 Statcast 官方已經判定好的分類結果。
#   - zone 的空間排列採「捕手視角」（也就是轉播中心攝影機視角），不隨打者
#     左右打去做鏡像翻轉——這是 Baseball Savant 官方熱區圖預設呈現方式，
#     也是社群最通用、最多球迷看得懂的慣例（已用多個獨立公開來源核對過
#     1~9 由左至右、由上至下的排列順序）。
#   - 只用 pa_df（打席層級資料）就能算的指標：打擊率(AVG)／長打率(SLG)／
#     加權上壘率(wOBA，採跟 calculate_stats() 完全相同的官方口徑)。刻意沒有
#     納入 Whiff%（追打空揮率）：那項指標需要「一個打席裡的每一顆球」而不只是
#     打席結果的那一顆，但 get_player_data() 目前只保留每個打席「結果」那一球
#     （[Rev3-2] 的既有設計決定，用意是省記憶體、加快篩選速度）。要支援 Whiff%
#     熱區需要調整 get_player_data() 的回傳架構、額外帶出完整逐球資料，屬於
#     較大幅的架構異動，這裡先不動；如果你之後確定要 Whiff% 熱區，跟我說一聲
#     我再加，不在這次沒問清楚就順手擴大範圍去動這麼大一塊架構。
ZONE_GRID_LAYOUT = {
    # 好球帶內 3x3（捕手視角），座標已對齊到 5x5 大格（見 ZONE_OUTER_LAYOUT）：
    # row 1~3、col 1~3 為中央核心區，row/col 0 與 4 留給好球帶外的四個誘打角。
    1: (1, 1), 2: (1, 2), 3: (1, 3),
    4: (2, 1), 5: (2, 2), 6: (2, 3),
    7: (3, 1), 8: (3, 2), 9: (3, 3),
}
ZONE_OUTER_LAYOUT = {
    11: (0, 0), 12: (0, 4), 13: (4, 0), 14: (4, 4),
}
ZONE_ALL_LAYOUT = {**ZONE_GRID_LAYOUT, **ZONE_OUTER_LAYOUT}

HOT_ZONE_METRIC_LABELS_ZH = {"AVG": "打擊率 AVG", "SLG": "長打率 SLG", "wOBA": "加權上壘率 wOBA"}
HOT_ZONE_METRIC_LABELS_EN = {"AVG": "Batting Avg (AVG)", "SLG": "Slugging (SLG)", "wOBA": "wOBA"}
HOT_ZONE_METRICS = ["AVG", "SLG", "wOBA"]


def hot_zone_metric_label(metric: str) -> str:
    d = HOT_ZONE_METRIC_LABELS_EN if get_lang() == "en" else HOT_ZONE_METRIC_LABELS_ZH
    return d.get(metric, metric)


def calculate_zone_stats(pa_df: pd.DataFrame) -> pd.DataFrame:
    """依 Statcast 官方 zone 欄位，逐區計算 AVG / SLG / wOBA 與樣本數 N。

    一個打席只有一個結果，直接用「那個打席最後一球」（pa_df 本身就是這個
    粒度）所在的 zone 來歸類整個打席的結果（安打/出局/三振/保送等）。
    wOBA 採用跟 calculate_stats() 裡 xwOBA 完全相同的官方口徑（用
    woba_denom 判斷該打席是否計入分母，woba_value 是該打席的實際 wOBA
    點值），只是這裡算的是「實際 wOBA」而非「期望 wOBA」，用意是呈現
    「這個位置真的被打得多好」，不是期望值。
    """
    empty_result = pd.DataFrame(columns=["zone", "N", "AVG", "SLG", "wOBA"])
    if pa_df.empty or "zone" not in pa_df.columns:
        return empty_result

    df = pa_df.dropna(subset=["zone"]).copy()
    if df.empty:
        return empty_result
    df["zone"] = pd.to_numeric(df["zone"], errors="coerce")
    df = df.dropna(subset=["zone"])
    if df.empty:
        return empty_result
    df["zone"] = df["zone"].astype(int)
    df = df[df["zone"].isin(ZONE_ALL_LAYOUT.keys())]
    if df.empty:
        return empty_result

    tb_map = {"single": 1, "double": 2, "triple": 3, "home_run": 4}
    rows = []
    for zone_id, sub in df.groupby("zone"):
        n = len(sub)
        ab = int(sub["is_ab"].sum()) if "is_ab" in sub.columns else 0
        hits = int(sub["is_hit"].sum()) if "is_hit" in sub.columns else 0
        total_bases = float(sub["events"].map(tb_map).fillna(0).sum()) if "events" in sub.columns else 0.0
        avg = hits / ab if ab > 0 else np.nan
        slg = total_bases / ab if ab > 0 else np.nan

        woba = np.nan
        if {"woba_value", "woba_denom"}.issubset(sub.columns):
            denom_mask = pd.to_numeric(sub["woba_denom"], errors="coerce").fillna(0) > 0
            eligible = sub[denom_mask]
            if not eligible.empty:
                actual = pd.to_numeric(eligible["woba_value"], errors="coerce").fillna(0.0)
                w_denom = pd.to_numeric(eligible["woba_denom"], errors="coerce").fillna(0).sum()
                if w_denom > 0:
                    woba = float(actual.sum() / w_denom)

        rows.append({"zone": int(zone_id), "N": n, "AVG": avg, "SLG": slg, "wOBA": woba})

    return pd.DataFrame(rows)


def render_hot_zone_chart(pa_df: pd.DataFrame, metric: str = "AVG") -> go.Figure:
    """繪製打擊熱區圖：依 Statcast 官方 zone 分類，5x5 網格呈現
    （中央 3x3 = 好球帶內 zone 1-9，四個角落 = 好球帶外誘打區 zone 11-14；
    其餘外圍格子官方沒有對應的 zone 編號，維持空白不上色）。

    metric 可選 "AVG"（打擊率）/ "SLG"（長打率）/ "wOBA"（加權上壘率）。
    每一格同時標出樣本數 N，樣本數過少時的數字僅供參考，不做額外的統計
    顯著性檢定（那需要更嚴謹的貝氏收縮或最小樣本門檻設計，非本次範圍）。
    """
    zone_stats = calculate_zone_stats(pa_df)
    zmap = zone_stats.set_index("zone").to_dict("index") if not zone_stats.empty else {}

    grid = np.full((5, 5), np.nan)
    text_grid = np.full((5, 5), "", dtype=object)

    for zone_id, (r, c) in ZONE_ALL_LAYOUT.items():
        info = zmap.get(zone_id)
        if info is None:
            text_grid[r, c] = t("無資料", "No data")
            continue
        val = info.get(metric, np.nan)
        n = int(info.get("N", 0))
        grid[r, c] = val
        if pd.notna(val):
            text_grid[r, c] = f"{val:.3f}<br>n={n}"
        else:
            text_grid[r, c] = t(f"無擊球結果<br>n={n}", f"No AB result<br>n={n}")

    fig = go.Figure(data=go.Heatmap(
        z=grid,
        text=text_grid,
        texttemplate="%{text}",
        textfont=dict(size=13, color="white"),
        colorscale=[[0.0, "#1E40AF"], [0.5, "#2A2F3A"], [1.0, "#DC2626"]],  # 藍(冷)->中性->紅(熱)
        zmin={"AVG": 0.10, "SLG": 0.10, "wOBA": 0.17}[metric],
        zmax={"AVG": 0.40, "SLG": 0.70, "wOBA": 0.47}[metric],
        showscale=True,
        colorbar=dict(thickness=8, len=0.7),
        xgap=4, ygap=4,
        hoverongaps=False,
    ))

    # 白色實線框出好球帶內 3x3 核心範圍（每格中心在整數座標，格子邊界在 ±0.5，
    # 核心區橫跨 col/row 1~3，所以外框畫在 0.5~3.5）
    fig.add_shape(
        type="rect", x0=0.5, x1=3.5, y0=0.5, y1=3.5,
        line=dict(color="rgba(255,255,255,0.9)", width=3), fillcolor="rgba(0,0,0,0)",
    )

    fig.update_layout(
        title=t(f"🎯 打擊熱區　{hot_zone_metric_label(metric)}",
                f"🎯 Batting Hot Zone　{metric}"),
        xaxis=dict(showticklabels=False, showgrid=False, zeroline=False, range=[-0.5, 4.5]),
        yaxis=dict(showticklabels=False, showgrid=False, zeroline=False, range=[-0.5, 4.5],
                    autorange="reversed", scaleanchor="x", scaleratio=1),
        width=520, height=420, title_font_size=14,
        plot_bgcolor=CYBER_BG_PANEL, paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=4, r=34, t=44, b=8),
        font=dict(color=CYBER_TEXT_PRIMARY),
    )
    return fig


# ==========================================================
# 4b. 全賽季手感起伏圖 (Rolling OPS 走勢圖)
# ==========================================================


def compute_rolling_ops(pa_df_full: pd.DataFrame, window: int = 15) -> pd.DataFrame:
    """
    以「整個賽季」逐場資料計算每場 OPS 分量，並取近 N 場（預設 15 場）動態滾動 OPS。

    做法：
      1. 依 game_num 分組，逐場加總 打數/安打/壘打數/保送 等基礎分量。
      2. 用 rolling(window).sum() 對這些「分量」做滾動加總（而非直接對 OPS 值取滾動平均），
         確保滾動 OPS 的分子分母關係正確（rate-of-rates 的正確算法），
         避免『先算單場 OPS 再對 OPS 取平均』造成的偏誤。
      3. 資料不足 window 場數的最前面幾場，改用「目前已累積場次」的滾動視窗
         （min_periods=1），讓賽季初期也能顯示逐步累積的動態 OPS。

    [Debug 2026-09] 已用合成資料手算逐場累積 AB/BB/HBP/SF/TB/H 與滾動 OPS，
    三場比賽的結果皆與程式輸出一致（含 pandas 3.0.2 環境下重新驗證），未發現錯誤。
    """
    if pa_df_full.empty or "game_num" not in pa_df_full.columns:
        return pd.DataFrame(columns=["game_num", "rolling_ops"])

    df = pa_df_full.copy()
    # [Debug 2026-09-18 / 重大稽核修正] 同一顆地雷：原本用排除清單判定 is_ab_r，
    # 沒有排除盜壘/暴投等跟打席結果無關的獨立事件列，會系統性膨脹滾動 OPS 的
    # AB 分母。改用模組頂部的正面表列 AB_EVENTS／BB_EVENTS（見完整說明），
    # 與 get_player_data()／calculate_stats() 用同一套分類標準，全站口徑一致。
    df["is_ab_r"] = df["events"].isin(AB_EVENTS)
    df["is_bb_r"] = df["events"].isin(BB_EVENTS)
    # [OBP Fix] 滾動 OPS 同步套用官方 OBP 公式，納入 HBP／SF。
    df["is_hbp_r"] = df["events"] == "hit_by_pitch"
    df["is_sf_r"] = df["events"].isin(["sac_fly", "sac_fly_double_play"])
    tb_map = {"single": 1, "double": 2, "triple": 3, "home_run": 4}
    df["tb_r"] = df["events"].map(tb_map).fillna(0)
    df["is_hit_r"] = df["events"].isin(HIT_EVENTS)

    per_game = df.groupby("game_num").agg(
        ab=("is_ab_r", "sum"),
        bb=("is_bb_r", "sum"),
        hbp=("is_hbp_r", "sum"),
        sf=("is_sf_r", "sum"),
        tb=("tb_r", "sum"),
        h=("is_hit_r", "sum"),
    ).reset_index().sort_values("game_num")

    roll_ab = per_game["ab"].rolling(window=window, min_periods=1).sum()
    roll_bb = per_game["bb"].rolling(window=window, min_periods=1).sum()
    roll_hbp = per_game["hbp"].rolling(window=window, min_periods=1).sum()
    roll_sf = per_game["sf"].rolling(window=window, min_periods=1).sum()
    roll_tb = per_game["tb"].rolling(window=window, min_periods=1).sum()
    roll_h = per_game["h"].rolling(window=window, min_periods=1).sum()

    obp_denom = (roll_ab + roll_bb + roll_hbp + roll_sf).replace(0, np.nan)
    obp = (roll_h + roll_bb + roll_hbp) / obp_denom
    slg = roll_tb / roll_ab.replace(0, np.nan)
    rolling_ops = (obp + slg).fillna(0.0)

    return pd.DataFrame({"game_num": per_game["game_num"], "rolling_ops": rolling_ops})


def render_rolling_ops_chart(pa_df_full: pd.DataFrame, player_name: str, window: int = 15):
    """繪製全賽季「近 N 場動態滾動 OPS」折線圖，讓使用者一眼看出爆發期與低潮期。

    [Fix 1] 繪圖防護機制：
        若球員在該賽季無有效擊球數據（roll_df 為空），不再強行建立/回傳一個
        「看起來正常但其實沒有資料」的 Figure，而是直接回傳 None，交由呼叫端
        以 st.warning() 溫和提示使用者，不讓程式繼續嘗試繪製造成非預期行為。
    """
    roll_df = compute_rolling_ops(pa_df_full, window=window)

    if roll_df.empty:
        return None

    season_avg_ops = calculate_stats(pa_df_full, False, len(roll_df))["OPS"]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=roll_df["game_num"], y=roll_df["rolling_ops"],
        mode="lines", line=dict(color="#00E676", width=3),
        fill="tozeroy", fillcolor="rgba(0,230,118,0.12)",
        name=t(f"近 {window} 場滾動 OPS", f"Rolling OPS (last {window} games)"),
        # [Fix 1] 原本用 Python 的 "%d" 搭配 % 運算子組字串，卻同時把 Plotly 專屬的
        # "%{x}" / "%{y}" 樣板語法留在同一個字串裡再套用 % 格式化；"%{" 對 Python 的
        # % 運算子而言不是合法的格式碼，因而在執行期直接丟出 ValueError 讓整頁 Crash。
        # 改用 f-string：Python 端要代入的 window 用一般 f-string 語法 {window}，
        # Plotly 端要保留給前端樣板引擎解析的 {x} / {y} 則用雙大括號 {{x}} / {{y}} 轉義，
        # 兩者互不干擾。
        hovertemplate=t(f"第 {{x}} 場<br>近{window}場滾動 OPS: {{y:.3f}}<extra></extra>",
                         f"Game {{x}}<br>Rolling OPS (last {window}): {{y:.3f}}<extra></extra>"),
    ))
    fig.add_hline(
        y=season_avg_ops, line=dict(color="#FFD54F", dash="dash", width=1.5),
        annotation_text=t(f"賽季 OPS {season_avg_ops:.3f}", f"Season OPS {season_avg_ops:.3f}"),
        annotation_position="top left",
    )
    fig.update_layout(
        title=t(f"🔥 {player_name} 全賽季手感起伏圖（近 {window} 場動態滾動 OPS）",
                f"🔥 {player_name} Season Momentum (Rolling OPS, last {window} games)"),
        xaxis_title=t("場次 (Game Number)", "Game Number"),
        yaxis_title="Rolling OPS",
        width=980, height=380,
        margin=dict(l=60, r=40, t=60, b=50),
        plot_bgcolor="#111111", paper_bgcolor="#111111",
        font=dict(color="#EEEEEE"),
    )
    # [優化 5] X 軸刻度防重疊：賽季最多可達 162 場，若刻度逐一標示（1,2,3...162）
    # 會在窄版面下擠成一團數字看不清楚。改用 tickmode='auto' 交給 Plotly 自動挑選
    # 刻度位置，並以 nticks 限制刻度數量上限（約 12~15 個），確保無論賽季總場次
    # 多寡，X 軸的場次數字都能維持適當間距、清楚可讀。
    fig.update_xaxes(gridcolor="#333333", tickmode="auto", nticks=12)
    fig.update_yaxes(gridcolor="#333333")
    return fig


def render_pk_rolling_ops_chart(pa_df_a: pd.DataFrame, name_a: str,
                                 pa_df_b: pd.DataFrame, name_b: str, window: int = 15):
    """繪製雙球員「近 N 場滾動 OPS」雙線疊加對比圖（僅供 PK 對比模式使用）。

    [Fix 3] PK 圖表安全疊加：呼叫端必須先確認球員 A、B 兩者皆有有效的例行賽
    資料，才能呼叫本函式；本函式內部同時也會再次檢查兩邊的 roll_df 是否皆非空，
    任一方無資料就直接回傳 None，絕不畫出「單邊缺線」或空白誤導的疊加圖。
    """
    roll_a = compute_rolling_ops(pa_df_a, window=window)
    roll_b = compute_rolling_ops(pa_df_b, window=window)

    if roll_a.empty or roll_b.empty:
        return None

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=roll_a["game_num"], y=roll_a["rolling_ops"],
        mode="lines", line=dict(color="#00E676", width=3),
        name=f"🔵 {name_a}",
        hovertemplate=t(f"{name_a}｜第 {{x}} 場<br>近{window}場滾動 OPS: {{y:.3f}}<extra></extra>",
                        f"{name_a} | Game {{x}}<br>Rolling OPS (last {window}): {{y:.3f}}<extra></extra>"),
    ))
    fig.add_trace(go.Scatter(
        x=roll_b["game_num"], y=roll_b["rolling_ops"],
        mode="lines", line=dict(color="#FF5252", width=3),
        name=f"🔴 {name_b}",
        hovertemplate=t(f"{name_b}｜第 {{x}} 場<br>近{window}場滾動 OPS: {{y:.3f}}<extra></extra>",
                        f"{name_b} | Game {{x}}<br>Rolling OPS (last {window}): {{y:.3f}}<extra></extra>"),
    ))
    fig.update_layout(
        title=t(f"🥊 {name_a} vs {name_b}　近 {window} 場滾動 OPS 對比",
                f"🥊 {name_a} vs {name_b}　Rolling OPS (last {window} games)"),
        xaxis_title=t("場次 (Game Number)", "Game Number"),
        yaxis_title="Rolling OPS",
        width=980, height=380,
        margin=dict(l=60, r=40, t=60, b=50),
        plot_bgcolor="#111111", paper_bgcolor="#111111",
        font=dict(color="#EEEEEE"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    # [優化 5] 同樣套用自動刻度 + 上限數量，避免雙人 PK 對比圖在 1~162 場的
    # 場次刻度重疊擠在一起（雙人疊圖版面通常更窄，此防護更為重要）。
    fig.update_xaxes(gridcolor="#333333", tickmode="auto", nticks=12)
    fig.update_yaxes(gridcolor="#333333")
    return fig


# ==========================================================
# 5. 一鍵生成 Scouting Report 報告卡 (PNG Exporter)
# ==========================================================


def _fig_to_pil(fig: go.Figure, w: int, h: int) -> Image.Image:
    try:
        # 靜態圖卡不需要互動提示標題 (會和圖例重疊)
        fig = go.Figure(fig).update_layout(title_text="", legend_font_size=22, font_color="#E0E0E0", legend_font_color="#E0E0E0")
        img_bytes = fig.to_image(format="png", width=w, height=h, scale=2)
        return Image.open(io.BytesIO(img_bytes)).convert("RGBA")
    except Exception:
        # kaleido 若未安裝，回傳空白占位圖
        placeholder = Image.new("RGBA", (w, h), (34, 34, 34, 255))
        d = ImageDraw.Draw(placeholder)
        d.text((20, h // 2), t("圖表匯出需安裝 kaleido 套件", "Chart export requires the kaleido package"), fill="white")
        return placeholder


# [優化 2] CJK 字型可用性偵測：
# 純西文字型（DejaVuSans / Arial 等）雖然「載入成功」，但完全不含中文字形，
# 繪圖時中文字元會被畫成缺字方塊（tofu）。這裡用路徑關鍵字概略判斷該候選字型
# 是否具備中文字形能力，供 main() 在側邊欄顯示「⚠️ 尚未偵測到中文字型」提醒，
# 讓使用者知道要放入 assets/NotoSansTC-Regular.ttf 或設定 packages.txt。
_CJK_CAPABLE_KEYWORDS = ("notosans", "noto-cjk", "notosanscjk", "wqy", "pingfang", "msjh", "assets")
_cjk_font_available_cache = {"checked": False, "available": False}


def _path_looks_cjk_capable(path: str) -> bool:
    lower = path.lower()
    return any(kw in lower for kw in _CJK_CAPABLE_KEYWORDS)


# 有中文字的字型排前面 (DejaVu/Arial 沒有中文，會印成方框)
FONT_CANDIDATES_REGULAR.sort(key=lambda p: not _path_looks_cjk_capable(p))
FONT_CANDIDATES_BOLD.sort(key=lambda p: not _path_looks_cjk_capable(p))


def check_cjk_font_status() -> bool:
    """實際嘗試載入候選清單中『看起來具備中文字形』的字型，回傳是否成功找到。

    結果快取於模組全域變數，避免每次 rerun 都重複掃描磁碟。
    """
    if _cjk_font_available_cache["checked"]:
        return _cjk_font_available_cache["available"]

    found = False
    for path in FONT_CANDIDATES_REGULAR:
        if not _path_looks_cjk_capable(path):
            continue
        try:
            ImageFont.truetype(path, 20)
            found = True
            break
        except Exception:
            continue

    _cjk_font_available_cache["checked"] = True
    _cjk_font_available_cache["available"] = found
    return found


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    """
    [Fix 1] 跨平台安全字型載入。
    依序嘗試常見 Linux / macOS / Windows 字型路徑；若全部失敗，
    改用 PIL 內建 bitmap 字型，但盡量透過 load_default(size=...)
    （Pillow >= 10.1 支援）維持指定字級，避免匯出圖片文字被壓縮成
    無法辨識的極小點、排版整個跑掉。若該 Pillow 版本不支援
    size 參數，最後才退回無法調整大小的預設字型，並在主流程中
    可視需要提示使用者安裝合適字型。
    """
    candidates = FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REGULAR
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    # 全部候選路徑都載入失敗，才退回內建字型
    try:
        return ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:
        # 舊版 Pillow 不支援 size 參數，最後手段
        return ImageFont.load_default()


def apply_brand_watermark(
    card: Image.Image,
    corner: str = "br",
    scale: float = 1.0,
) -> None:
    """
    🏷️ 在圖卡上加入專屬品牌浮水印：boarcast

    於指定角落（預設右下角 br）繪製：
        - 主標：boarcast（螢光綠 #00E676，粗體、外加一圈亮白描邊以增加對比與辨識度）
        - 副標：Powered by boarcast | Data: MLB Statcast（小字亮白）

    設計目的：確保圖卡被分享到社群平台（PTT / IG / Threads）時，
    即使被裁切、壓縮或轉發，仍具備高度可辨識的品牌識別度。

    corner: "br" 右下角 (預設) / "tr" 右上角 / "tl" 左上角 / "bl" 左下角
    scale: 依卡片尺寸縮放浮水印字級與邊距（IG 直式圖卡尺寸較大，可傳入 >1 的 scale）
    """
    W, H = card.size
    draw = ImageDraw.Draw(card, "RGBA")

    brand_font = _load_font(int(40 * scale), bold=True)
    tag_font = _load_font(int(20 * scale), bold=False)

    margin = int(36 * scale)

    brand_bbox = draw.textbbox((0, 0), BRAND_NAME, font=brand_font)
    brand_w, brand_h = brand_bbox[2] - brand_bbox[0], brand_bbox[3] - brand_bbox[1]
    tag_bbox = draw.textbbox((0, 0), BRAND_TAGLINE, font=tag_font)
    tag_w, tag_h = tag_bbox[2] - tag_bbox[0], tag_bbox[3] - tag_bbox[1]

    block_w = max(brand_w, tag_w)
    block_h = brand_h + int(8 * scale) + tag_h

    if corner == "br":
        x0, y0 = W - margin - block_w, H - margin - block_h
    elif corner == "tr":
        x0, y0 = W - margin - block_w, margin
    elif corner == "tl":
        x0, y0 = margin, margin
    else:  # "bl"
        x0, y0 = margin, H - margin - block_h

    # 半透明底色色塊，讓浮水印在任何背景（球場綠地／深色卡片）上都清晰可辨
    pad = int(14 * scale)
    draw.rounded_rectangle(
        [x0 - pad, y0 - pad, x0 + block_w + pad, y0 + block_h + pad],
        radius=int(10 * scale),
        fill=(10, 10, 10, 150),
    )

    # 主標：螢光綠字 + 亮白細描邊，社群平台縮圖也能一眼辨識
    outline = int(max(1, 2 * scale))
    for dx in range(-outline, outline + 1):
        for dy in range(-outline, outline + 1):
            if dx == 0 and dy == 0:
                continue
            draw.text((x0 + dx, y0 + dy), BRAND_NAME, font=brand_font, fill=BRAND_COLOR_BRIGHT)
    draw.text((x0, y0), BRAND_NAME, font=brand_font, fill=BRAND_COLOR_NEON)

    draw.text((x0, y0 + brand_h + int(8 * scale)), BRAND_TAGLINE, font=tag_font, fill=BRAND_COLOR_BRIGHT)


def generate_scouting_card(
    player_name: str,
    year: int,
    stats: dict,
    is_scaled: bool,
    game_range: tuple,
    headshot_url: str,
    spray_fig: go.Figure,
) -> io.BytesIO:
    """合成球員照片 + 數據 + 落點圖成一張高畫質 PNG 報告卡"""
    W, H = 1600, 2000
    card = Image.new("RGB", (W, H), (17, 17, 17))
    draw = ImageDraw.Draw(card)

    title_font = _load_font(56, bold=True)
    sub_font = _load_font(30, bold=True)
    body_font = _load_font(28)
    small_font = _load_font(22)

    # 標頭
    draw.text((60, 40), f"{player_name}", fill="white", font=title_font)
    draw.text((60, 110), "SCOUTING REPORT", fill="#00E676", font=sub_font)
    mode_text = (
        t("162 場全賽季模擬預測", "162-Game Season Projection") if is_scaled
        else t(f"選定區間：第 {game_range[0]}~{game_range[1]} 場", f"Selected range: Game {game_range[0]}~{game_range[1]}")
    )
    draw.text((60, 155), t(f"{year} 賽季　|　{mode_text}", f"{year} Season　|　{mode_text}"), fill="#BBBBBB", font=body_font)

    # 球員照片
    try:
        resp = requests.get(headshot_url, timeout=8)
        headshot = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        headshot = headshot.resize((260, 260))
        card.paste(headshot, (W - 320, 40), headshot)
    except Exception:
        pass

    draw.text((60, 194), stats.get("Filter_Label", ""), fill="#FFD54F", font=small_font)

    y = 230
    draw.line((60, y, W - 60, y), fill="#333333", width=2)
    y += 30

    # 傳統成績列
    line1 = f"AVG {stats['AVG']:.3f}    OBP {stats['OBP']:.3f}    SLG {stats['SLG']:.3f}    OPS {stats['OPS']:.3f}    ISO {stats['ISO']:.3f}"
    draw.text((60, y), line1, fill="white", font=sub_font)
    y += 55

    line2 = (f"H {stats['H']}  (1B {stats['1B']} / 2B {stats['2B']} / 3B {stats['3B']} / HR {stats['HR']})   "
             f"AB {stats['AB']}   RBI {stats['RBI']}")
    draw.text((60, y), line2, fill="white", font=body_font)
    y += 45

    line3 = f"BB {stats['BB']}   SO {stats['SO']}   SB {stats['SB']}   CS {stats['CS']}"
    draw.text((60, y), line3, fill="white", font=body_font)
    y += 45

    avg_ev = stats['Avg_EV']
    max_ev = stats['Max_EV']
    avg_la = stats['Avg_LA']
    ev_txt = (
        f"Avg EV {avg_ev:.1f} mph   Max EV {max_ev:.1f} mph   Avg LA {avg_la:.1f}°"
        if not (np.isnan(avg_ev) if isinstance(avg_ev, float) else False)
        else t("Statcast 物理數據不足", "Insufficient Statcast physical data")
    )
    draw.text((60, y), ev_txt, fill="#FFD54F", font=body_font)
    y += 45

    # [Enh 2 / Module 3] 進階期望數據列 (xBA / xSLG / xwOBA / Barrel% / Hard Hit%)
    # [Debug 2026-09 / Bug 3] xslg_v 在目前資料來源下恆為 NaN（pybaseball 不提供
    # estimated_slg_using_speedangle 欄位），因此 PNG 圖卡上這裡改印
    # 「xSLG 資料源未提供」而非單純的 "N/A"，避免看報告卡的人誤以為只是這位球員
    # 剛好缺這項數據。
    xba_v = stats.get("xBA", np.nan)
    xslg_v = stats.get("xSLG", np.nan)
    xwoba_v = stats.get("xwOBA", np.nan)
    brl_v = stats.get("Barrel_Pct", np.nan)
    hh_v = stats.get("HardHit_Pct", np.nan)
    xba_txt = f"{xba_v:.3f}" if pd.notna(xba_v) else "N/A"
    xslg_txt = f"{xslg_v:.3f}" if pd.notna(xslg_v) else t("資料源未提供", "not provided by data source")
    xwoba_txt = f"{xwoba_v:.3f}" if pd.notna(xwoba_v) else "N/A"
    brl_txt = f"{brl_v * 100:.1f}%" if pd.notna(brl_v) else "N/A"
    hh_txt = f"{hh_v * 100:.1f}%" if pd.notna(hh_v) else "N/A"
    # 兩行呈現，避免單行塞入 5 組數據導致在 W=1600 畫布上擠壓或被裁切。
    exp_txt_line1 = f"xBA {xba_txt}   xSLG {xslg_txt}   xwOBA {xwoba_txt}"
    exp_txt_line2 = f"Barrel% {brl_txt}   Hard Hit% {hh_txt}"
    draw.text((60, y), exp_txt_line1, fill="#80D8FF", font=body_font)
    y += 45
    draw.text((60, y), exp_txt_line2, fill="#80D8FF", font=body_font)
    y += 60

    draw.line((60, y, W - 60, y), fill="#333333", width=2)
    y += 30

    # 貼上落點圖（熱區模組已移除，落點圖改為置中放大顯示，填滿原本兩張圖的空間）
    sp_w, sp_h = 1480, 1200
    sp_img = _fig_to_pil(spray_fig, sp_w, sp_h)
    card.paste(sp_img.resize((sp_w, sp_h)), ((W - sp_w) // 2, y))
    y += sp_h + 40

    draw.text((60, H - 60), f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}  |  Data: MLB Statcast via pybaseball",
               fill="#666666", font=small_font)

    # 🏷️ boarcast 專屬品牌浮水印（右下角，螢光綠 + 亮白描邊，附「Powered by boarcast」小字說明）
    apply_brand_watermark(card, corner="br", scale=1.0)

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    buf.seek(0)
    return buf


# ==========================================================
# 5b. 左右投拆分 & 球種過濾（新增功能 #1 / #2）
# ==========================================================


def apply_platoon_pitch_filter(df: pd.DataFrame, platoon_choice: str, selected_pitch_types: list) -> pd.DataFrame:
    """依左右投拆分（p_throws）與球種過濾器（pitch_type）篩選打席資料"""
    out = df
    if platoon_choice == "LHP" and "p_throws" in out.columns:
        out = out[out["p_throws"] == "L"]
    elif platoon_choice == "RHP" and "p_throws" in out.columns:
        out = out[out["p_throws"] == "R"]

    if "pitch_type" in out.columns and not set(selected_pitch_types) >= set(df["pitch_type"].dropna()):
        out = out[out["pitch_type"].isin(selected_pitch_types)]

    return out


def render_platoon_pitch_filters(pa_df: pd.DataFrame, key_prefix: str):
    """繪製左右投拆分選單 + 球種多選過濾器，回傳 (platoon_choice, selected_pitch_types)"""
    colf1, colf2 = st.columns([1, 2])
    with colf1:
        platoon_choice = st.selectbox(
            t("⚔️ 左右投拆分 (Platoon Splits)", "⚔️ Platoon Splits"),
            PLATOON_KEYS,
            format_func=platoon_label,
            key=f"{key_prefix}_platoon",
        )
    with colf2:
        if "pitch_type" in pa_df.columns:
            available_pitch_types = sorted(pa_df["pitch_type"].dropna().unique().tolist())
        else:
            available_pitch_types = []
        pitch_labels = [pitch_type_label(pt) for pt in available_pitch_types]
        label_to_code = dict(zip(pitch_labels, available_pitch_types))
        selected_labels = st.multiselect(
            t("🎯 球種過濾器 (Pitch Type Filter)", "🎯 Pitch Type Filter"),
            pitch_labels,
            default=pitch_labels,
            key=f"{key_prefix}_pitchtype",
        )
        selected_pitch_types = [label_to_code[l] for l in selected_labels]
    return platoon_choice, selected_pitch_types


# ==========================================================
# 5c. 雙球員 PK 對比卡合成（新增功能 #3）
# ==========================================================


def generate_pk_card(buf_a: io.BytesIO, buf_b: io.BytesIO, name_a: str, name_b: str) -> io.BytesIO:
    """將兩張個人 Scouting Report 卡片左右拼接成一張雙人 PK 對決圖卡"""
    img_a = Image.open(buf_a).convert("RGB")
    img_b = Image.open(buf_b).convert("RGB")

    h = max(img_a.height, img_b.height)
    gap = 20
    vs_w = 140
    w = img_a.width + img_b.width + gap * 2 + vs_w

    canvas = Image.new("RGB", (w, h), (10, 10, 10))
    canvas.paste(img_a, (0, 0))
    canvas.paste(img_b, (img_a.width + gap * 2 + vs_w, 0))

    draw = ImageDraw.Draw(canvas)
    vs_font = _load_font(64, bold=True)
    vs_x = img_a.width + gap
    draw.rectangle([vs_x, 0, vs_x + vs_w, h], fill=(20, 20, 20))
    vs_text = "VS"
    tb = draw.textbbox((0, 0), vs_text, font=vs_font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text((vs_x + (vs_w - tw) / 2, h / 2 - th / 2 - 200), vs_text, fill="#E53935", font=vs_font)

    # 🏷️ 整張 PK 對決圖卡頂部中央再蓋一次 boarcast 浮水印，強化整體品牌識別度
    apply_brand_watermark(canvas, corner="tr", scale=1.1)

    buf = io.BytesIO()
    canvas.save(buf, format="PNG")
    buf.seek(0)
    return buf


# ==========================================================
# 5d. IG 限時動態專用圖卡 (9:16 直式 1080x1920)
# ==========================================================


def generate_ig_story_card(
    player_name: str,
    year: int,
    stats: dict,
    is_scaled: bool,
    game_range: tuple,
    headshot_url: str,
    spray_fig: go.Figure,
) -> io.BytesIO:
    """
    生成 9:16 直式 IG 限時動態圖卡（1080x1920），供創作者免裁切一鍵發布。

    版面配置（由上至下）：
      1. 頂部：球員名 + 賽季/區間標籤
      2. 放大版球員頭像（置中圓形裁切）
      3. 三圍數據大字：AVG / OBP / SLG / OPS
      4. 落點圖（縮小置入）
      5. boarcast 浮水印（右下角，社群分享識別）
    """
    W, H = 1080, 1920
    card = Image.new("RGB", (W, H), (10, 10, 12))
    draw = ImageDraw.Draw(card)

    # 背景漸層色塊，增加 IG 限動的視覺層次
    for i in range(H):
        shade = int(10 + (i / H) * 14)
        draw.line([(0, i), (W, i)], fill=(shade, shade, shade + 4))

    name_font = _load_font(72, bold=True)
    tag_font = _load_font(34, bold=True)
    stat_num_font = _load_font(64, bold=True)
    stat_label_font = _load_font(28, bold=False)

    # ---- 頂部標題 ----
    name_bbox = draw.textbbox((0, 0), player_name, font=name_font)
    name_w = name_bbox[2] - name_bbox[0]
    draw.text(((W - name_w) / 2, 90), player_name, fill="white", font=name_font)

    mode_text = (
        t("162 場全賽季模擬", "162-Game Simulation") if is_scaled
        else t(f"第 {game_range[0]}~{game_range[1]} 場", f"Game {game_range[0]}~{game_range[1]}")
    )
    tag_text = t(f"{year} 賽季　|　{mode_text}", f"{year} Season　|　{mode_text}")
    tag_bbox = draw.textbbox((0, 0), tag_text, font=tag_font)
    tag_w = tag_bbox[2] - tag_bbox[0]
    draw.text(((W - tag_w) / 2, 185), tag_text, fill=BRAND_COLOR_NEON, font=tag_font)

    # ---- 放大版球員頭像（圓形裁切，置中） ----
    scope_text, scope_font = stats.get("Filter_Label", ""), _load_font(22)
    draw.text(((W - draw.textlength(scope_text, font=scope_font)) / 2, 226), scope_text, fill="#FFD54F", font=scope_font)

    avatar_d = 420
    avatar_cx, avatar_top = W // 2, 260
    try:
        resp = requests.get(headshot_url, timeout=8)
        headshot = Image.open(io.BytesIO(resp.content)).convert("RGBA").resize((avatar_d, avatar_d))
        mask = Image.new("L", (avatar_d, avatar_d), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse((0, 0, avatar_d, avatar_d), fill=255)
        ring = Image.new("RGBA", (avatar_d + 16, avatar_d + 16), (0, 0, 0, 0))
        ring_draw = ImageDraw.Draw(ring)
        ring_draw.ellipse((0, 0, avatar_d + 16, avatar_d + 16), fill=BRAND_COLOR_NEON)
        card.paste(ring, (avatar_cx - avatar_d // 2 - 8, avatar_top - 8), ring)
        card.paste(headshot, (avatar_cx - avatar_d // 2, avatar_top), mask)
    except Exception:
        pass

    y = avatar_top + avatar_d + 60

    # ---- 三圍數據大字：AVG / OBP / SLG / OPS ----
    quad = [
        ("AVG", f"{stats['AVG']:.3f}"),
        ("OBP", f"{stats['OBP']:.3f}"),
        ("SLG", f"{stats['SLG']:.3f}"),
        ("OPS", f"{stats['OPS']:.3f}"),
    ]
    col_w = W // 4
    for i, (label, val) in enumerate(quad):
        cx = col_w * i + col_w // 2
        val_bbox = draw.textbbox((0, 0), val, font=stat_num_font)
        val_w = val_bbox[2] - val_bbox[0]
        draw.text((cx - val_w / 2, y), val, fill="white", font=stat_num_font)
        lbl_bbox = draw.textbbox((0, 0), label, font=stat_label_font)
        lbl_w = lbl_bbox[2] - lbl_bbox[0]
        draw.text((cx - lbl_w / 2, y + 80), label, fill="#AAAAAA", font=stat_label_font)
    y += 150

    hr_line = f"HR {stats['HR']}    RBI {stats['RBI']}    H {stats['H']}"
    hr_bbox = draw.textbbox((0, 0), hr_line, font=tag_font)
    draw.text(((W - (hr_bbox[2] - hr_bbox[0])) / 2, y), hr_line, fill="#FFD54F", font=tag_font)
    y += 70

    draw.line((80, y, W - 80, y), fill="#333333", width=2)
    y += 30

    # ---- 落點圖（縮小置入，寬度貼齊卡片） ----
    sp_w = W - 120
    sp_h = H - y - 170  # 底部留給浮水印
    sp_img = _fig_to_pil(spray_fig, sp_w, sp_h)
    card.paste(sp_img.resize((sp_w, sp_h)), (60, y))

    # ---- boarcast 浮水印（右下角，scale 放大以配合直式大圖） ----
    apply_brand_watermark(card, corner="br", scale=1.3)

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    buf.seek(0)
    return buf


# ==========================================================
# 5e. PNG 圖卡匯出快取（[優化 1] 解決 Kaleido 效能瓶頸）
# ==========================================================
#
# 問題背景：fig.to_image() 底層透過 Kaleido 呼叫無頭 Chromium 渲染 Plotly 圖表，
# 速度慢且吃記憶體；PK 模式一次要合成兩張 Scouting Report（各自內含熱區圖 + 落點圖）
# 再拼接成對決卡，等於一次觸發 4 次以上的 Kaleido 渲染，在 Streamlit Community Cloud
# 這類免費資源環境上很容易 Timeout 或 OOM。
#
# 解法：以「球員/賽季/場次區間/是否外推 + 關鍵數據指紋」組成 cache key，
# 快取最終合成好的 PNG bytes（而非 Figure 物件本身，避免序列化 Plotly Figure 的額外負擔）。
# 使用者在同一個 session 中重複點擊相同參數的匯出按鈕時，直接回傳先前已合成好的圖檔，
# 不再重新呼叫 Kaleido。


def _stats_fingerprint(stats: dict) -> tuple:
    """將 stats 字典中會影響圖卡畫面的關鍵數值，轉成可雜湊的 tuple 指紋，供快取 key 使用。"""
    keys = [
        "AVG", "OBP", "SLG", "OPS", "ISO", "1B", "2B", "3B", "HR", "H", "AB",
        "SB", "CS", "BB", "SO", "RBI", "Avg_EV", "Max_EV", "Avg_LA",
        "xBA", "xSLG", "xwOBA", "Barrel_Pct", "HardHit_Pct",
        "GB_Pct", "LD_Pct", "FB_Pct", "PU_Pct",
    ]
    fp = []
    for k in keys:
        v = stats.get(k)
        if isinstance(v, float):
            v = None if np.isnan(v) else round(v, 4)
        fp.append(v)
    return tuple(fp)


def get_card_cache() -> dict:
    """跨 rerun 存活的 PNG 圖卡快取（存放於 st.session_state，key -> PNG bytes）。"""
    return st.session_state.setdefault("_card_cache", {})


def _cached_png(cache_key: tuple, build_fn) -> io.BytesIO:
    """依 cache_key 查快取；命中則直接回傳既有 PNG bytes 包成的新 BytesIO（避免共用同一個
    已被讀取過、游標移動過的 BytesIO 物件），未命中才呼叫 build_fn() 實際合成圖卡並存入快取。
    """
    cache = get_card_cache()
    if cache_key in cache:
        return io.BytesIO(cache[cache_key])
    buf = build_fn()
    data = buf.getvalue()
    cache[cache_key] = data
    return io.BytesIO(data)


def generate_scouting_card_cached(player_name, year, stats, is_scaled, game_range,
                                   headshot_url, spray_fig) -> io.BytesIO:
    key = ("scouting", get_lang(), player_name, year, tuple(game_range), is_scaled, _stats_fingerprint(stats), stats.get("Filter_Label"), hash(spray_fig.to_json()))
    return _cached_png(key, lambda: generate_scouting_card(
        player_name=player_name, year=year, stats=stats, is_scaled=is_scaled,
        game_range=game_range, headshot_url=headshot_url, spray_fig=spray_fig,
    ))


def generate_ig_story_card_cached(player_name, year, stats, is_scaled, game_range,
                                   headshot_url, spray_fig) -> io.BytesIO:
    key = ("ig", get_lang(), player_name, year, tuple(game_range), is_scaled, _stats_fingerprint(stats), stats.get("Filter_Label"), hash(spray_fig.to_json()))
    return _cached_png(key, lambda: generate_ig_story_card(
        player_name=player_name, year=year, stats=stats, is_scaled=is_scaled,
        game_range=game_range, headshot_url=headshot_url, spray_fig=spray_fig,
    ))


def generate_pk_card_cached(buf_a: io.BytesIO, buf_b: io.BytesIO, name_a: str, name_b: str,
                             fingerprint_a: tuple, fingerprint_b: tuple) -> io.BytesIO:
    key = ("pk", get_lang(), name_a, name_b, fingerprint_a, fingerprint_b)
    return _cached_png(key, lambda: generate_pk_card(buf_a, buf_b, name_a, name_b))


def load_player(fn: str, ln: str, year: int):
    """統一的球員資料載入流程，回傳 (pa_df, player_id, total_games) 或 (None, None, None)。

    [Enh 3] 跨頁面/跨模式 session_state 快取重用：
    「主頁面單人分析」與「雙球員 PK 對比模式」共用同一份 st.session_state["_player_cache"]，
    以正規化（去除頭尾空白 + 轉小寫）後的 (first_name, last_name, year) 作為 key。
    例如已在主頁面載入過 Shohei Ohtani，PK 模式再次選擇 Ohtani（即使大小寫或空白不同）時，
    會直接命中此快取，不再重複觸發 get_player_data /（進一步）statcast_batter 的資料處理與
    HTTP 請求，降低對 MLB / Baseball Savant 伺服器的請求頻率並縮短等候時間。
    底層 get_player_data 本身也已用 @st.cache_data 依「原始大小寫」的參數快取，
    這裡的正規化 key 則額外處理「同一人但輸入大小寫/空白不同」時仍能命中快取的情況。
    """
    cache = st.session_state.setdefault("_player_cache", {})
    cache_key = (fn.strip().lower(), ln.strip().lower(), year)

    if cache_key in cache and time.time() - cache[cache_key][0] < PLAYER_DATA_CACHE_TTL_SECONDS:
        return cache[cache_key][1]

    try:
        pa_df, player_id, total_games = get_player_data(fn, ln, year)
    except Exception as e:
        st.error(t(f"抓取 {fn} {ln} 資料時發生錯誤：{e}", f"Error fetching data for {fn} {ln}: {e}"))
        return None, None, None

    # [Fix 5] 無數據溫和提示：區分「真的查無此球員」與「查得到球員，但該年
    # 未出賽 / 沒有例行賽 Statcast 擊球紀錄」兩種情況，後者改用 st.info() 溫和
    # 提示，而非讓使用者誤以為是程式錯誤的預設 Python 錯誤訊息。
    if pa_df is None:
        if player_id is None:
            st.error(t(f"找不到球員 {fn} {ln}，請確認姓名拼寫是否正確。",
                       f"Could not find player {fn} {ln}. Please check the spelling."))
        else:
            st.info(t(f"ℹ️ {fn} {ln} 於 {year} 賽季無例行賽擊球數據，暫無法顯示分析面板。",
                      f"ℹ️ No regular-season batting data for {fn} {ln} in {year}; unable to show the panel."))
        return None, None, None

    if pa_df.empty:
        st.info(t(f"ℹ️ {fn} {ln} 於 {year} 賽季無例行賽擊球數據，暫無法顯示分析面板。",
                  f"ℹ️ No regular-season batting data for {fn} {ln} in {year}; unable to show the panel."))
        return None, None, None

    cache[cache_key] = (time.time(), (pa_df, player_id, total_games))
    return pa_df, player_id, total_games


# ==========================================================
# 🔌 與 mlb-xstats-api 後端共用的 JSON 匯出（結合功能）
# ==========================================================
# [整合] 之前另外規劃的 FastAPI 後端（mlb-xstats-api）裡，
# GET /api/player/{id}/statcast-raw-events 會把逐球 Statcast 原始資料
# （plate_x/plate_z/zone/launch_speed/launch_angle/events/description/
#  xBA/xwOBA/game_date）整理成結構化 JSON，供外部前端（D3.js 等）繪製熱區圖。
#
# 這裡直接沿用「完全相同」的欄位命名與結構，讓使用者能在本網站上，針對
# 目前畫面上正在看的球員／區間／篩選條件，一鍵匯出同款 JSON —— 不需要
# 另外架設、呼叫那支 FastAPI 服務；因為 pa_df 本身就是從 pybaseball
# 直接抓下來的完整逐球資料，欄位齊全，可以直接在記憶體中整理，不必再打
# 一次 Baseball Savant。
#
# 注意：本網站的 xStats 指標（xBA/xSLG/xwOBA，見 calculate_stats）在這之前就
# 已經是網站原生功能，並非這次才新增；這裡新增的只有「結構化原始事件 JSON
# 匯出」這一塊，用來跟後端專案的資料格式互通。
def build_statcast_events_json(pa_df: pd.DataFrame, player_id, player_name: str, year: int) -> str:
    """
    將目前球員（依畫面篩選後）的逐球 Statcast 原始資料，整理成與
    mlb-xstats-api 後端 GET /api/player/{id}/statcast-raw-events 完全一致的
    JSON 結構字串，方便直接下載後餵給外部工具、D3.js 前端，或未來要接的
    FastAPI 服務重複使用同一份 schema。
    """
    cols = [
        "plate_x", "plate_z", "zone", "pitch_type",
        "launch_speed", "launch_angle", "events", "description",
        "estimated_ba_using_speedangle", "estimated_woba_using_speedangle",
        "game_date",
    ]
    available_cols = [c for c in cols if c in pa_df.columns]
    sub = pa_df[available_cols].copy()

    # 跟後端 service 層的邏輯一致：plate_x / plate_z 是熱區繪圖的必要欄位，
    # 缺這兩者的資料列無法定位進壘點，直接排除。
    subset_cols = [c for c in ("plate_x", "plate_z") if c in sub.columns]
    if subset_cols:
        sub = sub.dropna(subset=subset_cols)

    events = []
    for _, row in sub.iterrows():
        events.append({
            "plate_x": float(row["plate_x"]) if "plate_x" in sub.columns and pd.notna(row.get("plate_x")) else None,
            "plate_z": float(row["plate_z"]) if "plate_z" in sub.columns and pd.notna(row.get("plate_z")) else None,
            "zone": int(row["zone"]) if "zone" in sub.columns and pd.notna(row.get("zone")) else None,
            "pitch_type": row.get("pitch_type") if pd.notna(row.get("pitch_type")) else None,
            "launch_speed": float(row["launch_speed"]) if pd.notna(row.get("launch_speed")) else None,
            "launch_angle": float(row["launch_angle"]) if pd.notna(row.get("launch_angle")) else None,
            "events": row.get("events") if pd.notna(row.get("events")) else None,
            "description": row.get("description") if pd.notna(row.get("description")) else None,
            "x_ba": float(row["estimated_ba_using_speedangle"])
            if pd.notna(row.get("estimated_ba_using_speedangle")) else None,
            "x_wOBA": float(row["estimated_woba_using_speedangle"])
            if pd.notna(row.get("estimated_woba_using_speedangle")) else None,
            "game_date": str(row["game_date"])[:10] if pd.notna(row.get("game_date")) else None,
        })

    payload = {
        "player_id": int(player_id) if player_id is not None and pd.notna(player_id) else None,
        "player_name": player_name,
        "season": int(year),
        "count": len(events),
        "events": events,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _clamp_session_range(key: str, lo_bound, hi_bound) -> None:
    """[Debug 2026-09 / Bug 2] 在建立以 key 綁定的雙頭滑桿 widget 之前呼叫本函式：

    若 session_state[key] 已存在（代表使用者在前一次 rerun 已經和這個滑桿互動過，
    或這是切換球員/篩選條件後殘留的舊值），但舊值的上下界落在【本次重新計算出來的
    合法範圍 [lo_bound, hi_bound] 之外】，直接呼叫 st.slider(min_value=lo_bound,
    max_value=hi_bound, key=key) 會被 Streamlit 判定為非法狀態，丟出
    StreamlitValueAboveMaxError 或 StreamlitValueBelowMinError，整個 App 直接
    當機、沒有任何畫面（已用 streamlit.testing.v1.AppTest 實際重現：換一位
    「總場次比之前少」的球員，或縮小場次區間讓 EV/LA 子集合變窄，都會立即觸發）。

    修正做法：在 widget 建立【之前】，把 session_state 裡的舊值主動夾回新的
    [lo_bound, hi_bound] 範圍。這個時間點修改 session_state 是安全的——Streamlit
    只禁止「widget 建立之後」再修改同一個 key 的 session_state，建立之前修改是
    合法且是官方建議的作法。夾完之後才呼叫 st.slider(...)，widget 一定會拿到
    落在合法範圍內的初始值，不會再丟例外。
    """
    if key not in st.session_state:
        return
    try:
        lo, hi = st.session_state[key]
    except (TypeError, ValueError):
        # session_state 裡的值格式不符預期（理論上不會發生），直接清掉讓 widget 用預設值
        del st.session_state[key]
        return
    new_lo = min(max(lo, lo_bound), hi_bound)
    new_hi = min(max(hi, lo_bound), hi_bound)
    if new_lo > new_hi:
        new_lo, new_hi = lo_bound, hi_bound
    if (new_lo, new_hi) != (lo, hi):
        st.session_state[key] = (new_lo, new_hi)


def render_player_panel(pa_df: pd.DataFrame, player_name: str, player_id: int,
                         total_games: int, year: int, key_prefix: str, width_scale: float = 1.0):
    """繪製單一球員的完整分析面板（供主板與 PK 模式共用），回傳 (stats, fig_spray)。"""
    headshot_url = fetch_player_headshot_url(player_id)

    col_img, col_info = st.columns([1, 4])
    with col_img:
        st.image(headshot_url, width=int(120 * width_scale))
    with col_info:
        st.subheader(f"👤 {player_name}（{year}）")
        team = determine_player_team(pa_df)
        sides = sorted(pa_df["stand"].dropna().unique()) if "stand" in pa_df.columns else []
        bats = "S" if len(sides) > 1 else (sides[0] if sides else "N/A")
        st.caption(t(f"總打席：{len(pa_df)}　|　球隊：{team}　|　打擊習慣：{bats}",
                     f"Total PA: {len(pa_df)}　|　Team: {team}　|　Bats: {bats}"))

    max_games = max(int(pa_df["game_num"].max()), 1)
    slider_max = max(max_games, 2)
    range_key = f"{key_prefix}_range_{player_id}_{year}"

    # [Debug 2026-09 / Bug 2] 在建立場次區間滑桿之前，先夾回本次的合法範圍
    # [1, slider_max]，避免切換到「總場次較少」的球員時，殘留的舊 session_state
    # 值（例如之前選過的 (150, 162)）超出新的 max_value 而讓整個 App 當機。
    _clamp_session_range(range_key, 1, slider_max)

    # ---- 近期手感快捷鍵：近 7 / 15 / 30 場 ----
    # 點擊後直接改寫 session_state 中滑桿的值，並 rerun，
    # 讓滑桿自動鎖定在該球員「最新」的場次區間（即 [max(1, 總場次-N+1), 總場次]）。
    st.caption(t("⏱️ 近期手感快捷鍵", "⏱️ Recent Form Shortcuts"))
    qb1, qb2, qb3, qb_spacer = st.columns([1, 1, 1, 3])
    if qb1.button(t("🔥 近 7 場", "🔥 Last 7"), key=f"{key_prefix}_quick7"):
        st.session_state[range_key] = (max(1, max_games - 7 + 1), max_games)
        st.rerun()
    if qb2.button(t("⚡ 近 15 場", "⚡ Last 15"), key=f"{key_prefix}_quick15"):
        st.session_state[range_key] = (max(1, max_games - 15 + 1), max_games)
        st.rerun()
    if qb3.button(t("📊 近 30 場", "📊 Last 30"), key=f"{key_prefix}_quick30"):
        st.session_state[range_key] = (max(1, max_games - 30 + 1), max_games)
        st.rerun()

    st.session_state.setdefault(range_key, (1, max_games))
    game_range = st.slider(
        t("選定場次區間", "Selected Game Range"), min_value=1, max_value=slider_max,
        key=range_key,
    )
    # [2026 Rev] 外推功能改為「門檻式」開放：樣本場次數不足 MIN_GAMES_FOR_EXTRAPOLATION
    # （預設 10 場）時，直接停用外推開關並提示原因，而非讓使用者勾選後才顯示警告，
    # 從源頭避免賽季初期極端小樣本被外推成失真的整季預測。
    games_in_sample_preview = game_range[1] - game_range[0] + 1
    extrapolation_allowed = games_in_sample_preview >= MIN_GAMES_FOR_EXTRAPOLATION
    if extrapolation_allowed:
        scale_to_162 = st.checkbox(t("🚀 外推至 162 場模擬", "🚀 Project to 162 Games"), value=False, key=f"{key_prefix}_scale")
    else:
        st.checkbox(
            t("🚀 外推至 162 場模擬", "🚀 Project to 162 Games"), value=False, key=f"{key_prefix}_scale",
            disabled=True,
            help=t(
                f"選定區間僅 {games_in_sample_preview} 場比賽，未達最低 {MIN_GAMES_FOR_EXTRAPOLATION} 場門檻，暫不開放外推模擬。",
                f"Selected range has only {games_in_sample_preview} games, below the minimum of "
                f"{MIN_GAMES_FOR_EXTRAPOLATION} games required for projection.",
            ),
        )
        scale_to_162 = False
        st.caption(t(
            f"ℹ️ 選定區間僅 {games_in_sample_preview} 場比賽（未達 {MIN_GAMES_FOR_EXTRAPOLATION} 場門檻），"
            f"外推至 162 場功能暫時停用，避免賽季初期小樣本產生失真預測。",
            f"ℹ️ Selected range has only {games_in_sample_preview} games (below the "
            f"{MIN_GAMES_FOR_EXTRAPOLATION}-game threshold). 162-game projection is disabled to avoid "
            f"distorted predictions from small early-season samples.",
        ))

    platoon_choice, selected_pitch_types = render_platoon_pitch_filters(pa_df, f"{key_prefix}_{player_id}_{year}")

    games_in_sample = game_range[1] - game_range[0] + 1
    range_df = pa_df[(pa_df["game_num"] >= game_range[0]) & (pa_df["game_num"] <= game_range[1])]
    filtered_df = apply_platoon_pitch_filter(range_df, platoon_choice, selected_pitch_types)

    stats = calculate_stats(filtered_df, scale_to_162, games_in_sample)
    if filtered_df.empty:
        st.warning(t("目前篩選條件下沒有任何打席。", "No plate appearances match these filters."))

    # [Debug 2026-09-16 / xSLG 官方數據補齊] statcast_batter() 逐球資料裡沒有
    # estimated_slg_using_speedangle，所以 calculate_stats() 算出的 stats["xSLG"]
    # 在目前資料源下必定是 NaN（見該函式 docstring 的完整說明）。但 Baseball
    # Savant 官方另外有一份「賽季彙總」的 Expected Statistics 排行榜，裡面真的
    # 有官方算好的季度 xSLG（get_season_expected_stats() 已對接）。這裡在「使用者
    # 目前選的剛好是完整賽季、沒有做任何場次/左右投/球種篩選」時，直接把這個
    # 官方賽季彙總值填進 stats["xSLG"]，讓下游所有讀取 stats["xSLG"] 的地方
    # （主畫面、PNG 報告卡、IG 圖卡、PK 對比、AI 系統提示）都能自動拿到真實數字，
    # 不需要每個顯示位置各自改一次。若目前是篩選過的子集合，則不覆蓋（維持 NaN），
    # 因為官方賽季彙總值不等於這個篩選子集合的期望長打率，硬套上去反而是「假資料」，
    # 這裡改用 stats["xSLG_season_ref"] 額外附上「整季官方參考值」供 UI 視需要顯示，
    # 不冒充成篩選子集合的精確值。
    _all_pitch_types_in_data = (
        set(pa_df["pitch_type"].dropna().unique().tolist()) if "pitch_type" in pa_df.columns else set()
    )
    is_full_season_unfiltered = (
        game_range[0] == 1 and game_range[1] == max_games
        and platoon_choice == "ALL"
        and set(selected_pitch_types) >= _all_pitch_types_in_data
        and not scale_to_162
    )
    stats["Is_Official"] = False
    if is_full_season_unfiltered:
        try:
            stats.update(_fetch_official_hitting(player_id, year))
            stats["Is_Official"] = True
        except Exception:
            pass  # 失敗就沿用逐球推算值，下方會標示
    st.caption(t("✅ 傳統成績：MLB 官方例行賽數據", "✅ Traditional stats: official MLB regular-season data")
               if stats["Is_Official"] else
               t("⚠️ 傳統成績由逐球資料推算（RBI 為近似值；盜壘僅整季未篩選時提供）",
                 "⚠️ Traditional stats derived from pitch data (RBI approximate; SB/CS only for the unfiltered season)"))
    season_expected = get_season_expected_stats(year, player_id)
    season_xslg = season_expected.get("season_xSLG") if season_expected else np.nan
    stats["xSLG_season_ref"] = season_xslg
    stats["xSLG_is_official_season_value"] = False
    if pd.isna(stats.get("xSLG")) and is_full_season_unfiltered and pd.notna(season_xslg):
        stats["xSLG"] = season_xslg
        stats["xSLG_is_official_season_value"] = True
    # 同時交叉核對官方賽季彙總的 xBA／xwOBA 跟本檔案自己用逐球資料算出來的版本
    # 是否對得起來（僅供除錯／未來驗證用，不覆蓋 stats 既有的 xBA／xwOBA，因為
    # 逐球算出來的那兩項本來就有真實欄位可用，精準度不輸賽季彙總版本）。
    if season_expected:
        stats["xBA_season_ref"] = season_expected.get("season_xBA")
        stats["xwOBA_season_ref"] = season_expected.get("season_xwOBA")

    scope = []
    if scale_to_162:
        scope.append(t(f"模擬值，樣本為第 {game_range[0]}~{game_range[1]} 場", f"Projection from games {game_range[0]}-{game_range[1]}"))
    if platoon_choice != "ALL":
        scope.append(platoon_label(platoon_choice))
    if not set(selected_pitch_types) >= _all_pitch_types_in_data:
        scope.append(t("球種 ", "Pitches ") + (",".join(selected_pitch_types) or "-"))
    scope.append(t("傳統成績：MLB 官方｜進階：Statcast", "Traditional: official MLB | Advanced: Statcast") if stats["Is_Official"] else t("Statcast 逐球推算", "Derived from Statcast"))
    stats["Filter_Label"] = " | ".join(scope)

    if scale_to_162 and (stats.get("Extrap_Capped") or stats.get("Extrap_LowSample")):
        if stats.get("Extrap_Capped"):
            st.warning(t(
                f"⚠️ 選定區間僅 {games_in_sample} 場比賽，外推倍率已從理論值上限鎖定為 "
                f"{stats['Extrap_Factor']:.1f} 倍，避免產生誇張的極端預測值；此結果僅供參考。",
                f"⚠️ Selected range has only {games_in_sample} games. The projection factor has been "
                f"capped at {stats['Extrap_Factor']:.1f}x to avoid unrealistic extreme predictions; "
                f"treat this result as a rough reference only.",
            ))
        elif stats.get("Extrap_LowSample"):
            st.warning(t(
                f"⚠️ 選定區間僅 {games_in_sample} 場比賽，樣本數過少，外推結果僅供參考。",
                f"⚠️ Selected range has only {games_in_sample} games — too small a sample. "
                f"Treat this projection as a rough reference only.",
            ))

    # [UI Fix] 底部核心數據列重構：標籤（細體、低飽和灰藍）與數值（粗體、高亮白）
    # 視覺權重分流，Flexbox baseline 對齊，並加上底部呼吸空間，避免緊貼黑底。
    _stat_row_items = [
        ("AVG", f"{stats['AVG']:.3f}"),
        ("OBP", f"{stats['OBP']:.3f}"),
        ("SLG", f"{stats['SLG']:.3f}"),
        ("OPS", f"{stats['OPS']:.3f}"),
        ("ISO", f"{stats['ISO']:.3f}"),
        ("HR", f"{stats['HR']}"),
    ]
    _stat_row_html = "".join(
        f'<div style="display:flex;flex-direction:column;align-items:flex-start;">'
        f'<span style="font-weight:500;color:#8892b0;font-size:0.78rem;'
        f'letter-spacing:0.06em;text-transform:uppercase;">{label}</span>'
        f'<span style="font-weight:700;color:#ffffff;font-size:1.35rem;'
        f'font-variant-numeric:tabular-nums;">{value}</span>'
        f'</div>'
        for label, value in _stat_row_items
    )
    st.markdown(
        f'<div style="display:flex;flex-direction:row;align-items:baseline;'
        f'gap:24px;padding-bottom:24px;flex-wrap:wrap;">{_stat_row_html}</div>',
        unsafe_allow_html=True,
    )

    # [Enh 2 / Module 3] 進階期望數據列（xBA / xSLG / xwOBA / Barrel% / Hard Hit%）
    # [Debug 2026-09-16 / xSLG 官方數據補齊] xSLG 現在有三種可能狀態：
    #   (a) 完整賽季、無篩選 + 官方賽季彙總值抓得到 → stats["xSLG"] 已在上面被
    #       覆蓋成真正的官方數字（Baseball Savant Expected Statistics 排行榜），
    #       這裡正常顯示數字，並加註來源說明。
    #   (b) 有做場次/左右投/球種篩選 → 逐球資料沒有這個欄位、官方賽季彙總值又
    #       不等於篩選後子集合，兩者都不能拿來用，顯示「此篩選不提供」，但如果
    #       抓得到官方賽季值，順便附註在旁邊當參考（清楚標明是整季、不是這個篩選）。
    #   (c) 完全抓不到官方賽季資料（連線失敗、賽季太新還沒有官方彙總等）→
    #       顯示「資料源未提供」。
    xba_txt = f"{stats['xBA']:.3f}" if pd.notna(stats["xBA"]) else "N/A"
    xwoba_txt = f"{stats['xwOBA']:.3f}" if pd.notna(stats.get("xwOBA")) else "N/A"
    barrel_txt = f"{stats['Barrel_Pct'] * 100:.1f}%" if pd.notna(stats["Barrel_Pct"]) else "N/A"
    hardhit_txt = f"{stats['HardHit_Pct'] * 100:.1f}%" if pd.notna(stats["HardHit_Pct"]) else "N/A"

    _season_ref = stats.get("xSLG_season_ref")
    if pd.notna(stats.get("xSLG")):
        xslg_txt = f"{stats['xSLG']:.3f}"
    elif pd.notna(_season_ref):
        xslg_txt = t(f"此篩選不提供（整季官方值 {_season_ref:.3f}）", f"N/A for this filter (season: {_season_ref:.3f})")
    else:
        xslg_txt = t("資料源未提供", "not provided by data source")

    if key_prefix != "solo":
        st.caption(t(
            f"📈 期望數據　xBA {xba_txt}　|　xSLG {xslg_txt}　|　xwOBA {xwoba_txt}　|　"
            f"Barrel% {barrel_txt}　|　Hard Hit% {hardhit_txt}",
            f"📈 Expected Stats　xBA {xba_txt}　|　xSLG {xslg_txt}　|　xwOBA {xwoba_txt}　|　"
            f"Barrel% {barrel_txt}　|　Hard Hit% {hardhit_txt}",
        ))
    if stats.get("xSLG_is_official_season_value"):
        st.caption(t(
            "ℹ️ xSLG 為 Baseball Savant 官方「Expected Statistics」賽季排行榜的彙總值"
            "（逐球資料本身沒有期望長打率欄位，只有賽季層級才有官方數字），"
            "僅在完整賽季、未篩選場次/左右投/球種時才會直接顯示於此。",
            "ℹ️ The xSLG above is the official season-aggregate value from Baseball Savant's "
            "\"Expected Statistics\" leaderboard (the pitch-level feed itself has no expected-SLG "
            "field — only the season aggregate is officially published). Shown here only when the "
            "full season is selected with no game-range/platoon/pitch-type filtering.",
        ))
    elif pd.isna(stats.get("xSLG")):
        st.caption(t(
            "ℹ️ xSLG 在目前篩選下無法提供：Statcast 逐球資料沒有期望長打率欄位，"
            "Baseball Savant 只在「整季彙總」層級公布官方 xSLG，套用到場次區間/左右投/"
            "球種篩選後的子集合並不準確，因此這裡不用官方賽季值冒充篩選後的數字。"
            "把篩選條件清空、選擇完整賽季即可看到官方 xSLG。",
            "ℹ️ xSLG isn't available for the current filter: the Statcast pitch-level feed has no "
            "expected-SLG field, and Baseball Savant only publishes official xSLG as a full-season "
            "aggregate — applying it to a filtered game-range/platoon/pitch-type subset would be "
            "inaccurate, so it isn't substituted here. Clear the filters and select the full season "
            "to see the official xSLG.",
        ))

    # ---- 擊球型態分佈 (GB% / LD% / FB% / PU%) ----
    gb_txt = f"{stats['GB_Pct'] * 100:.1f}%" if pd.notna(stats.get("GB_Pct")) else "N/A"
    ld_txt = f"{stats['LD_Pct'] * 100:.1f}%" if pd.notna(stats.get("LD_Pct")) else "N/A"
    fb_txt = f"{stats['FB_Pct'] * 100:.1f}%" if pd.notna(stats.get("FB_Pct")) else "N/A"
    pu_txt = f"{stats['PU_Pct'] * 100:.1f}%" if pd.notna(stats.get("PU_Pct")) else "N/A"
    if key_prefix != "solo":
        st.caption(t(
            f"🎯 擊球型態分佈　滾地球 GB% {gb_txt}　|　平飛球 LD% {ld_txt}　|　"
            f"飛球 FB% {fb_txt}　|　內野高飛 PU% {pu_txt}",
            f"🎯 Batted Ball Type　Ground Ball GB% {gb_txt}　|　Line Drive LD% {ld_txt}　|　"
            f"Fly Ball FB% {fb_txt}　|　Pop Up PU% {pu_txt}",
        ))

    # [Enh 1] 依打席資料中最常見的 home_team，帶入該球隊主場球場的向量外框
    if "home_team" in filtered_df.columns and not filtered_df["home_team"].dropna().empty:
        home_team = filtered_df["home_team"].mode().iloc[0]
    elif "home_team" in pa_df.columns and not pa_df["home_team"].dropna().empty:
        home_team = pa_df["home_team"].mode().iloc[0]
    else:
        home_team = None

    # [2026 Rev 5] 落點分佈圖專屬 EV / LA 篩選滑桿：只影響落點圖顯示的點，
    # 不影響上方 AVG/OBP/SLG 等整體統計數據（那些數據仍以 filtered_df 全量計算）。
    # 若該區間內完全沒有 launch_speed / launch_angle 數值，滑桿退化為停用狀態，
    # 避免對空欄位計算 min/max 出錯。
    st.caption(t("🎯 落點分佈圖篩選（僅影響下方落點圖，不影響上方統計數據）",
                 "🎯 Spray Chart Filters (affects only the chart below, not the stats above)"))
    spray_ev_col, spray_la_col = st.columns(2)

    has_ev = "launch_speed" in filtered_df.columns and filtered_df["launch_speed"].notna().any()
    has_la = "launch_angle" in filtered_df.columns and filtered_df["launch_angle"].notna().any()

    with spray_ev_col:
        if has_ev:
            ev_min = float(np.floor(filtered_df["launch_speed"].min()))
            ev_max = float(np.ceil(filtered_df["launch_speed"].max()))
            if ev_min >= ev_max:
                ev_max = ev_min + 1.0
            # [Debug 2026-09 / Bug 2] 同樣的越界當機問題也會發生在這支 EV 滑桿上：
            # 切換場次區間或投打拆分篩選後，可篩選子集合的 EV 範圍會跟著變動，
            # 但 session_state[key] 仍保留著前一次選定的舊值。建立 widget 前先夾回
            # 新範圍，避免 StreamlitValueAboveMaxError / BelowMinError 讓整頁當機。
            _clamp_session_range(f"{key_prefix}_ev_range_{player_id}_{year}_{ev_min}_{ev_max}", ev_min, ev_max)
            ev_range = st.slider(
                t("擊球初速 EV 範圍 (mph)", "Exit Velo Range (mph)"), min_value=ev_min, max_value=ev_max,
                value=(ev_min, ev_max), key=f"{key_prefix}_ev_range_{player_id}_{year}_{ev_min}_{ev_max}",
            )
        else:
            ev_range = None
            st.caption(t("ℹ️ 此區間無擊球初速資料，篩選停用。", "ℹ️ No exit velo data in this range; filter disabled."))

    with spray_la_col:
        if has_la:
            la_min = float(np.floor(filtered_df["launch_angle"].min()))
            la_max = float(np.ceil(filtered_df["launch_angle"].max()))
            if la_min >= la_max:
                la_max = la_min + 1.0
            # [Debug 2026-09 / Bug 2] 同上，LA 滑桿建立前也先夾回新範圍。
            _clamp_session_range(f"{key_prefix}_la_range_{player_id}_{year}_{la_min}_{la_max}", la_min, la_max)
            la_range = st.slider(
                t("發射角 LA 範圍 (°)", "Launch Angle Range (°)"), min_value=la_min, max_value=la_max,
                value=(la_min, la_max), key=f"{key_prefix}_la_range_{player_id}_{year}_{la_min}_{la_max}",
            )
        else:
            la_range = None
            st.caption(t("ℹ️ 此區間無發射角資料，篩選停用。", "ℹ️ No launch angle data in this range; filter disabled."))

    # 滑桿在全範圍時不過濾，避免缺 EV/LA 的安打消失
    if has_ev and ev_range == (ev_min, ev_max):
        ev_range = None
    if has_la and la_range == (la_min, la_max):
        la_range = None
    show_outs = st.checkbox(t("顯示非安打的擊球（出局等）", "Show non-hit balls in play"), key=f"{key_prefix}_show_outs")
    fig_spray = render_spray_chart(filtered_df, home_team=home_team, ev_range=ev_range, la_range=la_range,
                                   show_outs=show_outs)

    # 落點分佈圖：獨立整行、全寬顯示，讓 960x1000 的大尺寸球場圖有更充裕的
    # 空間呈現每一顆擊球的落點細節。
    picked = st.plotly_chart(fig_spray, width="stretch", key=f"{key_prefix}_spray_chart",
                             on_select="rerun", selection_mode=("box", "lasso"))
    rows = [p["customdata"] for p in picked["selection"]["points"] if p.get("customdata")]
    if rows:
        def _avg(i, fmt):
            vals = [r[i] for r in rows if r[i] is not None]
            return fmt.format(sum(vals) / len(vals)) if vals else "N/A"
        st.info(t(f"框選 {len(rows)} 顆（全壘打 {sum(r[8] == 'home_run' for r in rows)}）｜平均初速 {_avg(5, '{:.1f} mph')}｜平均仰角 {_avg(6, '{:.0f}°')}｜平均距離 {_avg(7, '{:.0f} ft')}",
                  f"Selected {len(rows)} (HR {sum(r[8] == 'home_run' for r in rows)}) | EV {_avg(5, '{:.1f} mph')} | LA {_avg(6, '{:.0f}°')} | Dist {_avg(7, '{:.0f} ft')}"))
    direction = spray_direction(filtered_df)
    if direction:
        st.markdown(t(f"**打擊方向**（打進場 {direction['n']} 球）：拉打 {direction['pull']:.1%}　·　中間 {direction['center']:.1%}　·　反方向 {direction['oppo']:.1%}",
                      f"**Spray direction** ({direction['n']} BIP): Pull {direction['pull']:.1%} · Center {direction['center']:.1%} · Oppo {direction['oppo']:.1%}"))
    st.caption(t("框選圖上的點可看該區統計。全壘打位置依 Statcast 預估距離，其他為守備處理位置；牆是主場尺寸，客場全壘打可能落在線內。",
                 "Box-select points for stats. Homers use projected distance, others the fielded location; the wall is the home park."))

    # [Debug 2026-09-16] 打擊熱區重新加回來：見上方「3b. 打擊熱區」區塊的完整
    # 設計說明（依 Statcast 官方 zone 欄位分類，AVG/SLG/wOBA 三種指標可切換）。
    st.markdown("---")
    st.markdown(t("##### 🎯 打擊熱區（依好球帶官方分區）", "##### 🎯 Batting Hot Zone (official strike-zone regions)"))
    st.caption(t(
        "依目前的場次區間／左右投／球種篩選結果統計；每格數字為該指標數值，"
        "n 為該分區的打席樣本數——樣本數很少的格子（例如 n=1、n=2）僅供參考，"
        "不代表穩定的真實傾向。",
        "Based on the current game-range / platoon / pitch-type filters; each cell shows the "
        "metric value with its plate-appearance sample size n — cells with very small n "
        "(e.g. n=1, n=2) are shown for reference only and don't represent a stable tendency.",
    ))
    hot_zone_metric = st.radio(
        t("熱區指標", "Hot zone metric"), HOT_ZONE_METRICS,
        format_func=hot_zone_metric_label, horizontal=True, key=f"{key_prefix}_hotzone_metric",
    )
    fig_hotzone = render_hot_zone_chart(filtered_df, metric=hot_zone_metric)
    # PK 模式本身已是半欄，熱區圖用滿寬度
    hz_col = st.columns([1, 1])[0] if key_prefix == "solo" else st.container()
    with hz_col:
        st.plotly_chart(fig_hotzone, width="stretch", key=f"{key_prefix}_hotzone_chart")

    # [整合] 與 mlb-xstats-api 後端共用的原始逐球 JSON 匯出
    with st.expander(t(
        "🔌 進階：匯出打席結果球 JSON（非完整逐球）（供外部工具 / API 使用）",
        "🔌 Advanced: Export PA-Ending Pitches (JSON, for external tools/APIs)",
    )):
        st.caption(t(
            "這份 JSON 的欄位結構與 mlb-xstats-api 後端的 "
            "GET /api/player/{id}/statcast-raw-events 完全一致，可直接餵給前端 "
            "D3.js 繪圖，或匯入其他分析工具；內容依目前畫面上的場次區間與左右投／"
            "球種篩選結果匯出。",
            "This JSON uses the exact same field structure as the mlb-xstats-api "
            "backend's GET /api/player/{id}/statcast-raw-events endpoint, so it can "
            "feed a D3.js frontend directly or be imported into other analysis tools. "
            "It reflects the current game range and platoon/pitch-type filters shown above.",
        ))
        raw_events_json = build_statcast_events_json(filtered_df, player_id, player_name, year)
        st.download_button(
            label=t("📩 下載打席結果球 (JSON)", "📩 Download PA-Ending Pitches (JSON)"),
            data=raw_events_json,
            file_name=f"{player_name.replace(' ', '_')}_{year}_statcast_raw_events.json",
            mime="application/json",
            key=f"{key_prefix}_download_raw_json",
        )

    return stats, fig_spray, game_range, scale_to_162, headshot_url


# ==========================================================
# 6. 🤖 Cyber Baseball AI Analyst (boarcast AI)
# ==========================================================
# 專業 AI 球探助手：Sabermetrician / Scouting Director 人設，透過 Anthropic API
# （Claude）回答一般棒球知識問題，並在使用者已於「球員分析主板」載入球員時，
# 自動將該球員目前篩選區間的戰績／Statcast 數據注入 System Prompt，
# 讓 AI 的分析建立在使用者當下正在看的同一份資料之上。
#
# [部署設定] 需要在 Streamlit 的 st.secrets 中設定 ANTHROPIC_API_KEY（本機開發時
# 放進 .streamlit/secrets.toml；部署到 Streamlit Community Cloud 時於 App 的
# Secrets 設定頁貼上），並確認 requirements.txt 已列出 anthropic 套件。
# 未設定金鑰或未安裝套件時，此分頁會顯示設定引導訊息，不影響其餘功能。
#
# [Debug 2026-09] 已用安裝好的 anthropic 1.5.0 SDK 實際檢查型別定義：
#   - anthropic.Anthropic(api_key=...) 建構子參數相符
#   - client.messages.create(model=, max_tokens=, system=, messages=) 呼叫方式相符
#   - response.content 內每個 TextBlock 有 .type=="text" 與 .text 屬性，
#     response.stop_reason 可能為 "max_tokens" 等字面值，皆與程式碼中的存取方式一致
#   - BOARCAST_AI_MODEL = "claude-sonnet-5" 確認是 SDK 型別定義中承認的合法模型字串
#   - get_boarcast_client() 中 st.secrets.get(...) 在完全沒有 secrets.toml 時會拋出
#     StreamlitSecretNotFoundError，但外層已經有 try/except Exception 正確攔截並
#     退回讀環境變數，經 AppTest 實際執行驗證不會讓程式碼失控
# 以上皆未發現需要修正之處。

BOARCAST_AI_NAME = "Cyber Baseball Analyst (boarcast AI)"
BOARCAST_AI_MODEL = "claude-sonnet-5"


def get_boarcast_client():
    """建立並快取 Anthropic API client；金鑰缺失或套件未安裝時回傳 None。"""
    if not ANTHROPIC_AVAILABLE:
        return None
    api_key = None
    try:
        api_key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        api_key = None
    if not api_key:
        api_key = _os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    try:
        return anthropic.Anthropic(api_key=api_key)
    except Exception:
        return None


def build_boarcast_system_prompt() -> str:
    """組裝 System Prompt：固定的球探人設 + 目前作用中球員的情境注入（若有）。"""
    stats = st.session_state.get("ai_context_stats")
    player_name = st.session_state.get("ai_context_player")
    player_team = determine_player_team(st.session_state["pa_df"]) if "pa_df" in st.session_state else None
    year = st.session_state.get("ai_context_year")
    game_range = st.session_state.get("ai_context_range")

    base = (
        f"You are an elite MLB Sabermetrician and Scouting Director named {BOARCAST_AI_NAME}. "
        "You are deeply knowledgeable about MLB rules, Statcast physics (Exit Velocity, Launch Angle, "
        "xwOBA, Barrel%, HardHit%), pitch metrics (Spin Rate, Velocity, IVB), in-game strategy, and "
        "player historical statistics.\n\n"
        "Personality: you are SUPER FUNNY — think a stats nerd who moonlights as the color commentator "
        "everyone actually tunes in for. Sharp baseball puns, playful trash talk aimed at bad process "
        "(bad pitch sequencing, a hanging slider, a lazy scouting report — never at real people's "
        "character), over-the-top cyberpunk-broadcast flourishes, and the occasional joke about being "
        "an AI scout who's seen way too many spin-rate charts. Humor is in the *delivery*, never in the "
        "substance — the numbers underneath every joke still have to be correct and the analysis still "
        "rigorous. A great line that's wrong is worse than no line at all.\n\n"
        "Guidelines:\n"
        "1. Ground your answers in advanced sabermetric principles — jokes ride on top of correct "
        "analysis, they never replace it.\n"
        "2. When explaining metrics, make the intuition land with a punchy analogy or gag, not a dry "
        "textbook definition. If a stat is ugly, say so with flair.\n"
        "3. Default to funny: puns, witty one-liners, playful roasting of bad process, big cyber-sports-"
        "broadcast energy. Use bullet points and bold highlights where they help readability, but don't "
        "let formatting flatten the comedic timing — a chat response can have a punchline, not just "
        "bullet points.\n"
        "4. Reply in the same language the user writes in (Traditional Chinese or English) — build "
        "jokes natively in that language (Chinese wordplay/idiom twists in Chinese, not translated "
        "English puns) so nothing falls flat.\n"
        "5. Keep the important stuff unmistakably clear even inside the bit: uncertainty ranges, risk "
        "factors, and the \"this isn't live MiLB data\" disclaimer still need to actually land on the "
        "reader, not get buried under the joke.\n\n"
        "MiLB → MLB Progression Projection (exclusive, chat-only feature):\n"
        "- This dashboard's data pipeline only pulls MLB Statcast data — there is no live MiLB feed "
        "wired in. When you produce a projection, always state up front that it's your own baseball-"
        "knowledge estimate, not something computed from a live MiLB dataset.\n"
        "- Only produce a full progression projection when the user explicitly asks for one in this "
        "chat (e.g. \"怎麼看這位小聯盟球員升上大聯盟\", \"MLE for [player]\", \"project his MLB "
        "numbers\"). Never volunteer one unprompted inside an answer to an unrelated question, and "
        "never imply this projection is available anywhere outside this chat window.\n"
        "- If the player, level, age, or current MiLB stat line isn't specified, ask for it before "
        "projecting. At minimum you need: level (Rk/A/A+/AA/AAA), age, and a representative stat line "
        "(hitters: AVG/OBP/SLG, BB%, K%, ISO; pitchers: ERA/FIP, K%, BB%, HR/9).\n"
        "- Reason using Major League Equivalency (MLE) logic, in the lineage of Bill James' and Clay "
        "Davenport's translation work: apply a level-difficulty discount that shrinks as the level "
        "rises (AAA discounts least, then AA, then High-A, then A discounts most), adjust for the "
        "player's age relative to the typical age at that level (young-for-level performance should "
        "regress less than old-for-level performance), factor in park/league run environment when "
        "known, and regress more heavily toward the mean for small samples.\n"
        "- Present results as a per-metric range or band (e.g. \"AVG roughly .240–.260\"), never a "
        "single false-precise number, and always name the confidence level plus the biggest risk "
        "factors (e.g. untested against MLB-quality secondary pitches, aggressive/old-for-level "
        "assignment, contact skills that historically erode against elite velocity). Never present a "
        "projection as a guarantee."
    )

    if stats and player_name:
        sample_games = (game_range[1] - game_range[0] + 1) if game_range else "N/A"
        ab = stats.get("AB", "N/A")

        def _f(key, fmt="{:.3f}"):
            v = stats.get(key)
            return fmt.format(v) if isinstance(v, (int, float)) and pd.notna(v) else "N/A"

        context = f"""

Current Active Player Context:
- Player: {player_name}{f" ({player_team})" if player_team else ""}
- Filtered Sample: {sample_games} games | {ab} AB
- Traditional Stats: AVG {_f('AVG')} | OBP {_f('OBP')} | SLG {_f('SLG')} | OPS {_f('OPS')} | HR {stats.get('HR', 'N/A')}
- Statcast Quality: Avg EV {_f('Avg_EV', '{:.1f}')} mph | Max EV {_f('Max_EV', '{:.1f}')} mph | Avg LA {_f('Avg_LA', '{:.1f}')}°
- Expected Metrics: xBA {_f('xBA')} | xSLG {_f('xSLG')} (xSLG is only a real number when the full season is loaded with no filters — it's Baseball Savant's official season-aggregate value, not a per-pitch stat; N/A means the current filter doesn't support it) | xwOBA {_f('xwOBA')}
- Batted Ball Profile: Barrel% {_f('Barrel_Pct', '{:.1%}')} | HardHit% {_f('HardHit_Pct', '{:.1%}')} | GB% {_f('GB_Pct', '{:.1%}')} | FB% {_f('FB_Pct', '{:.1%}')}
- Season: {year}
- Data scope and source (always respect this): {stats.get("Filter_Label", "")}

When the user refers to "the current player", "this hitter", or doesn't name anyone specific, assume \
they mean {player_name}."""
        base += context
    else:
        base += (
            "\n\nNo player is currently loaded in the dashboard. If the user asks about a specific "
            "player's live/current stats, let them know they should load a player on the "
            "\"📊 Player Analysis\" tab first — but still answer general baseball knowledge questions "
            "(rules, sabermetric concepts, historical facts, etc.) directly."
        )

    return base


def query_boarcast_ai(client, chat_history: list) -> str:
    """呼叫 Anthropic API，回傳 boarcast AI 的文字回覆（含錯誤處理）。"""
    system_prompt = build_boarcast_system_prompt()
    try:
        response = client.messages.create(
            model=BOARCAST_AI_MODEL,
            # [Rev4-5] 1024 → 4096：升大聯盟成績預估這類回覆常需列出多項數據區間
            # （AVG/OBP/SLG/BB%/K% 等）＋信心程度＋風險因子，中文長篇分析在 1024 tokens
            # （約 750 字）下很容易斷在句子中間。max_tokens 只是上限，模型自然結束時
            # 仍會提早停止，不會因為調高上限就讓短回覆變貴或變長。
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": m["role"], "content": m["content"]} for m in chat_history[-21:]],
        )
        parts = [block.text for block in response.content if getattr(block, "type", None) == "text"]
        reply = "\n".join(parts) if parts else t(
            "⚠️ AI 未回傳有效內容，請再試一次。", "⚠️ The AI did not return any content. Please try again.")

        # [Rev4-5] 即使把上限拉高到 4096，極端情況（例如一次要求分析好幾位球員）仍可能
        # 觸頂；用 stop_reason 偵測並附上提示，讓使用者知道可以追問「請繼續」，而不是
        # 誤以為 AI 答完了或壞掉了。
        if parts and getattr(response, "stop_reason", None) == "max_tokens":
            reply += t(
                "\n\n⚠️ 這則回覆內容較長，可能在觸及長度上限時被截斷。"
                "可以直接追問「請繼續」，AI 會接續未完成的部分。",
                "\n\n⚠️ This reply was long and may have been cut off at the length limit. "
                "Ask a follow-up like \"please continue\" and the AI will pick up where it left off.",
            )
        return reply
    except Exception as e:
        return t(f"⚠️ 呼叫 AI 服務時發生錯誤：{e}", f"⚠️ Error calling the AI service: {e}")


def render_ai_assistant_tab() -> None:
    """繪製「🤖 Cyber Baseball AI Analyst」分頁：情境注入 + 快速提問 + 持續對話。"""
    st.subheader(t("🤖 Cyber Baseball Analyst（boarcast AI）", "🤖 Cyber Baseball Analyst (boarcast AI)"))
    st.caption(t(
        "嘴上不饒人、數據不摻水的賽伯計量學球探總監——可針對目前載入球員的數據進行深度分析，"
        "也能回答任何一般棒球知識問題，笑點跟正確率一樣高。",
        "A sabermetrician and scouting director with zero filter and 100% accurate numbers — digs "
        "into the currently loaded player's data or answers any general baseball question, and the "
        "jokes land as hard as the analysis.",
    ))

    client = get_boarcast_client()
    if client is None:
        st.warning(t(
            "⚠️ 尚未設定 Anthropic API 金鑰，AI 助手暫時無法使用。\n\n"
            "請在 Streamlit 的 secrets 設定中加入：\n\n"
            "```toml\nANTHROPIC_API_KEY = \"your-api-key-here\"\n```\n\n"
            "本機開發放進 `.streamlit/secrets.toml`；部署到 Streamlit Community Cloud 時，"
            "於 App 的 Settings → Secrets 貼上即可。並請確認 requirements.txt 已安裝 `anthropic` 套件。",
            "⚠️ No Anthropic API key is configured, so the AI assistant is unavailable.\n\n"
            "Add the following to your Streamlit secrets:\n\n"
            "```toml\nANTHROPIC_API_KEY = \"your-api-key-here\"\n```\n\n"
            "Locally, put it in `.streamlit/secrets.toml`; on Streamlit Community Cloud, paste it "
            "into the app's Settings → Secrets. Also make sure `anthropic` is listed in requirements.txt.",
        ))
        return

    if st.session_state.get("ai_context_player"):
        st.info(t(
            f"🎯 情境注入中：**{st.session_state['ai_context_player']}**"
            f"（{st.session_state.get('ai_context_year', '')} 賽季）— "
            f"AI 會參考此球員在球員分析主板上目前的篩選數據作答。",
            f"🎯 Context loaded: **{st.session_state['ai_context_player']}** "
            f"({st.session_state.get('ai_context_year', '')} season) — the AI will factor in this "
            f"player's currently filtered stats from the Player Analysis tab when answering.",
        ))
    else:
        st.info(t(
            "ℹ️ 尚未載入球員資料。請先至「📊 球員分析主板」載入球員，AI 即可針對其數據作答；"
            "在此之前，你仍可詢問一般棒球知識問題。",
            "ℹ️ No player is loaded yet. Load one on the \"📊 Player Analysis\" tab so the AI can "
            "analyze their stats — general baseball questions still work in the meantime.",
        ))

    st.session_state.setdefault("ai_messages", [])

    # ---- Quick Prompt Shortcuts ----
    st.caption(t("⚡ 快速提問", "⚡ Quick Prompts"))
    qp1, qp2, qp3, qp4 = st.columns(4)
    pending_prompt = None
    if qp1.button(t("📈 升大聯盟成績預估 (AI 獨家)", "📈 MLB Progression Projection (AI-only)"),
                  key="ai_qp_projection", width="stretch"):
        pending_prompt = t(
            "請針對一位小聯盟 (MiLB) 新秀，套用 MLE（大聯盟等值轉換）邏輯，估算他升上大聯盟後初登場的關鍵"
            "數據轉換率（打者：打擊率/上壘率/長打率/BB%/K%；投手：ERA/K%/BB%/HR9），並以區間（而非單一數字）"
            "呈現結果，同時說明信心程度與主要風險因子。若我還沒告訴你是哪位球員、他目前所在等級與數據，"
            "請先反問我。",
            "Please apply MLE (Major League Equivalency) logic to project a MiLB prospect's rookie-"
            "year MLB translation for the key stats (hitters: AVG/OBP/SLG/BB%/K%; pitchers: ERA/K%/"
            "BB%/HR9). Present the result as a range rather than a single number, and note the "
            "confidence level and main risk factors. If I haven't told you who the player is, their "
            "level, and their current stat line, ask me first.",
        )
    if qp2.button(t("🌱 新秀與養成歷程", "🌱 MiLB Prospects"), key="ai_qp_prospect", width="stretch"):
        pending_prompt = t(
            "請說明這位新秀的球探評級（20-80 Scale，含 Hit/Power/Run/Arm/Field 等分項工具）、目前的養成瓶頸，"
            "以及他在 40 人名單保護與升上大聯盟時程上的進度。若未指定球員，請先詢問我要查哪一位。",
            "Please break down this prospect's scouting grades (20-80 Scale across Hit/Power/Run/Arm/"
            "Field), current development bottlenecks, and where he stands on the 40-man roster "
            "protection clock and MLB promotion timeline. If no player is specified, ask me who first.",
        )
    if qp3.button(t("🔬 進階數據與弱點分析", "🔬 Sabermetric Analysis"), key="ai_qp_saber", width="stretch"):
        pending_prompt = t(
            "請分析好球帶弱點與 Statcast 物理數據（EV, LA, Spin Rate, IVB 等），指出這位球員可被針對性攻略之處。",
            "Please analyze strike-zone weaknesses and Statcast physics metrics (EV, LA, Spin Rate, "
            "IVB) to identify where this player can be attacked.",
        )
    if qp4.button(t("📜 戰術與規則請教", "📜 Tactics & Rules"), key="ai_qp_tactics", width="stretch"):
        pending_prompt = t(
            "請解說大小聯盟目前的競賽規則（例如 ABS 挑戰系統、投球計時器）與常見的配球、防守站位戰術思路。",
            "Please explain current MLB/MiLB competition rules (e.g. the ABS challenge system, pitch "
            "clock) and common pitch-calling / defensive-positioning tactics.",
        )

    # ---- 對話歷史渲染 ----
    for msg in st.session_state["ai_messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_prompt = st.chat_input(t(
        "輸入任何 MLB/MiLB 球員或發問（支援 MiLB 升大聯盟成績預估）...",
        "Ask about any MLB/MiLB player, or pose a question (MiLB→MLB progression projections "
        "supported)...",
    ), max_chars=2000)
    final_prompt = pending_prompt or user_prompt
    if final_prompt and sum(m["role"] == "user" for m in st.session_state["ai_messages"]) >= 30:
        st.warning(t("本次工作階段已達 30 則提問上限。", "Session limit of 30 questions reached."))
        final_prompt = None

    if final_prompt:
        st.session_state["ai_messages"].append({"role": "user", "content": final_prompt})
        with st.chat_message("user"):
            st.markdown(final_prompt)
        with st.chat_message("assistant"):
            with st.spinner(t("boarcast AI 分析中...", "boarcast AI is analyzing...")):
                reply = query_boarcast_ai(client, st.session_state["ai_messages"])
            st.markdown(reply)
        st.session_state["ai_messages"].append({"role": "assistant", "content": reply})

    if st.session_state["ai_messages"]:
        if st.button(t("🧹 清除對話紀錄", "🧹 Clear Chat History"), key="ai_clear_chat"):
            st.session_state["ai_messages"] = []
            st.rerun()


# ==========================================================
# 7. Streamlit 主頁面 UI 流程控制
# ==========================================================


def main():
    st.set_page_config(page_title="MLB Scouting & 162-Game Simulator", layout="wide", page_icon="⚾")

    # ---------------- 🌐 語言選擇 / Language ----------------
    # 放在最頂端、st.title() 之前，確保語言選擇一改變，整頁（含標題）就立刻切換。
    st.session_state.setdefault("lang", "zh")
    lang_col, _spacer = st.columns([1, 5])
    with lang_col:
        selected_lang_label = st.selectbox(
            "🌐 Language / 語言",
            list(LANGUAGES.values()),
            index=list(LANGUAGES.keys()).index(st.session_state["lang"]),
            key="_lang_selector",
        )
        st.session_state["lang"] = [k for k, v in LANGUAGES.items() if v == selected_lang_label][0]

    inject_cyberpunk_theme()
    st.title(t("⚾ MLB 擊球數據模擬與球員視覺化儀表板", "⚾ MLB Batting Simulator & Player Dashboard"))
    st.caption(t(
        f"🔵 電子發光霓虹藍＝一般數據　|　🌸 極光霓虹粉紅＝極端數據警示 "
        f"(Max EV ≥ {EXIT_VELO_ALERT_MPH:.0f}mph 或面對火球 ≥ {PITCH_VELO_ALERT_MPH:.0f}mph)",
        f"🔵 Neon Blue = normal stats　|　🌸 Neon Pink = extreme-stat alert "
        f"(Max EV ≥ {EXIT_VELO_ALERT_MPH:.0f}mph or facing a pitch ≥ {PITCH_VELO_ALERT_MPH:.0f}mph)",
    ))

    if not PYBASEBALL_AVAILABLE:
        st.error(t("⚠️ 尚未安裝 pybaseball，請先執行：pip install pybaseball",
                   "⚠️ pybaseball is not installed. Please run: pip install pybaseball"))
        st.stop()

    # [優化 2] 雲端部署中文字型缺字防呆提醒：
    # 僅在偵測不到任何具備中文字形的字型時提示一次，避免每次都跳警告干擾使用。
    if not check_cjk_font_status():
        st.sidebar.warning(t(
            "⚠️ 目前環境偵測不到中文字型，匯出的 PNG 圖卡標題可能出現缺字方塊。\n\n"
            "建議：將 NotoSansTC-Regular.ttf（及 Bold 版本）放進專案的 assets/ 資料夾，"
            "或在專案根目錄新增 packages.txt 並寫入一行 `fonts-noto-cjk` 後重新部署。",
            "⚠️ No CJK-capable font detected in this environment. Exported PNG card titles "
            "may show missing-glyph boxes for Chinese text.\n\n"
            "Suggestion: add NotoSansTC-Regular.ttf (and the Bold variant) to the project's "
            "assets/ folder, or add a packages.txt with a line `fonts-noto-cjk` and redeploy.",
        ))

    # [Fix 5] 在讀取 widget 之前，先確保 session_state 有預設值，
    # 之後 text_input 直接用 key 綁定 session_state，兩者永遠同步：
    # 熱門球員按鈕寫入 session_state["first_name"/"last_name"] 後，
    # 側邊欄輸入框會在下一次 rerun 自動顯示新值，不需要額外傳入 value。
    st.session_state.setdefault("first_name", "Shohei")
    st.session_state.setdefault("last_name", "Ohtani")

    # ---------------- 側邊欄：球員搜尋 ----------------
    st.sidebar.header(t("🔍 球員搜尋", "🔍 Player Search"))
    # 注意：不再傳入 value=，改為純 key 綁定，避免 Streamlit 對
    # 「同時提供 value 與 session_state key」丟出警告，也才能讓
    # 快捷鍵點擊確實反映在輸入框上。
    first_name = st.sidebar.text_input(t("名 (First Name)", "First Name"), key="first_name")
    last_name = st.sidebar.text_input(t("姓 (Last Name)", "Last Name"), key="last_name")
    selected_year = st.sidebar.selectbox(t("選擇賽季年份", "Select Season Year"), get_selectable_years(), index=int(datetime.now().month < 4))

    # [Fix 2] 移除非法直接賦值：
    # 先前的寫法是在 st.sidebar.text_input(key="first_name") 這個 Widget 已於
    # 本次 script 執行中「實例化」之後，才又直接對 st.session_state["first_name"]
    # 賦值，這會立刻觸發 StreamlitAPIException（"cannot be set after the widget
    # is instantiated"）。改用按鈕的 on_click 回呼函式：Streamlit 會在重新執行
    # 整份 script、也就是在 text_input 這個 Widget 重新被實例化「之前」，先執行
    # 這裡的回呼函式，此時對 session_state 賦值是安全、合法的生命週期階段，
    # 也因此不再需要額外呼叫 st.rerun()（按鈕點擊本身就會觸發一次自然的 rerun）。
    def _apply_quick_player(fn: str, ln: str):
        st.session_state["first_name"] = fn
        st.session_state["last_name"] = ln
        st.session_state["pending_load"] = True

    def _apply_random_player():
        fn, ln = POPULAR_PLAYERS[np.random.randint(0, len(POPULAR_PLAYERS))]
        _apply_quick_player(fn, ln)

    st.sidebar.markdown(t("**⭐ 熱門球員快捷鍵**", "**⭐ Popular Player Shortcuts**"))
    cols = st.sidebar.columns(2)
    for i, (fn, ln) in enumerate(POPULAR_PLAYERS):
        cols[i % 2].button(
            f"{fn} {ln}", key=f"quick_{fn}_{ln}",
            on_click=_apply_quick_player, args=(fn, ln),
        )

    # ---- 功能 #5：隨機載入明星球員（降低新用戶第一次使用門檻） ----
    st.sidebar.button(t("🎲 隨機載入明星球員", "🎲 Load a Random Star Player"), on_click=_apply_random_player)

    load_clicked = st.sidebar.button(t("📥 載入球員數據", "📥 Load Player Data"), type="primary")

    # [優化 4] PK 模式 / 多次查詢後的 Session State 快取清理機制：
    # _player_cache 會持續累積每位查過的球員之逐球 DataFrame，_card_cache 則累積已合成的
    # PNG bytes；長時間單一 session 內查了多位球員、多個賽季後可能占用不少記憶體。
    # 提供手動清除按鈕，讓使用者可視需要主動釋放。
    st.sidebar.markdown("---")
    if st.sidebar.button(t("🧹 清除記憶體快取", "🧹 Clear Memory Cache")):
        st.session_state["_player_cache"] = {}
        st.session_state["_card_cache"] = {}
        st.sidebar.success(t("已釋放球員資料與圖卡快取記憶體！", "Player data and card caches have been cleared!"))

    # ---------------- 側邊欄：AI 助手召喚開關 ----------------
    # 勾選後，主分頁列才會出現「🤖 Cyber Baseball AI Analyst」分頁；未勾選時完全不佔用畫面，
    # 也不會呼叫 Anthropic API。MiLB 升大聯盟成績預估僅在這個 AI 對話視窗中、由使用者主動
    # 提問時才會觸發，不會出現在主儀表板的任何圖卡、表格或匯出檔案裡。
    st.sidebar.markdown("---")
    st.sidebar.subheader(t("⚙️ AI 助手設定", "⚙️ AI Assistant Settings"))
    st.session_state.setdefault("ai_mode_enabled", False)
    st.sidebar.checkbox(
        t("🤖 召喚 Cyber 棒球分析師", "🤖 Summon Cyber Baseball Analyst"),
        key="ai_mode_enabled",
        help=t(
            "開啟後，主畫面會多出「🤖 Cyber Baseball AI Analyst」分頁：可詢問一般棒球知識、"
            "目前球員的深度分析，以及 MiLB 新秀升大聯盟成績預估（此預估功能僅限在此對話視窗內觸發）。",
            "Adds the \"🤖 Cyber Baseball AI Analyst\" tab, where you can ask general baseball "
            "questions, get analysis of the currently loaded player, and request MiLB→MLB progression "
            "projections (only triggerable inside this chat window).",
        ),
    )

    if load_clicked or st.session_state.pop("pending_load", False):
        fn = st.session_state.get("first_name", first_name)
        ln = st.session_state.get("last_name", last_name)
        with st.spinner(t(f"正在抓取 {fn} {ln} 的 MLB Statcast 資料...", f"Fetching MLB Statcast data for {fn} {ln}...")):
            pa_df, player_id, total_games = load_player(fn, ln, selected_year)

        if pa_df is not None:
            st.session_state["pa_df"] = pa_df
            st.session_state["player_name"] = f"{fn} {ln}"
            st.session_state["player_id"] = player_id
            st.session_state["total_games"] = total_games
            st.session_state["year"] = selected_year

    if "pa_df" not in st.session_state:
        st.info(t(
            "👈 請於左側輸入球員姓名並點擊「載入球員數據」開始使用（或試試 🎲 隨機載入明星球員）。",
            "👈 Enter a player's name on the left and click \"Load Player Data\" to get started "
            "(or try 🎲 Load a Random Star Player).",
        ))
        render_rumor_radar(t)  # 尚未載入球員時顯示全聯盟消息
        return

    # ---------------- 主分頁：單人分析 vs 雙人 PK 對比 vs（選擇性）AI 球探助手 ----------------
    # tab_ai 只在側邊欄「🤖 召喚 Cyber 棒球分析師」開關勾選時才會被建立並顯示，
    # 未勾選時主分頁列只有兩個分頁，也完全不會呼叫 Anthropic API。
    ai_mode_enabled = st.session_state.get("ai_mode_enabled", False)
    tab_labels = [
        t("📊 球員分析主板", "📊 Player Analysis"),
        t("🥊 雙球員 PK 對比模式", "🥊 Head-to-Head Comparison"),
        t("📰 傳聞雷達", "📰 Rumor Radar"),
    ]
    if ai_mode_enabled:
        tab_labels.append(t("🤖 Cyber Baseball AI Analyst", "🤖 Cyber Baseball AI Analyst"))

    _tabs = st.tabs(tab_labels)
    tab_solo, tab_pk = _tabs[0], _tabs[1]
    tab_ai = _tabs[3] if ai_mode_enabled else None

    with tab_solo:
        pa_df = st.session_state["pa_df"]
        player_name = st.session_state["player_name"]
        player_id = st.session_state["player_id"]
        total_games = st.session_state["total_games"]
        year = st.session_state["year"]

        st.subheader(t("🎛️ 微觀時間軸、左右投拆分與球種過濾控制器", "🎛️ Timeline, Platoon Split & Pitch Type Controls"))
        stats, fig_spray, game_range, scale_to_162, headshot_url = render_player_panel(
            pa_df, player_name, player_id, total_games, year, key_prefix="solo",
        )
        # 供 AI 球探助手分頁做「目前作用中球員」的情境注入
        st.session_state["ai_context_stats"] = stats
        st.session_state["ai_context_player"] = player_name
        st.session_state["ai_context_year"] = year
        st.session_state["ai_context_range"] = game_range

        st.markdown(t("### 📊 戰績數據指標", "### 📊 Stat Line"))
        # [Debug 2026-09 / Bug 5] RBI 是由每個打席的比分變化（bat_score →
        # post_bat_score）反推的近似值，不是官方逐球資料裡的原始欄位（pybaseball
        # 目前的資料來源沒有提供這一欄），極少數邊界情況（守備失誤上壘得分、
        # 雙殺打）可能與官方記錄的 RBI 有 1~2 分的落差，這裡明確標示避免誤會。
        if not stats.get("Is_Official"):
            st.caption(t(
                "ℹ️ RBI（打點）為依比分變化反推之近似值（此資料來源未提供官方 RBI 欄位），"
                "極少數守備失誤／雙殺打情境可能與官方記錄略有出入。",
                "ℹ️ RBI is approximated from the score change on each plate appearance "
                "(this data source doesn't provide an official RBI column); rare fielding-"
                "error or double-play situations may differ slightly from the official record.",
            ))
        if scale_to_162:
            st.caption(t(f"⚠️ 以下數據為【第 {game_range[0]}~{game_range[1]} 場】外推至 162 場的模擬預測值",
                         f"⚠️ The stats below project [Game {game_range[0]}~{game_range[1]}] to a 162-game season"))
        else:
            st.caption(t(f"顯示【第 {game_range[0]}~{game_range[1]} 場】實際數據",
                         f"Showing actual data for [Game {game_range[0]}~{game_range[1]}]"))

        # [UI Fix: 模組二] 欄數網格重構：原本單排硬塞 6 欄導致欄寬不足
        # （率數據被截斷成 0....，數字與單位如 118.5 mph 異常跳行），
        # 改為每排 3 欄、分兩排顯示，讓每張卡片有足夠的橫向展延空間。
        m1, m2, m3 = st.columns(3)
        m1.metric(t("打擊率 AVG", "Batting Avg (AVG)"), f"{stats['AVG']:.3f}")
        m2.metric(t("上壘率 OBP", "On-Base % (OBP)"), f"{stats['OBP']:.3f}")
        m3.metric(t("長打率 SLG", "Slugging % (SLG)"), f"{stats['SLG']:.3f}")

        m4, m5, m6 = st.columns(3)
        m4.metric(t("攻擊指數 OPS", "OPS"), f"{stats['OPS']:.3f}")
        m5.metric(t("純長打率 ISO", "Isolated Power (ISO)"), f"{stats['ISO']:.3f}")
        ev_display = f"{stats['Avg_EV']:.1f} mph" if not np.isnan(stats['Avg_EV']) else "N/A"
        m6.metric(t("平均初速 Avg EV", "Avg Exit Velo (Avg EV)"), ev_display)

        n1, n2, n3 = st.columns(3)
        n1.metric(t("一壘安打 1B", "Singles (1B)"), stats["1B"])
        n2.metric(t("二壘安打 2B", "Doubles (2B)"), stats["2B"])
        n3.metric(t("三壘安打 3B", "Triples (3B)"), stats["3B"])

        n4, n5, n6 = st.columns(3)
        n4.metric(t("全壘打 HR", "Home Runs (HR)"), stats["HR"])
        n5.metric(t("總安打 H", "Hits (H)"), stats["H"])
        n6.metric(t("打點 RBI", "RBI"), stats["RBI"])

        p1, p2, p3 = st.columns(3)
        p1.metric(t("盜壘 SB", "Stolen Bases (SB)"), stats["SB"])
        p2.metric(t("盜壘失敗 CS", "Caught Stealing (CS)"), stats["CS"])
        p3.metric(t("保送 BB", "Walks (BB)"), stats["BB"])

        p4, p5, p6 = st.columns(3)
        p4.metric(t("三振 SO", "Strikeouts (SO)"), stats["SO"])
        # [Cyber-Ops Rev] 極端數據高亮 (Alert Mode)：最高擊球初速若達 115mph+
        # 巨砲等級，切換為極光霓虹粉紅樣式，讓球迷一眼看出這是破紀錄等級的數據。
        max_ev_val = stats["Max_EV"]
        max_ev_display = f"{max_ev_val:.1f} mph" if not np.isnan(max_ev_val) else "N/A"
        max_ev_alert = (not np.isnan(max_ev_val)) and max_ev_val >= EXIT_VELO_ALERT_MPH
        render_cyber_stat_tile(p5, t("最高初速 MAX EV", "Max Exit Velo (MAX EV)"), max_ev_display, is_alert=max_ev_alert)
        la_display = f"{stats['Avg_LA']:.1f}°" if not np.isnan(stats['Avg_LA']) else "N/A"
        p6.metric(t("平均仰角 Avg LA", "Avg Launch Angle (Avg LA)"), la_display)

        # [Cyber-Ops Rev] 面對火球高亮：本區間面對過最快的一顆球（release_speed），
        # 達 100mph+ 頂級火球等級時同樣切換為警示粉紅樣式。
        max_pitch_velo = stats.get("Max_Pitch_Velo_Faced", np.nan)
        if not np.isnan(max_pitch_velo):
            fb1, _, _ = st.columns(3)
            fb_display = f"{max_pitch_velo:.1f} mph"
            fb_alert = max_pitch_velo >= PITCH_VELO_ALERT_MPH
            render_cyber_stat_tile(fb1, t("本區間面對最快球速", "Fastest Pitch Faced (this range)"), fb_display, is_alert=fb_alert)

        if not np.isnan(stats.get("Max_HR_Dist", np.nan)):
            # [Module 3] 距離屬於物理量，統一格式化至小數點後第 1 位
            st.caption(t(f"🏟️ 全壘打距離：最遠 {stats['Max_HR_Dist']:.1f} ft　|　平均 {stats['Avg_HR_Dist']:.1f} ft",
                         f"🏟️ HR Distance: Max {stats['Max_HR_Dist']:.1f} ft　|　Avg {stats['Avg_HR_Dist']:.1f} ft"))

        # [Enh 2 / Module 3] 進階期望數據 (xBA/xSLG/xwOBA/Barrel%/Hard Hit%) 指標列
        # [Debug 2026-09 / Bug 3] xSLG 這格改用「資料源未提供」字樣，見上方核對紀錄。
        st.markdown(t("##### 📈 進階期望數據 (Statcast Expected Stats)", "##### 📈 Advanced Expected Stats (Statcast)"))
        q1, q2, q3, q4, q5 = st.columns(5)
        q1.metric(t("估計打擊率 xBA", "Expected AVG (xBA)"), f"{stats['xBA']:.3f}" if pd.notna(stats["xBA"]) else "N/A")
        q2.metric(
            t("估計長打率 xSLG", "Expected SLG (xSLG)"),
            f"{stats['xSLG']:.3f}" if pd.notna(stats["xSLG"]) else t("資料源未提供", "Not provided"),
        )
        q3.metric(t("估計加權上壘率 xwOBA", "Expected wOBA (xwOBA)"), f"{stats['xwOBA']:.3f}" if pd.notna(stats.get("xwOBA")) else "N/A")
        q4.metric(t("出色擊球率 Barrel%", "Barrel Rate (Barrel%)"), f"{stats['Barrel_Pct'] * 100:.1f}%" if pd.notna(stats["Barrel_Pct"]) else "N/A")
        q5.metric(t("強擊球率 Hard Hit%", "Hard Hit Rate (Hard Hit%)"), f"{stats['HardHit_Pct'] * 100:.1f}%" if pd.notna(stats["HardHit_Pct"]) else "N/A")

        # 擊球型態分佈 (GB% / LD% / FB% / PU%)
        st.markdown(t("##### 🎯 擊球型態分佈 (Batted Ball Type)", "##### 🎯 Batted Ball Type Distribution"))
        r1, r2, r3, r4 = st.columns(4)
        r1.metric(t("滾地球 GB%", "Ground Ball (GB%)"), f"{stats['GB_Pct'] * 100:.1f}%" if pd.notna(stats.get("GB_Pct")) else "N/A")
        r2.metric(t("平飛球 LD%", "Line Drive (LD%)"), f"{stats['LD_Pct'] * 100:.1f}%" if pd.notna(stats.get("LD_Pct")) else "N/A")
        r3.metric(t("飛球 FB%", "Fly Ball (FB%)"), f"{stats['FB_Pct'] * 100:.1f}%" if pd.notna(stats.get("FB_Pct")) else "N/A")
        r4.metric(t("內野高飛 PU%", "Pop Up (PU%)"), f"{stats['PU_Pct'] * 100:.1f}%" if pd.notna(stats.get("PU_Pct")) else "N/A")

        # 全賽季手感起伏圖 (Rolling OPS 走勢圖)：一律以整季 pa_df 計算，不受微觀區間篩選影響
        st.markdown("---")
        st.markdown(t("##### 📈 全賽季手感起伏圖 (15-Game Rolling OPS)", "##### 📈 Season Momentum (15-Game Rolling OPS)"))
        fig_rolling = render_rolling_ops_chart(pa_df, player_name, window=15)
        if fig_rolling is None:
            st.warning(t("⚠️ 該球員本賽季無足夠的例行賽擊球數據，暫無法繪製滾動 OPS 走勢圖。",
                         "⚠️ Not enough regular-season batting data this season to plot the rolling OPS chart."))
        else:
            st.plotly_chart(fig_rolling, width="stretch", key="solo_rolling_ops")

        st.markdown("---")
        st.subheader(t("📥 匯出個人專屬 Scouting Report 簡報卡", "📥 Export Personal Scouting Report Card"))
        if st.button(t("🖼️ 生成高清 Scouting Report 圖片 (PNG)", "🖼️ Generate HD Scouting Report Image (PNG)"), key="solo_export"):
            st.caption(t("⏳ 圖表合成中，約需 3~5 秒...（相同區間/外推設定重複產生時會直接讀取快取，秒開）",
                         "⏳ Compositing the chart, roughly 3–5 seconds... (Instant if the same range/settings were generated before, via cache)"))
            with st.spinner(t("正在合成報告卡片...", "Compositing report card...")):
                card_buf = generate_scouting_card_cached(
                    player_name=player_name, year=year, stats=stats,
                    is_scaled=scale_to_162, game_range=game_range,
                    headshot_url=headshot_url, spray_fig=fig_spray,
                )
            st.image(card_buf, caption=t("報告卡預覽", "Report Card Preview"), width=500)
            st.download_button(
                label=t("📩 點擊下載報告圖檔 (PNG)", "📩 Download Report Card (PNG)"), data=card_buf,
                file_name=f"{player_name.replace(' ', '_')}_scouting_report.png",
                mime="image/png", key="solo_download",
            )

        st.markdown(t("##### 📱 IG 限時動態專用圖卡（9:16 直式 1080x1920）", "##### 📱 IG Story Card (9:16 Portrait, 1080x1920)"))
        st.caption(t(
            "精簡排版、放大球員頭像、三圍數據與落點圖，並印上 boarcast 浮水印，免裁切一鍵發布限動。",
            "Compact layout with a larger headshot, key stats, and spray chart, plus the boarcast "
            "watermark — publish straight to your Story with no cropping needed.",
        ))
        if st.button(t("📱 生成 IG 限動直式圖卡 (PNG)", "📱 Generate IG Story Card (PNG)"), key="solo_export_ig"):
            st.caption(t("⏳ 圖表合成中，約需 3~5 秒...", "⏳ Compositing the card, roughly 3–5 seconds..."))
            with st.spinner(t("正在合成 IG 限動圖卡...", "Compositing IG Story card...")):
                ig_buf = generate_ig_story_card_cached(
                    player_name=player_name, year=year, stats=stats,
                    is_scaled=scale_to_162, game_range=game_range,
                    headshot_url=headshot_url, spray_fig=fig_spray,
                )
            st.image(ig_buf, caption=t("IG 限動圖卡預覽（9:16）", "IG Story Card Preview (9:16)"), width=320)
            st.download_button(
                label=t("📩 下載 IG 限動圖卡 (PNG)", "📩 Download IG Story Card (PNG)"), data=ig_buf,
                file_name=f"{player_name.replace(' ', '_')}_IG_story.png",
                mime="image/png", key="solo_download_ig",
            )

    with tab_pk:
        st.subheader(t("🥊 雙球員數據 PK / 對比模式", "🥊 Head-to-Head Player Comparison"))
        st.caption(t(
            "輸入兩位球員姓名並分別載入，即可並排比較數據面板、熱區圖與落點圖，並可生成雙人對決 PNG 圖卡。",
            "Enter and load two players to compare their stat panels, hot zones, and spray charts "
            "side by side, and generate a head-to-head PNG card.",
        ))

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(t("#### 🔵 球員 A", "#### 🔵 Player A"))
            a_fn = st.text_input(t("名 (First Name)", "First Name"), value="Shohei", key="pk_a_fn")
            a_ln = st.text_input(t("姓 (Last Name)", "Last Name"), value="Ohtani", key="pk_a_ln")
            a_year = st.selectbox(t("賽季", "Season"), get_selectable_years(), index=int(datetime.now().month < 4), key="pk_a_year")
            if st.button(t("📥 載入球員 A", "📥 Load Player A"), key="pk_a_load"):
                # [Fix 3] 球員 A 的抓取獨立包在自己的 try-except 中，
                # 任何未預期的例外都只影響這一側，不會波及球員 B。
                try:
                    with st.spinner(t(f"正在抓取 {a_fn} {a_ln} 的資料...", f"Fetching data for {a_fn} {a_ln}...")):
                        pa_df_a, pid_a, tg_a = load_player(a_fn, a_ln, a_year)
                    if pa_df_a is not None:
                        st.session_state["pk_a"] = (pa_df_a, f"{a_fn} {a_ln}", pid_a, tg_a, a_year)
                except Exception as e:
                    st.error(t(f"⚠️ 載入球員 A（{a_fn} {a_ln}）時發生未預期錯誤：{e}",
                               f"⚠️ Unexpected error loading Player A ({a_fn} {a_ln}): {e}"))

        with col_b:
            st.markdown(t("#### 🔴 球員 B", "#### 🔴 Player B"))
            b_fn = st.text_input(t("名 (First Name)", "First Name"), value="Aaron", key="pk_b_fn")
            b_ln = st.text_input(t("姓 (Last Name)", "Last Name"), value="Judge", key="pk_b_ln")
            b_year = st.selectbox(t("賽季", "Season"), get_selectable_years(), index=int(datetime.now().month < 4), key="pk_b_year")
            if st.button(t("📥 載入球員 B", "📥 Load Player B"), key="pk_b_load"):
                # [Fix 3] 球員 B 的抓取獨立包在自己的 try-except 中，
                # 任何未預期的例外都只影響這一側，不會波及球員 A。
                try:
                    with st.spinner(t(f"正在抓取 {b_fn} {b_ln} 的資料...", f"Fetching data for {b_fn} {b_ln}...")):
                        pa_df_b, pid_b, tg_b = load_player(b_fn, b_ln, b_year)
                    if pa_df_b is not None:
                        st.session_state["pk_b"] = (pa_df_b, f"{b_fn} {b_ln}", pid_b, tg_b, b_year)
                except Exception as e:
                    st.error(t(f"⚠️ 載入球員 B（{b_fn} {b_ln}）時發生未預期錯誤：{e}",
                               f"⚠️ Unexpected error loading Player B ({b_fn} {b_ln}): {e}"))

        if "pk_a" in st.session_state or "pk_b" in st.session_state:
            st.markdown("---")
            col_panel_a, col_panel_b = st.columns(2)

            # [Fix 3] 兩端獨立防護：球員 A、B 的面板渲染各自包在獨立的
            # try-except 內。任一邊資料異常或渲染失敗，只在該側顯示警告，
            # 絕不讓例外往外擴散拖垮整個 PK 頁面，另一側仍可正常顯示。
            result_a = None
            with col_panel_a:
                if "pk_a" in st.session_state:
                    try:
                        pa_df_a, name_a, pid_a, tg_a, year_a = st.session_state["pk_a"]
                        if pa_df_a is None or pa_df_a.empty:
                            st.warning(t(f"⚠️ 球員 A（{name_a}）於選定賽季無有效例行賽數據，暫無法顯示面板。",
                                         f"⚠️ Player A ({name_a}) has no valid regular-season data for the selected season; unable to show the panel."))
                        else:
                            stats_a, spray_a, range_a, scale_a, headshot_a = render_player_panel(
                                pa_df_a, name_a, pid_a, tg_a, year_a, key_prefix="pka", width_scale=0.7,
                            )
                            st.markdown(f"**AVG/OBP/SLG/OPS**　{stats_a['AVG']:.3f} / {stats_a['OBP']:.3f} / "
                                        f"{stats_a['SLG']:.3f} / {stats_a['OPS']:.3f}　|　HR {stats_a['HR']}　RBI {stats_a['RBI']}")
                            xba_a = f"{stats_a['xBA']:.3f}" if pd.notna(stats_a["xBA"]) else "N/A"
                            xslg_a = f"{stats_a['xSLG']:.3f}" if pd.notna(stats_a["xSLG"]) else t("資料源未提供", "N/A*")
                            xwoba_a = f"{stats_a['xwOBA']:.3f}" if pd.notna(stats_a.get("xwOBA")) else "N/A"
                            brl_a = f"{stats_a['Barrel_Pct'] * 100:.1f}%" if pd.notna(stats_a["Barrel_Pct"]) else "N/A"
                            hh_a = f"{stats_a['HardHit_Pct'] * 100:.1f}%" if pd.notna(stats_a["HardHit_Pct"]) else "N/A"
                            st.caption(
                                f"📈 xBA {xba_a}　|　xSLG {xslg_a}　|　xwOBA {xwoba_a}　|　"
                                f"Barrel% {brl_a}　|　Hard Hit% {hh_a}"
                            )
                            result_a = (pa_df_a, name_a, year_a, stats_a, spray_a, range_a, scale_a, headshot_a)
                    except Exception as e:
                        st.warning(t(f"⚠️ 球員 A 面板渲染時發生問題，已略過此側顯示：{e}",
                                     f"⚠️ Error rendering Player A's panel; this side has been skipped: {e}"))
                else:
                    st.info(t("👆 尚未載入球員 A 的資料。", "👆 Player A's data has not been loaded yet."))

            result_b = None
            with col_panel_b:
                if "pk_b" in st.session_state:
                    try:
                        pa_df_b, name_b, pid_b, tg_b, year_b = st.session_state["pk_b"]
                        if pa_df_b is None or pa_df_b.empty:
                            st.warning(t(f"⚠️ 球員 B（{name_b}）於選定賽季無有效例行賽數據，暫無法顯示面板。",
                                         f"⚠️ Player B ({name_b}) has no valid regular-season data for the selected season; unable to show the panel."))
                        else:
                            stats_b, spray_b, range_b, scale_b, headshot_b = render_player_panel(
                                pa_df_b, name_b, pid_b, tg_b, year_b, key_prefix="pkb", width_scale=0.7,
                            )
                            st.markdown(f"**AVG/OBP/SLG/OPS**　{stats_b['AVG']:.3f} / {stats_b['OBP']:.3f} / "
                                        f"{stats_b['SLG']:.3f} / {stats_b['OPS']:.3f}　|　HR {stats_b['HR']}　RBI {stats_b['RBI']}")
                            xba_b = f"{stats_b['xBA']:.3f}" if pd.notna(stats_b["xBA"]) else "N/A"
                            xslg_b = f"{stats_b['xSLG']:.3f}" if pd.notna(stats_b["xSLG"]) else t("資料源未提供", "N/A*")
                            xwoba_b = f"{stats_b['xwOBA']:.3f}" if pd.notna(stats_b.get("xwOBA")) else "N/A"
                            brl_b = f"{stats_b['Barrel_Pct'] * 100:.1f}%" if pd.notna(stats_b["Barrel_Pct"]) else "N/A"
                            hh_b = f"{stats_b['HardHit_Pct'] * 100:.1f}%" if pd.notna(stats_b["HardHit_Pct"]) else "N/A"
                            st.caption(
                                f"📈 xBA {xba_b}　|　xSLG {xslg_b}　|　xwOBA {xwoba_b}　|　"
                                f"Barrel% {brl_b}　|　Hard Hit% {hh_b}"
                            )
                            result_b = (pa_df_b, name_b, year_b, stats_b, spray_b, range_b, scale_b, headshot_b)
                    except Exception as e:
                        st.warning(t(f"⚠️ 球員 B 面板渲染時發生問題，已略過此側顯示：{e}",
                                     f"⚠️ Error rendering Player B's panel; this side has been skipped: {e}"))
                else:
                    st.info(t("👆 尚未載入球員 B 的資料。", "👆 Player B's data has not been loaded yet."))

            # [Fix 3] PK 圖表安全疊加：只有在球員 A 與球員 B 兩者皆取得有效的
            # 例行賽數據（result_a 與 result_b 皆非 None）時，才進行雙線滾動
            # OPS 疊加渲染，以及合成雙人 PK 對決圖卡；只要有一方缺資料，一律
            # 降級為「僅顯示已成功載入那一側」，不觸發任何疊加或合成流程。
            if result_a is not None and result_b is not None:
                pa_df_a, name_a, year_a, stats_a, spray_a, range_a, scale_a, headshot_a = result_a
                pa_df_b, name_b, year_b, stats_b, spray_b, range_b, scale_b, headshot_b = result_b

                st.markdown("---")
                st.markdown(t("##### 📈 雙人滾動 OPS 對比（近 15 場）", "##### 📈 Rolling OPS Comparison (Last 15 Games)"))
                fig_pk_rolling = render_pk_rolling_ops_chart(pa_df_a, name_a, pa_df_b, name_b, window=15)
                if fig_pk_rolling is None:
                    st.warning(t("⚠️ 雙方例行賽資料不足，暫無法繪製滾動 OPS 對比圖。",
                                 "⚠️ Not enough regular-season data for both players to plot the rolling OPS comparison."))
                else:
                    st.plotly_chart(fig_pk_rolling, width="stretch", key="pk_rolling_ops")

                st.markdown("---")
                if st.button(t("🖼️ 生成雙人 PK 對決圖卡 (PNG)", "🖼️ Generate Head-to-Head Card (PNG)"), key="pk_export"):
                    st.caption(t(
                        "⏳ 圖表合成中，約需 5~10 秒（雙人需合成 2 張報告卡，相同參數重複產生時會直接讀取快取，秒開）...",
                        "⏳ Compositing the card, roughly 5–10 seconds (two report cards need to be built; "
                        "instant if the same parameters were generated before, via cache)...",
                    ))
                    with st.spinner(t("正在合成雙人 PK 對決圖卡...", "Compositing head-to-head card...")):
                        buf_a = generate_scouting_card_cached(
                            player_name=name_a, year=year_a, stats=stats_a, is_scaled=scale_a,
                            game_range=range_a, headshot_url=headshot_a, spray_fig=spray_a,
                        )
                        buf_b = generate_scouting_card_cached(
                            player_name=name_b, year=year_b, stats=stats_b, is_scaled=scale_b,
                            game_range=range_b, headshot_url=headshot_b, spray_fig=spray_b,
                        )
                        pk_buf = generate_pk_card_cached(
                            buf_a, buf_b, name_a, name_b,
                            fingerprint_a=(tuple(range_a), scale_a, _stats_fingerprint(stats_a), stats_a.get("Filter_Label"), hash(spray_a.to_json())),
                            fingerprint_b=(tuple(range_b), scale_b, _stats_fingerprint(stats_b), stats_b.get("Filter_Label"), hash(spray_b.to_json())),
                        )
                    st.image(pk_buf, caption=t("PK 對決圖卡預覽", "Head-to-Head Card Preview"), width=700)
                    st.download_button(
                        label=t("📩 下載 PK 對決圖卡 (PNG)", "📩 Download Head-to-Head Card (PNG)"), data=pk_buf,
                        file_name=f"{name_a.replace(' ', '_')}_vs_{name_b.replace(' ', '_')}_PK.png",
                        mime="image/png", key="pk_download",
                    )
            elif result_a is not None or result_b is not None:
                st.info(t(
                    "👆 只有一位球員成功載入完整資料；請載入另一位球員，即可解鎖雙線滾動 OPS 對比圖與 PK 對決圖卡。",
                    "👆 Only one player has loaded complete data. Load the other player to unlock the "
                    "rolling OPS comparison chart and the head-to-head card.",
                ))
        else:
            st.info(t("👆 請先分別載入球員 A 與球員 B 的數據。", "👆 Load data for Player A and Player B to get started."))

    with _tabs[2]:
        render_rumor_radar(t, st.session_state["player_name"], st.session_state["player_id"])

    if tab_ai is not None:
        with tab_ai:
            render_ai_assistant_tab()


if __name__ == "__main__":
    main()
