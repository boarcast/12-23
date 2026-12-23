"""傳聞雷達：自動蒐集球員消息。新聞一律視為「可能性」，只有 MLB 官方異動才算確認。"""
import re
import unicodedata
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from functools import partial

import pandas as pd
import requests
import streamlit as st

TTL = 1800  # 30 分鐘自動重抓
HEADERS = {"User-Agent": "Mozilla/5.0 (boarcast rumor radar)"}
STATSAPI = "https://statsapi.mlb.com/api/v1"

# 依序比對，先中先贏
CATEGORIES = [
    ("🔒 勞資/封館", r"lockout|collective bargaining|\bCBA\b|salary cap|封館|勞資"),
    ("🚪 跳出合約/選擇權", r"opt(s|ed|ing)?[- ]?out|(player|club|mutual|vesting) option|跳出|選擇權|逃脫條款"),
    ("📋 DFA/戰力外", r"designat\w* .{0,60}for assignment|\bDFA|戰力外|指定讓渡"),
    ("🌏 國際簽約/入札", r"international (free[- ]agen|sign|bonus|pool|prospect)|posting (system|fee)|(to|will) be posted|signing period|入札|海外FA|國際簽約|國際業餘|旅外|加盟美職"),
    ("✍️ 續約/延長", r"extension|extend|re-sign|續約|延長合約|契約更改|留隊"),
    ("🔁 交易", r"\btrade[ds]?\b|trading|acquire|交易|交換"),
    ("🏥 傷病", r"injur|surgery|\bIL\b|rehab|受傷|傷勢|手術|復健"),
    ("📉 釋出/升降", r"waiver|release|recall|optioned|call(ed)?[- ]up|讓渡|釋出|解約|升上|下放|一軍|二軍"),
    ("⚖️ 仲裁/薪資", r"arbitration|tender|salary|仲裁|薪資"),
    ("🌱 新秀/農場", r"prospect|promot|Rule 5|farm system|draft|minor[- ]league (deal|contract)|新秀|選秀|農場"),
    ("💰 簽約/自由市場", r"free[- ]agen|\bsign(s|ed|ing)?\b|contract|\bdeal\b|offer|\bbid\b|簽約|合約|加盟|自由球員|報價|洋將|網羅"),
    ("👋 退役", r"retire|退休|退役|引退"),
    ("🚫 禁賽/場外", r"suspen|investigat|lawsuit|gambling|禁賽|調查|訴訟"),
]
OTHER = "📰 其他"
MAJOR = ("mlb.com", "espn", "the athletic", "new york times", "associated press", "ap news", "reuters",
         "mlb trade rumors", "cbs sports", "fox sports", "sports illustrated", "usa today",
         "los angeles times", "中央社", "自由體育", "聯合新聞", "japan times", "kyodo", "yonhap", "korea herald", "korea times", "ettoday", "tsna", "中時", "nownews", "自由時報")
SPECULATIVE = r"rumou?r|could|might|\bmay\b|would|reportedly|linked|interest|eyeing|target|predict|potential|possibl|\?|傳|可能|有望|預測|或將|盼|考慮|鎖定|有意|評估|？"
MONEY = (r"\$\s?\d+(?:\.\d+)?\s?(?:million\b|billion\b|[MB]\b)|\d+(?:\.\d+)?\s?[億萬](?:美元|日圓|韓元|台幣|元)|"
         r"\b(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)[- ]year\b")


MINOR = r"minor[- ]league|\bMiLB\b|prospect|Triple-A|Double-A|High-A|Single-A|Rule 5|farm system|call(ed)?[- ]up|小聯盟|[123]A|新秀|旅美"
MINOR_MOVE = r"minor league|assigned|rehab assignment|optioned|selected the contract|recalled"

# 代號: (中文名, 英文名, 標題關鍵字, 英文搜尋, 中文搜尋)
LEAGUES = {
    "mlb": ("大聯盟", "MLB", None,
            ['MLB (rumors OR "opt out" OR extension OR lockout)', 'MLB "designated for assignment"',
             'MLB ("international free agent" OR "international signing" OR "posting system")'],
            ["MLB 簽約 OR 交易", "MLB 國際簽約 OR 入札"]),
    "milb": ("小聯盟", "MiLB", None, ['(MiLB OR "minor league" OR "Rule 5" OR "top prospect")'], ["旅美 小聯盟"]),
    "npb": ("日職", "NPB",
            r"\bNPB\b|Yomiuri|Hanshin|SoftBank|Nippon[- ]Ham|Orix|Rakuten|Seibu|Chunichi|Yakult|BayStars|Lotte Marines|Hiroshima Carp|日職|日本職棒|阪神|軟銀|歐力士|日本火腿|養樂多|西武|樂天金鷲|羅德海洋|讀賣",
            ["NPB (signs OR contract OR posting OR release)"], ["日職 簽約 OR 戰力外 OR 交易 OR 洋將"]),
    "kbo": ("韓職", "KBO",
            r"\bKBO\b|LG Twins|Kia Tigers|Samsung Lions|Doosan|Lotte Giants|SSG Landers|Hanwha|KT Wiz|NC Dinos|Kiwoom|韓職|韓國職棒|韓華|起亞虎|斗山|三星獅",
            ["KBO (signs OR contract OR posting OR release)"], ["韓職 簽約 OR 洋將 OR 交易"]),
    "cpbl": ("中職", "CPBL", r"\bCPBL\b|中職|中華職棒|中信兄弟|統一獅|樂天桃猿|味全龍|富邦悍將|台鋼雄鷹",
             ["CPBL (signs OR contract OR release OR draft)"], ["中職 簽約 OR 洋將 OR 釋出 OR 交易"]),
    "other": ("其他聯盟", "Other",
              r"Mexican League|\bLMB\b|Australian Baseball|winter league|LIDOM|LVBP|Atlantic League|American Association|Frontier League|墨聯|墨西哥聯盟|澳職|澳洲職棒|冬季聯盟|冬盟|獨立聯盟|獨聯",
              ['("Mexican League" OR "Australian Baseball League" OR "winter league" OR "Atlantic League") baseball (signs OR contract)'],
              ["墨聯 OR 澳職 OR 冬季聯盟 OR 獨立聯盟 棒球"]),
}
FOREIGN = ("cpbl", "npb", "kbo", "other")


def classify(title: str) -> str:
    return next((name for name, pat in CATEGORIES if re.search(pat, title, re.I)), OTHER)


def credibility(title: str, source: str) -> str:
    major = any(m in source.lower() for m in MAJOR)
    if re.search(SPECULATIVE, title, re.I):
        return "🟡 傳聞/推測（知名媒體）" if major else "⚪ 傳聞/推測"
    return "🟠 知名媒體報導（仍待官方確認）" if major else "⚪ 未經證實"


def _get(url, params=None):
    r = requests.get(url, params=params, headers=HEADERS, timeout=8)
    r.raise_for_status()
    return r


def _parse_rss(content, default_source=""):
    out = []
    for item in ET.fromstring(content).iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        source = (item.findtext("source") or default_source).strip()
        try:
            when = parsedate_to_datetime(item.findtext("pubDate"))
        except (TypeError, ValueError):
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        if source:
            title = title.removesuffix(f" - {source}")
        if title and link.startswith(("https://", "http://")):
            out.append({"title": title, "link": link, "source": source, "when": when})
    return out


def _news(query, zh=False):
    lang = {"hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant"} if zh else {"hl": "en-US", "gl": "US", "ceid": "US:en"}
    return _parse_rss(_get("https://news.google.com/rss/search", {"q": query, **lang}).content)


def _mlbtr():
    return _parse_rss(_get("https://www.mlbtraderumors.com/feed").content, "MLB Trade Rumors")


@st.cache_data(show_spinner=False, ttl=TTL)
def fetch_official(name, player_id=None):
    """回傳 (比對到的球員全名, 近一年官方異動)；查無球員時全名為 None。"""
    who = name
    if not player_id:
        people = _get(f"{STATSAPI}/people/search", {"names": name}).json().get("people", [])
        if not people:
            return None, []
        p = next((p for p in people if p.get("active")), people[0])  # 同名時優先現役
        player_id, who = p["id"], p.get("fullName", name)
    end = datetime.now(timezone.utc)
    rows = _get(f"{STATSAPI}/transactions", {
        "playerId": int(player_id),
        "startDate": (end - timedelta(days=365)).strftime("%m/%d/%Y"),
        "endDate": end.strftime("%m/%d/%Y"),
    }).json().get("transactions", [])
    return who, sorted(rows, key=lambda x: x.get("date", ""), reverse=True)


@st.cache_data(show_spinner=False, ttl=TTL)
def fetch_league_moves():
    """全聯盟近 60 天官方異動（含小聯盟合約）。"""
    end = datetime.now(timezone.utc)
    rows = _get(f"{STATSAPI}/transactions", {
        "startDate": (end - timedelta(days=60)).strftime("%m/%d/%Y"), "endDate": end.strftime("%m/%d/%Y"),
    }).json().get("transactions", [])
    return sorted(rows, key=lambda r: r.get("date", ""), reverse=True)


def _fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()


def _last_name(name):
    parts = [p for p in name.split() if p.strip(".").lower() not in {"jr", "sr", "ii", "iii", "iv"}]
    return _fold(parts[-1]) if parts else ""


def _mentions(must, title):
    """姓名比對要整字相符，避免 Lee 配到 sleeper。中文不受影響。"""
    return not must or bool(re.search(rf"(?<![a-z]){re.escape(must)}(?![a-z])", _fold(title)))


def detect_league(title, hints):
    """標題關鍵字優先，其次看是哪個聯盟的搜尋抓到的。"""
    for code in FOREIGN:
        if re.search(LEAGUES[code][2], title, re.I):
            return code
    for code in FOREIGN:
        if code in hints:
            return code
    return "milb" if "milb" in hints or re.search(MINOR, title, re.I) else "mlb"


@st.cache_data(show_spinner=False, ttl=TTL)
def collect(name, zh_name, days, league):
    """平行抓取、過濾、去重、分類。回傳 (消息清單, 失敗的來源)。"""
    window = f"when:{days}d"
    codes = list(LEAGUES) if league == "all" else [league]
    jobs = []  # (來源名稱, 抓取函式, 標題必須包含, 聯盟提示)
    if name:
        last = _last_name(name)
        topics = '(contract OR trade OR "opt out" OR extension OR "free agent" OR injury OR "designated for assignment" OR posting)'
        jobs += [("Google News", partial(_news, f'"{name}" {topics} {window}'), last, None),
                 ("MLB Trade Rumors", _mlbtr, last, None),
                 ("小聯盟新聞", partial(_news, f'"{name}" (MiLB OR "minor league" OR prospect) {window}'), last, None)]
        jobs += [(LEAGUES[c][0], partial(_news, f'"{name}" {LEAGUES[c][1]} {window}'), last, c)
                 for c in codes if c in ("npb", "kbo", "cpbl")]
    else:
        for c in codes:
            label, _, _, english, chinese = LEAGUES[c]
            hint = c if c in FOREIGN else None
            jobs += [(label, partial(_news, f"{q} {window}"), "", hint) for q in english]
            jobs += [(f"{label}（中文）", partial(_news, f"{q} {window}", True), "",
                      "milb" if c == "milb" else hint) for q in chinese]
        if "mlb" in codes:
            jobs.append(("MLB Trade Rumors", _mlbtr, "", None))
    if zh_name:
        jobs.append(("中文新聞", partial(_news, f'"{zh_name}" {window}', True), _fold(zh_name), None))

    def run(job):
        label, fetch, must, hint = job
        try:
            return [{**x, "hint": hint} for x in fetch() if _mentions(must, x["title"])], None
        except Exception:
            return [], label

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(run, jobs))

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    merged = {}
    for x in sorted((x for found, _ in results for x in found), key=lambda v: v["when"], reverse=True):
        if x["when"] >= cutoff:
            key = re.sub(r"\W+", "", _fold(x["title"]))
            merged.setdefault(key, {**x, "hints": set()})["hints"].add(x["hint"])
    items = []
    for x in merged.values():
        hints = x.pop("hints")
        x.pop("hint")
        items.append({**x, "league": detect_league(x["title"], hints), "category": classify(x["title"]),
                      "level": credibility(x["title"], x["source"]),
                      "numbers": "、".join(m.group(0) for m in re.finditer(MONEY, x["title"], re.I))})
    return items, sorted({f for _, f in results if f})


def _md(text):
    # 跳脫 Markdown 與 $（避免金額被當成 LaTeX）
    return re.sub(r"([\\`*_\[\]<>$~|#])", r"\\\1", text)


def _show_moves(title, rows, total=20):
    with st.expander(f"{title}（{len(rows)}）"):
        for r in rows[:total]:
            st.markdown(f"- {r.get('date', '?')}　{_md(r.get('description') or r.get('typeDesc', ''))}")


def render_rumor_radar(t, default_name="", player_id=None):
    st.subheader(t("📰 傳聞雷達", "📰 Rumor Radar"))
    st.warning(t("⚠️ 新聞消息一律**只是有可能**，官方公布前都不算數。分類與可信度由關鍵字自動判斷，可能看走眼。",
                 "⚠️ News items are **only possibilities** until officially announced. Tags are automatic and can be wrong."))
    league = st.radio(t("聯盟", "League"), ["all", *LEAGUES], horizontal=True, key="radar_league",
                      format_func=lambda c: t("全部", "All") if c == "all" else t(LEAGUES[c][0], LEAGUES[c][1]))
    c1, c2, c3 = st.columns([2, 2, 1])
    name = c1.text_input(t("球員英文姓名（留空＝全聯盟）", "Player (blank = league-wide)"),
                         value=default_name, key=f"radar_name_{default_name}").strip()
    zh_name = c2.text_input(t("中文名（選填，加抓中文新聞）", "Chinese name (optional)"),
                            key=f"radar_zh_{default_name}").strip()
    days = c3.selectbox(t("天數", "Days"), [7, 14, 30, 90], index=2, key="radar_days")
    if st.button(t("🔄 重新抓取", "🔄 Refresh"), key="radar_refresh"):
        for fn in (collect, fetch_official, fetch_league_moves):
            fn.clear()

    if league in FOREIGN:
        if name and name == default_name:  # 自動帶入的大聯盟球員不套用到其他聯盟
            name = ""
            st.caption(t("顯示該聯盟全部消息；要查特定球員，請改寫上方姓名。", "Showing league-wide news."))
        st.caption(t("這個聯盟沒有接官方異動來源，以下全部只是「可能」。", "No official feed for this league."))
    elif name:
        try:
            who, rows = fetch_official(name, player_id if name == default_name else None)
            st.markdown(t("#### ✅ 官方異動（已確認，近一年）", "#### ✅ Official transactions (past year)"))
            if who is None:
                st.caption(t("MLB 官方查無此球員。", "Player not found."))
            elif not rows:
                st.caption(_md(who) + t("：近一年沒有官方異動紀錄。", ": no transactions."))
            for x in rows[:8]:
                st.markdown(f"- {x.get('date', '?')}　{_md(x.get('description') or x.get('typeDesc', ''))}")
        except Exception:
            st.caption(t("官方異動暫時抓不到。", "Official transactions unavailable."))
    else:
        try:
            moves = fetch_league_moves()
            desc = lambda r: r.get("description", "")
            if league in ("all", "mlb"):
                _show_moves(t("✅ 官方 DFA（已確認，近 60 天）", "✅ Official DFAs (60 days)"),
                            [r for r in moves if re.search(r"designated .* for assignment", desc(r), re.I)])
            if league in ("all", "milb"):
                week = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")
                _show_moves(t("✅ 官方小聯盟異動（已確認，近 7 天）", "✅ Official minor-league moves (7 days)"),
                            [r for r in moves if r.get("date", "") >= week and re.search(MINOR_MOVE, desc(r), re.I)])
        except Exception:
            st.caption(t("官方異動暫時抓不到。", "Official transactions unavailable."))

    st.markdown(t("#### ❓ 可能的消息（未經官方確認）", "#### ❓ Unconfirmed news"))
    items, failed = collect(name, zh_name, days, league)
    if league != "all":
        items = [x for x in items if x["league"] == league]
    if failed:
        st.caption(t("暫時抓不到：", "Unavailable: ") + "、".join(failed))
    if not items:
        st.info(t("這段期間沒抓到相關消息。沒爆料不代表沒事。", "No related news in this window."))
        return

    groups = {}
    for x in items:
        groups.setdefault(x["category"], []).append(x)
    top = sorted(groups.items(), key=lambda kv: len(kv[1]), reverse=True)[:5]
    st.markdown("　·　".join(
        f"**{cat}** {len(rows)} " + t("則", "") + f"（{len({r['source'] for r in rows})} " + t("家", "sources") + "）"
        for cat, rows in top))
    st.caption(t("則數和來源多只代表話題熱，不代表比較真。", "More coverage means more buzz, not more truth."))

    key = f"radar_cat_{name}"
    if key in st.session_state:  # 換聯盟後移除已不存在的選項，避免元件報錯
        st.session_state[key] = [c for c in st.session_state[key] if c in groups]
    picked = st.multiselect(t("只看這些類型", "Filter categories"), list(groups), key=key)
    shown = [x for x in items if not picked or x["category"] in picked][:40]
    for x in shown:
        with st.container(border=True):
            tag = "⚾ " + t(LEAGUES[x["league"]][0], LEAGUES[x["league"]][1])
            st.markdown(f"{tag}　｜　{x['category']}　｜　{x['level']}")
            url = x["link"].replace("(", "%28").replace(")", "%29")
            st.markdown(f"**[{_md(x['title'])}]({url})**")
            extra = t("　·　標題提到：", " · mentions: ") + _md(x["numbers"]) if x["numbers"] else ""
            st.caption(f"{_md(x['source'])} · {x['when']:%Y-%m-%d}{extra}")
    # 開頭是 = + - @ 的文字加引號，避免 Excel 當公式執行
    safe = [{k: f"'{v}" if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v for k, v in x.items()}
            for x in shown]
    st.download_button(t("⬇️ 下載清單 CSV", "⬇️ Download CSV"), pd.DataFrame(safe).to_csv(index=False).encode("utf-8-sig"),
                       "rumors.csv", "text/csv", key="radar_csv")
