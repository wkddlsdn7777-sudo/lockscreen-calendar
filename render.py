#!/usr/bin/env python3
"""
잠금화면 달력 생성기 — 실행 시점의 한국 시간(Asia/Seoul) 기준으로
이번 달 달력 + 오늘 표시 + 주요 일정을 그려 today.png (1170x2532) 를 만든다.

    python3 render.py                       # today.png 생성
    python3 render.py --out /tmp/x.png      # 경로 지정
    python3 render.py --date 2027-02-07     # 특정 날짜로 미리보기(테스트)
    python3 render.py --no-shot             # 계산 결과만 확인
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

# 이 환경의 chromium은 별도 경로에 있는 NSS 라이브러리를 쓴다(있을 때만 자동 적용).
for _lib in os.environ.get("LOCKS_LLD", "").split(":") + [
    str(Path(__file__).resolve().parent / ".libs"),
    "/workspace/.cache/browserlibs/root/usr/lib/x86_64-linux-gnu",
    "/workspace/scratch/browserlibs/usr/lib/x86_64-linux-gnu",
]:
    if _lib and (Path(_lib) / "libnspr4.so").exists():
        os.environ["LD_LIBRARY_PATH"] = _lib + (
            ":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
        break

HERE = Path(__file__).resolve().parent
KST = ZoneInfo("Asia/Seoul")
W, H = 1170, 2532

WD_KR = "월화수목금토일"          # date.weekday(): 월=0
WD_SHORT = ["일", "월", "화", "수", "목", "금", "토"]
MONTH_EN = ["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY",
            "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"]

MAX_LIST_ROWS = 5


# ─────────────────────────── 데이터 ───────────────────────────
def load_json(name, default):
    p = HERE / name
    if not p.exists():
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def parse(d):
    return dt.date.fromisoformat(d)


def month_bounds(d):
    first = d.replace(day=1)
    nxt = (first + dt.timedelta(days=32)).replace(day=1)
    return first, nxt - dt.timedelta(days=1)


# ─────────────────────────── 계산 ───────────────────────────
def build(today: dt.date, cfg: dict, holidays: dict) -> dict:
    first, last = month_bounds(today)
    y, m = first.year, first.month
    days_in_month = last.day
    first_col = (first.weekday() + 1) % 7          # 일=0
    week_rows = -(-(first_col + days_in_month) // 7)
    week_rows = max(5, week_rows)                   # 5주 고정, 6주 필요한 달만 6주
    cell_h = 96 if week_rows <= 5 else 88

    # ── 일정 펼치기 ──
    events = []
    for i, ev in enumerate(cfg.get("events", [])):
        try:
            s = parse(ev["date"])
        except Exception:
            print(f"[warn] events[{i}] date 형식 오류: {ev}", file=sys.stderr)
            continue
        e = parse(ev["end"]) if ev.get("end") else s
        if e < s:
            s, e = e, s
        events.append(dict(ev, start=s, end=e))

    def in_month(d):
        return first <= d <= last

    rings, accents = {}, set()
    for md in cfg.get("meta", {}).get("accent_md", []):
        try:
            mm, dd = md.split("-")
            accents.add((int(mm), int(dd)))
        except Exception:
            print(f"[warn] accent_md 형식 오류: {md}", file=sys.stderr)
    for ev in events:
        if not ev.get("ring", True):
            continue
        d = ev["start"]
        while d <= ev["end"]:
            if in_month(d):
                rings[d] = True
                if ev.get("accent"):
                    accents.add((d.month, d.day))
            d += dt.timedelta(days=1)

    dot_map = {}
    legends = []
    for grp in cfg.get("dots", []):
        dates = []
        for ds in grp.get("dates", []):
            try:
                d = parse(ds)
            except Exception:
                print(f"[warn] dots 날짜 오류: {ds}", file=sys.stderr)
                continue
            if in_month(d):
                dates.append(d)
                dot_map[d] = grp.get("color", "#a6b6ff")
        if not dates:
            continue
        dates.sort()
        parts, prev = [], None
        for d in dates:
            parts.append(f"{d.month}/{d.day}" if (prev is None or prev.month != d.month) else str(d.day))
            prev = d
        legends.append({
            "label": grp.get("label", ""),
            "color": grp.get("color", "#a6b6ff"),
            "text": " · ".join(parts),
        })

    # ── 달력 셀 ──
    start_cell = first - dt.timedelta(days=first_col)
    cells = []
    for i in range(week_rows * 7):
        d = start_cell + dt.timedelta(days=i)
        col = i % 7
        cls = ["cell"]
        if col == 0:
            cls.append("sun")
        if col == 6:
            cls.append("sat")
        hol = d.isoformat() in holidays
        if hol and col != 0:
            cls.append("hol")
        if not in_month(d):
            cls.append("muted")
        else:
            if d in rings:
                cls.append("event")
            if (d.month, d.day) in accents:
                cls.append("accent")
            if d == today:
                cls.append("today")
        cells.append({
            "num": d.day,
            "cls": " ".join(cls),
            "dot": dot_map.get(d) if in_month(d) else None,
        })

    # ── KEY DATES 목록 ──
    listed = [ev for ev in events if ev.get("list", True) and ev["start"] <= last and ev["end"] >= first]
    listed.sort(key=lambda e: (e["start"], e.get("title", "")))
    rows = []
    for ev in listed:
        s, e = max(ev["start"], first), min(ev["end"], last)
        if s == e:
            d_label = f"{s.month:02d}/{s.day:02d} ({WD_SHORT[(s.weekday()+1) % 7]})"
        elif s.month == e.month:
            d_label = f"{s.month:02d}/{s.day:02d}~{e.day:02d} ({WD_SHORT[(s.weekday()+1) % 7]}·{WD_SHORT[(e.weekday()+1) % 7]})"
        else:
            d_label = f"{s.month:02d}/{s.day:02d}~{e.month:02d}/{e.day:02d} ({WD_SHORT[(s.weekday()+1) % 7]}·{WD_SHORT[(e.weekday()+1) % 7]})"
        rows.append({
            "emoji": ev.get("emoji", ""),
            "d": d_label,
            "t": ev.get("title", ""),
            "accent": bool(ev.get("accent")),
        })
    if len(rows) > MAX_LIST_ROWS:
        rest = len(rows) - (MAX_LIST_ROWS - 1)
        rows = rows[:MAX_LIST_ROWS - 1] + [{"emoji": "⋯", "d": "", "t": f"외 {rest}건 더", "more": True}]

    # ── D-DAY ──
    year_end = dt.date(y, 12, 31)
    d_year = (year_end - today).days
    meta = cfg.get("meta", {})
    wed = parse(meta.get("wedding_date", "2028-08-01"))
    d_wed = (wed - today).days
    wed_label = meta.get("wedding_label", f"{wed.year}.{wed.month:02d}까지")
    d_wed_str = f"D-{d_wed}" if d_wed >= 0 else f"D+{abs(d_wed)}"

    return {
        "date": today.isoformat(),
        "kicker": f"{y} · {MONTH_EN[m - 1]}",
        "monthLabel": f"{m}월",
        "yearLeft": f"D-{max(0, d_year)}",
        "cellH": cell_h,
        "weekRows": week_rows,
        "cells": cells,
        "rows": rows,
        "legends": legends,
        "goalHtml": f"💍 {wed_label} <b>{d_wed_str}</b>",
        "goalNote": meta.get("goal_note", ""),
        # 테스트·기록용
        "_debug": {
            "today": today.isoformat(),
            "weekday": WD_SHORT[(today.weekday() + 1) % 7],
            "first": first.isoformat(),
            "first_col": first_col,
            "days_in_month": days_in_month,
            "week_rows": week_rows,
            "cell_h": cell_h,
            "d_year_end": d_year,
            "d_wedding": d_wed,
            "ring_days": sorted(d.day for d in rings),
            "legend_groups": len(legends),
            "list_rows": len(rows),
            "holidays_in_month": sorted(k for k in holidays if k[:7] == f"{y}-{m:02d}"),
        },
    }


# ─────────────────────────── 렌더 ───────────────────────────
def render(data: dict, out: Path) -> dict:
    from playwright.sync_api import sync_playwright

    html = (HERE / "template.html").read_text(encoding="utf-8")
    payload = {k: v for k, v in data.items() if not k.startswith("_")}
    html = html.replace("/*__DATA__*/ {}", json.dumps(payload, ensure_ascii=False))
    tmp = HERE / "_render.html"
    tmp.write_text(html, encoding="utf-8")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.goto(tmp.as_uri())
        page.wait_for_load_state("load")
        page.wait_for_timeout(500)
        metrics = page.evaluate("window.__metrics()")
        page.screenshot(path=str(out), full_page=False)
        browser.close()
    tmp.unlink(missing_ok=True)

    from PIL import Image
    im = Image.open(out)
    if im.size != (W, H):
        raise SystemExit(f"이미지 크기가 {im.size} 입니다. (기대: {(W, H)})")
    im.convert("RGB").save(out, optimize=True)
    metrics["file_kb"] = round(os.path.getsize(out) / 1024)
    metrics["size"] = list(im.size)
    return metrics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "today.png"))
    ap.add_argument("--date", help="YYYY-MM-DD 로 기준일 지정(테스트용)")
    ap.add_argument("--no-shot", action="store_true")
    args = ap.parse_args()

    today = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(KST).date()
    cfg = load_json("events.json", {"events": [], "dots": [], "meta": {}})
    holidays = load_json("holidays_kr.json", {})
    data = build(today, cfg, holidays)

    debug = data["_debug"]
    print(json.dumps(debug, ensure_ascii=False))
    if args.no_shot:
        return

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    metrics = render(data, out)
    print(json.dumps(metrics, ensure_ascii=False))
    print(f"saved: {out}")
    if metrics.get("overflowRows") or metrics["bottom"] > 2335 or metrics["docW"] > W:
        print("[warn] 레이아웃 확인 필요", file=sys.stderr)


if __name__ == "__main__":
    main()
