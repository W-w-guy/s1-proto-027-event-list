# -*- coding: utf-8 -*-
"""独立于 verify 的回归用例：从磁盘读产物、自己算期望。"""
import csv
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402

FR = os.path.join(ROOT, "docs", "frames")
TYPES = ["公开活动", "会员专享", "闭门会", "创始人播客录制", "线上直播"]
STATUS = ["报名中", "即将满员", "已满可候补", "已结束", "回顾"]
ENDED = ["已结束", "回顾"]


def read(n):
    return open(os.path.join(FR, n), encoding="utf-8").read()


def cards(html):
    return re.findall(r'<a class="card"[^>]*data-eid="([^"]+)"[^>]*data-type="([^"]+)"[^>]*data-status="([^"]+)"', html)


def test_16_events_unique():
    assert len(E.EVENTS) == 16
    assert len({e[0] for e in E.EVENTS}) == 16


@pytest.mark.parametrize("t", TYPES)
def test_each_type_present(t):
    assert len([e for e in E.EVENTS if e[2] == t]) >= 1


@pytest.mark.parametrize("s", STATUS)
def test_each_status_present(s):
    assert len([e for e in E.EVENTS if e[3] == s]) >= 1


def test_coverage_csv_matches_events():
    rows = list(csv.reader(open(os.path.join(ROOT, "docs", "coverage.csv"), encoding="utf-8")))
    assert rows[0] == ["编号", "标题", "类型", "状态角标", "日期", "时间", "地点简称",
                       "剩余名额", "候补人数", "封面高度"]
    body = [r for r in rows[1:] if r]
    assert len(body) == 16
    for r in body:
        ev = next(e for e in E.EVENTS if e[0] == r[0])
        assert r[2] == ev[2] and r[3] == ev[3]


def test_main_excludes_ended():
    st = [s for _, _, s in cards(read("f_main.html"))]
    assert st and not [s for s in st if s in ENDED]


def test_past_only_ended():
    st = [s for _, _, s in cards(read("f_past.html"))]
    assert st and all(s in ENDED for s in st)


def test_main_and_past_disjoint_and_union_16():
    a = {i for i, _, _ in cards(read("f_main.html"))}
    b = {i for i, _, _ in cards(read("f_past.html"))}
    assert not (a & b)
    assert len(a | b) == 16


def test_visitor_locks_only_premium_and_closed():
    ids = set(re.findall(r'data-lock="([^"]+)"', read("f_locked_visitor.html")))
    ev = {e[0]: e for e in E.EVENTS}
    assert ids
    assert all(ev[i][2] in ("会员专享", "闭门会") for i in ids)
    should = {e[0] for e in E.default_list() if e[2] in ("会员专享", "闭门会")}
    assert should <= ids


def test_main_has_no_lock():
    assert not re.findall(r'data-lock="', read("f_main.html"))


def test_auth_page_exists_with_marker():
    assert "data-auth" in read("f_auth.html")


@pytest.mark.parametrize("f,code", [("f_empty_date.html", "empty_date"),
                                    ("f_no_result.html", "no_result"),
                                    ("f_network_error.html", "network_error")])
def test_state_frames(f, code):
    h = read(f)
    assert ('data-state="%s"' % code) in h
    assert "data-action=" in h


def test_state_frames_distinct():
    bodies = {read(f).split("<body")[1] for f in
              ("f_empty_date.html", "f_no_result.html", "f_network_error.html")}
    assert len(bodies) == 3


def test_date_bar_14_days():
    d = sorted(int(x) for x in re.findall(r'data-date="(\d+)"', read("f_main.html")))
    assert d == list(range(14))


def test_page_size_10():
    assert E.PAGE_SIZE == 10


def test_status_class_pairs_no_wrong_combo():
    want = {"报名中": "s1", "即将满员": "s2", "已满可候补": "s3", "已结束": "s4", "回顾": "s5"}
    got = set(re.findall(r'<span class="st (s\d)">([^<]+)</span>', read("f_main.html")))
    got |= set(re.findall(r'<span class="st (s\d)">([^<]+)</span>', read("f_past.html")))
    assert not [g for g in got if want.get(g[1]) != g[0]]
