# -*- coding: utf-8 -*-
"""用真实浏览器给关键帧截图（430x900 小程序视口）。缺 Playwright 时报 UNAVAILABLE 且 rc=0。"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "docs", "shots")
MAP = [("01_main", "main"), ("02_locked_visitor", "locked_visitor"), ("03_auth", "auth"),
       ("04_past", "past"), ("05_empty_date", "empty_date"), ("06_no_result", "no_result"),
       ("07_network_error", "network_error")]


def main():
    os.makedirs(SHOTS, exist_ok=True)
    for f in os.listdir(SHOTS):
        os.remove(os.path.join(SHOTS, f))
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print("UNAVAILABLE playwright 未安装：%s（本次未产生截图）" % type(e).__name__)
        return 0
    ok = 0
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 430, "height": 900})
            for name, frame in MAP:
                f = os.path.join(ROOT, "docs", "frames", "f_%s.html" % frame)
                pg.goto("file:///" + f.replace("\\", "/"))
                pg.wait_for_timeout(150)
                out = os.path.join(SHOTS, name + ".png")
                pg.screenshot(path=out, full_page=True)
                print("SHOT %-20s %d bytes" % (name, os.path.getsize(out)))
                ok += 1
            b.close()
    except Exception as e:
        print("UNAVAILABLE 浏览器启动失败：%s: %s" % (type(e).__name__, e))
        return 0
    print("SHOTS %d/%d" % (ok, len(MAP)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
