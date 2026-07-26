#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
雷鳥荘（てなわん予約システム）の指定日の空室状況をチェックし、
状態が「満室でない（＝空きの可能性あり）」に変化したときだけ
LINE Messaging API でプッシュ通知するスクリプト。

前回チェック結果は state.json に保存し、GitHub Actions が
毎回リポジトリへコミットし直すことで「状態が変わった時だけ通知」
を実現する。
"""

import json
import os
import sys
from datetime import datetime, timezone, timedelta

import requests
from bs4 import BeautifulSoup

# ------------------------------------------------------------------
# 設定
# ------------------------------------------------------------------

# チェック対象の日付。d は「日」の2桁、ym は YYMM 形式(西暦下2桁+月2桁)
# 例: 2026年11月21日 -> ym=2611, d=21
TARGET_YM = os.environ.get("TARGET_YM", "2611")
TARGET_D = os.environ.get("TARGET_D", "21")

BASE_URL = "https://www.tenawan.ne.jp/lodgment/rec/007/602/pcpl.asp"
PARAMS = {
    "type": "11",
    "ym": TARGET_YM,
    "d": TARGET_D,
    "m": "1",
    "st": "1",
    "rm": "1",
    "ml": "",
    "pr": "",
    "so": "",
}

STATE_FILE = "state.json"

# ページ内の文言から状態を判定するためのキーワード
# サイトの実際の文言が違う場合はここを調整してください
UNAVAILABLE_KEYWORDS = [
    "満室",
    "空室がございません",
    "空室はございません",
    "受付を終了",
    "予約できません",
    "×",
]
AVAILABLE_KEYWORDS = [
    "予約する",
    "この宿泊プランで予約",
    "空室あり",
    "◯",
    "○",
    "△",
]

LINE_CHANNEL_ACCESS_TOKEN = os.environ.get("LINE_CHANNEL_ACCESS_TOKEN")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}


def jst_now_str() -> str:
    jst = timezone(timedelta(hours=9))
    return datetime.now(jst).strftime("%Y-%m-%d %H:%M:%S JST")


def fetch_page() -> str:
    resp = requests.get(BASE_URL, params=PARAMS, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    resp.encoding = resp.apparent_encoding
    return resp.text


def judge_status(html: str) -> str:
    """
    'available' / 'unavailable' / 'unknown' のいずれかを返す。
    まず満室系のキーワードが無いかを確認し、無ければ空室系の
    キーワードで判定する。どちらとも判断できなければ unknown。
    """
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(separator="\n")

    if any(kw in text for kw in UNAVAILABLE_KEYWORDS):
        # ただし「×」は他の意味で使われることもあるので、
        # 空室系キーワードが同時にあれば unknown 寄りにする
        if any(kw in text for kw in AVAILABLE_KEYWORDS if kw not in ("○", "◯", "△")):
            return "unknown"
        return "unavailable"

    if any(kw in text for kw in AVAILABLE_KEYWORDS):
        return "available"

    return "unknown"


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"status": None, "last_checked": None, "last_notified": None}


def save_state(state: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def send_line_message(text: str) -> None:
    """
    LINE公式アカウントを友だち追加している全員にブロードキャスト送信する。
    個人利用（友だちは自分だけ）を想定しているため、宛先IDの取得が不要な
    broadcast エンドポイントを使う。
    """
    if not LINE_CHANNEL_ACCESS_TOKEN:
        print("LINE_CHANNEL_ACCESS_TOKEN が未設定のため通知をスキップしました。")
        return

    url = "https://api.line.me/v2/bot/message/broadcast"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
    }
    body = {
        "messages": [{"type": "text", "text": text}],
    }
    r = requests.post(url, headers=headers, json=body, timeout=30)
    if r.status_code != 200:
        print(f"LINE通知の送信に失敗しました: {r.status_code} {r.text}", file=sys.stderr)
    else:
        print("LINE通知を送信しました。")


def main() -> None:
    debug = "--debug" in sys.argv

    html = fetch_page()

    if debug:
        with open("debug_page.html", "w", encoding="utf-8") as f:
            f.write(html)
        print("debug_page.html にページ内容を保存しました（workflow_dispatch実行時にArtifactとして確認できます）。")

    status = judge_status(html)
    state = load_state()
    prev_status = state.get("status")

    print(f"[{jst_now_str()}] 判定結果: {status} (前回: {prev_status})")

    target_date_readable = f"{TARGET_YM[:2]}年{TARGET_YM[2:]}月{TARGET_D}日"
    booking_url = requests.Request("GET", BASE_URL, params=PARAMS).prepare().url

    should_notify = False
    message = ""

    if status in ("available", "unknown") and prev_status != status:
        should_notify = True
        if status == "available":
            message = (
                f"【雷鳥荘】{target_date_readable} に空きが出た可能性があります！\n"
                f"予約ページ: {booking_url}"
            )
        else:  # unknown
            message = (
                f"【雷鳥荘】{target_date_readable} のページの状態が変化しました（自動判定不能）。\n"
                f"手動で確認してください。\n"
                f"予約ページ: {booking_url}"
            )

    if should_notify:
        send_line_message(message)
        state["last_notified"] = jst_now_str()

    state["status"] = status
    state["last_checked"] = jst_now_str()
    save_state(state)


if __name__ == "__main__":
    main()
