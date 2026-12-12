#!/usr/bin/env python3
"""Fetch USD/TWD rates from 5 Taiwan banks (each bank's chosen rate type). Prints one JSON object.
bid = 銀行買進 (你賣美元拿到的台幣), ask = 銀行賣出 (你買美元要付的台幣)."""
import json, re, sys, urllib.request, html as H
from datetime import datetime, timezone, timedelta

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36"
TW = timezone(timedelta(hours=8))


def get(url, ref=None):
    h = {"User-Agent": UA, "Accept-Language": "zh-TW,zh;q=0.9"}
    if ref:
        h["Referer"] = ref
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def post(url, body, ref=None):
    h = {"User-Agent": UA, "Content-Type": "application/json", "Accept-Language": "zh-TW,zh;q=0.9"}
    if ref:
        h["Referer"] = ref
    with urllib.request.urlopen(urllib.request.Request(url, data=body.encode(), headers=h), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def f(x):
    return round(float(str(x).strip().replace(",", "")), 4)


def mega():  # 即期 銀行買入 / 銀行賣出
    d = json.loads(get("https://www.megabank.com.tw/api/client/ExchangeRate/GetRateData?sc_lang=zh-TW&sc_site=bank-zh-tw&dic_lang=zh-TW",
                       "https://www.megabank.com.tw/personal/savings/foreign-service/forex"))
    r = next(x for x in d["rates"] if x["currKey"].startswith("USD|"))
    return {"bid": f(r["spot"]["bid"]), "ask": f(r["spot"]["ask"]), "kind": "即期", "updated": d.get("updateTime")}


def esun():  # 網銀/App 優惠匯率
    d = json.loads(post("https://www.esunbank.com/api/client/ExchangeRate/LastRateInfo?sc_lang=zh-TW", "{}",
                        "https://www.esunbank.com/zh-tw/personal/deposit/rate/forex/foreign-exchange-rates"))
    r = next(x for x in d["Rates"] if x["CCY"] == "USD/TWD")
    m = re.search(r"\d+", r.get("UpdateTime") or "")
    upd = datetime.fromtimestamp(int(m.group()) / 1000, TW).isoformat(timespec="seconds") if m else None
    if str(r.get("BuyIncreaseRate")).strip() in ("-", "", "None"):  # 非優惠時段（週末/夜間）官網顯示「-」
        b, a = f(r["BBoardRate"]), f(r["SBoardRate"])  # 仍可換，以即期牌告承作
        return {"bid": b, "ask": a, "kind": "即期牌告", "board_bid": b, "board_ask": a, "updated": upd}
    return {"bid": f(r["BuyIncreaseRate"]), "ask": f(r["SellDecreaseRate"]), "kind": "網銀/App優惠",
            "board_bid": f(r["BBoardRate"]), "board_ask": f(r["SBoardRate"]), "updated": upd}


def cathay():  # 數位通路優惠匯率
    s = get("https://www.cathaybk.com.tw/cathaybk/personal/product/deposit/currency-billboard/")
    i = s.index("flag/USD.svg")
    block = s[i:s.index("</table>", i)]
    rows = {}
    for tr in re.findall(r"<tr>(.*?)</tr>", block, re.S):
        cells = [re.sub(r"<[^>]+>|\s", "", c) for c in re.findall(r"<td>(.*?)</td>", tr, re.S)]
        if len(cells) == 3:
            rows[cells[0]] = (f(cells[1]), f(cells[2]))
    b, a = rows["數位通路優惠匯率"]
    return {"bid": b, "ask": a, "kind": "數位通路優惠", "board_bid": rows["即期匯率"][0], "board_ask": rows["即期匯率"][1], "updated": None}


def richart():  # 台新 Richart 匯率
    s = get("https://richart.tw/TSDIB_RichartWeb/foreign-currency/demand-deposit")
    m = re.search(r'id="exchangeRateArray" value="([^"]*)"', s)
    arr = json.loads(H.unescape(m.group(1)).replace("'", '"'))
    r = next(x for x in arr if x["code"] == "USD")
    return {"bid": f(r["richartBuyRates"]), "ask": f(r["richartSellRates"]), "kind": "Richart",
            "board_bid": f(r["exchangeBuyRates"]), "board_ask": f(r["exchangeSellRates"]), "updated": r.get("updateTime")}


def linebank():  # 即期（頁面格式可能是 __NEXT_DATA__ 或 RSC payload，統一轉成文字再解析）
    s = get("https://www.linebank.com.tw/board-rate/exchange-rate?_=%d" % datetime.now().timestamp())
    for a, b in (("\\u003c", "<"), ("\\u003e", ">"), ('\\"', '"'), ("\\r\\n", " "), ("\\n", " ")):
        s = s.replace(a, b)
    s = re.sub(r"<style.*?</style>", "", s, flags=re.S)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", s))
    m = re.search(r"即期匯率.{0,300}?銀行買進.{0,60}?銀行賣出.{0,200}?美元 USD[ |]*([\d.]+)[ |]+([\d.]+)", t)
    u = re.search(r"資料時間：\s*(\d+)年(\d+)月(\d+)日\s*(\d\d:\d\d:\d\d)", t)
    upd = f"{u.group(1)}/{int(u.group(2)):02d}/{int(u.group(3)):02d} {u.group(4)}" if u else None
    return {"bid": f(m.group(1)), "ask": f(m.group(2)), "kind": "即期", "updated": upd}


def yuanta():  # 數位通路優惠 = 即期牌告 ± 官網公告的美元最佳讓分（分 = 0.01）
    s = get("https://www.yuantabank.com.tw/bank/exchangeRate/hostccy.do")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", s, flags=re.S)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", t))
    m = re.search(r"美 ?元 \(USD\)[ |]*([\d.]+)[ |]+([\d.]+)", t)
    d = re.search(r"掛牌日期：[ |]*(\d+)/(\d+)/(\d+)[ |]*更新時間：[ |]*([\d:]+)", t)
    upd = f"{int(d.group(1)) + 1911}/{d.group(2)}/{d.group(3)} {d.group(4)}" if d else None
    p = get("https://www.yuantabank.com.tw/bankwebIMG/event/Bank_Act2022/forex/index.html")
    pt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", re.sub(r"<script.*?</script>|<style.*?</style>", "", p, flags=re.S)))
    k = re.search(r"美金USD[ |]*([\d.]+)", pt)
    pts = float(k.group(1)) / 100 if k else 0.0
    sb, sa = f(m.group(1)), f(m.group(2))
    return {"bid": round(sb + pts, 4), "ask": round(sa - pts, 4), "kind": "數位通路優惠", "discount": pts,
            "board_bid": sb, "board_ask": sa, "updated": upd}


BANKS = {"mega": mega, "esun": esun, "richart": richart, "cathay": cathay, "line": linebank, "yuanta": yuanta}


def main():
    now = datetime.now(TW)
    res = {"ts": now.isoformat(timespec="seconds"), "banks": {}, "errors": {}}
    for k, fn in BANKS.items():
        try:
            r = fn()
            if r.get("closed"):  # 目前不提供換匯，不算錯誤
                res["banks"][k] = r
                continue
            if not (25 < r["bid"] < 45 and 25 < r["ask"] < 45 and r["bid"] <= r["ask"]):
                raise ValueError(f"implausible {r}")
            res["banks"][k] = r
        except Exception as e:  # noqa
            res["errors"][k] = f"{type(e).__name__}: {e}"[:200]
    res["id"] = now.strftime("%Y%m%d%H") + ("00" if now.minute < 30 else "30")
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res["banks"] else 1)


if __name__ == "__main__":
    main()
