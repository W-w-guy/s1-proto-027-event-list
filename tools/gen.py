# -*- coding: utf-8 -*-
"""生成 10 帧 HTML + index.html + docs/coverage.csv（16 场对照表）。"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402
import page          # noqa: E402


def write_coverage():
    cols = ["编号", "标题", "类型", "状态角标", "日期", "时间", "地点简称",
            "剩余名额", "候补人数", "封面高度"]
    import datetime
    d0 = datetime.date(2026, 3, 2)
    p = os.path.join(ROOT, "docs", "coverage.csv")
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for e in E.EVENTS:
            d = d0 + datetime.timedelta(days=e[4])
            w.writerow([e[0], e[1], e[2], e[3], d.strftime("%Y-%m-%d"), e[5], e[6], e[7], e[8], e[9]])
    return len(E.EVENTS)


if __name__ == "__main__":
    n = page.write_all(ROOT)
    m = write_coverage()
    print("WROTE %d html + docs/coverage.csv %d 行" % (n, m))
