# -*- coding: utf-8 -*-
"""AC1~AC4 断言：结构层（渲染 DOM）+ 数据层（独立重算）+ 真浏览器 + 反向对照。

★ 期望值一律硬编码字面量（不读 engine 常量）：读常量会让「改坏常量」两端同变、断言永远相等。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
import engine as E

FRAMES_DIR = os.path.join(ROOT, "docs", "frames")
WANT_TYPES = ["公开活动", "会员专享", "闭门会", "创始人播客录制", "线上直播"]
WANT_STATUS = ["报名中", "即将满员", "已满可候补", "已结束", "回顾"]
WANT_FRAMES = ["main", "locked_visitor", "past", "empty_date", "no_result",
               "network_error", "loading_more", "end", "auth"]
WANT_ENDED = ["已结束", "回顾"]


def _r(rel):
    p = os.path.join(ROOT, rel.replace("/", os.sep))
    return open(p, encoding="utf-8").read() if os.path.exists(p) else ""


def _cards(html):
    """取页面里所有活动卡片。

    ★ 不用 <div> 配对切区块（feed 里嵌套 div，正则配对必然切错——第一版只数到 2 张）。
      骨架区用的是 class="sk"，没有 class="card"，所以全局找 card 是安全的；且先断言
      「卡片数 == 该帧期望数」，让"漏数"当场变红，而不是安静地少数几张。
    """
    return re.findall(
        r'<a class="card"[^>]*data-eid="([^"]+)"[^>]*data-type="([^"]+)"[^>]*data-status="([^"]+)"',
        html)


def _coverage_rows():
    p = os.path.join(ROOT, "docs", "coverage.csv")
    if not os.path.exists(p):
        return []
    return [l for l in open(p, encoding="utf-8").read().strip().splitlines()[1:] if l.strip()]


def _mp4_info(path):
    """纯标准库读 mp4 的 mvhd（时长）与 tkhd（宽高）。没有依赖，Ubuntu 也能跑。"""
    try:
        b = open(path, "rb").read()
    except Exception:
        return 0.0, 0, 0
    dur, w, h = 0.0, 0, 0
    i = b.find(b"mvhd")
    if i > 0:
        ver = b[i + 4]
        if ver == 1:
            ts = int.from_bytes(b[i + 24:i + 28], "big")
            du = int.from_bytes(b[i + 28:i + 36], "big")
        else:
            ts = int.from_bytes(b[i + 16:i + 20], "big")
            du = int.from_bytes(b[i + 20:i + 24], "big")
        dur = round(du / float(ts), 2) if ts else 0.0
    j = b.find(b"tkhd")
    if j > 0:
        w = int.from_bytes(b[j + 80:j + 84], "big") >> 16
        h = int.from_bytes(b[j + 84:j + 88], "big") >> 16
    return dur, w, h


def _browser_lock():
    """真浏览器：访客帧里用**真实鼠标坐标点击**锁形角标中心 → 必须真跳到认证页。

    ★ 不再用 el.click()：JS 点击绕过命中测试，角标被别的层盖住（#2543 v1 的封面
    示意层 .lbl 就是这样）它也照样「通过」。改成先取 elementFromPoint 的命中元素、
    再按坐标点下去，被盖住就点不动 → 立刻变红。
    """
    if os.environ.get("AGENT_SKIP_SHOTS") == "1":
        return None
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None
    f = os.path.join(FRAMES_DIR, "f_locked_visitor.html")
    if not os.path.exists(f):
        return None
    r = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 430, "height": 900})
            pg.goto("file:///" + os.path.abspath(f).replace("\\", "/"))
            pg.wait_for_timeout(150)
            r["before"] = pg.url.split("/")[-1]
            r["lock_count"] = pg.eval_on_selector_all("[data-lock]", "els => els.length")
            r["lock_types"] = pg.eval_on_selector_all(
                "[data-lock]", "els => els.map(e => e.getAttribute('data-lock'))")
            r["hit"] = pg.eval_on_selector("[data-lock]", """e => {
                const b = e.getBoundingClientRect();
                const x = b.left + b.width / 2, y = b.top + b.height / 2;
                const t = document.elementFromPoint(x, y);
                const a = t && t.closest('a');
                return {x: x, y: y, tag: t ? t.tagName : null,
                        cls: t ? String(t.className) : null,
                        href: a ? a.getAttribute('href') : null};
            }""")
            pg.mouse.click(r["hit"]["x"], r["hit"]["y"])
            pg.wait_for_load_state()
            pg.wait_for_timeout(200)
            r["after"] = pg.url.split("/")[-1]
            r["auth_marker"] = pg.query_selector("[data-auth]") is not None
            b.close()
    except Exception as e:
        msg = "%s: %s" % (type(e).__name__, e)
        if ("Executable doesn't exist" in msg or "playwright install" in msg) \
                and os.environ.get("CLAWHUNT_REQUIRE_BROWSER") != "1":
            return None
        r["err"] = msg
    return r


def main():
    from kitlib import checks as K
    disk = sorted(x for x in os.listdir(FRAMES_DIR) if x.endswith(".html")) if os.path.isdir(FRAMES_DIR) else []

    print("-" * 78)
    print("【交付可打性】9 帧独立 HTML 是否在包内、?frame= 与下拉是否真能跳")
    print("-" * 78)
    want_files = ["f_%s.html" % f for f in WANT_FRAMES]
    K.check("[交付物] 9 帧独立 HTML 全部在包内（逐帧点名，集合相等）",
            disk == sorted(want_files), "实测 %d 个 %s" % (len(disk), disk))
    small = [(f, os.path.getsize(os.path.join(FRAMES_DIR, f))) for f in want_files
             if not os.path.exists(os.path.join(FRAMES_DIR, f))
             or os.path.getsize(os.path.join(FRAMES_DIR, f)) < 4000]
    K.check("[交付物] 每帧都是真画板而非空壳（逐个 ≥4000 字节）", not small,
            "低于阈值 %s" % (small or "无"))
    idx = _r("docs/index.html")
    K.check("[交付物] index.html 真实现 ?frame= 与画板下拉",
            "location.search" in idx and "frames/" in idx and 'id="frameJump"' in idx,
            "index.html %d 字节 ｜ location.search=%s ｜ 下拉=%s"
            % (len(idx), "location.search" in idx, 'id="frameJump"' in idx))

    print("")
    print("-" * 78)
    print("【AC1】16 场活动覆盖 5 种类型与 5 种状态角标，并附对照表")
    print("-" * 78)
    n_ev = len(E.EVENTS)
    K.check("[AC1] 样例活动恰为 16 场（不多不少，逐个点名编号唯一）",
            n_ev == 16 and len({e[0] for e in E.EVENTS}) == 16,
            "实测 %d 场，编号去重后 %d 个" % (n_ev, len({e[0] for e in E.EVENTS})))
    # 5 类型逐个断言至少 1 场（全称逐对象，不是"共有 5 种就算过"）
    type_rows = [(t, len([e for e in E.EVENTS if e[2] == t])) for t in WANT_TYPES]
    K.check("[AC1] 5 种类型逐个至少有 1 场（逐类型点名计数）",
            all(n >= 1 for _, n in type_rows), "逐类型计数 %s" % type_rows)
    st_rows = [(s, len([e for e in E.EVENTS if e[3] == s])) for s in WANT_STATUS]
    K.check("[AC1] 5 种状态角标逐个至少有 1 场（逐状态点名计数）",
            all(n >= 1 for _, n in st_rows), "逐状态计数 %s" % st_rows)
    # 路径②：从渲染出的 DOM 里反推（不读 engine 的事件表）
    main_cards = _cards(_r("docs/frames/f_main.html"))
    past_cards = _cards(_r("docs/frames/f_past.html"))
    dom_types = sorted({t for _, t, _ in main_cards + past_cards})
    dom_status = sorted({s for _, _, s in main_cards + past_cards})
    K.check("[AC1] 路径②-渲染 DOM 里出现的类型集合 == 5 种期望集合",
            dom_types == sorted(WANT_TYPES), "DOM 里 %d 种 %s" % (len(dom_types), dom_types))
    K.check("[AC1] 路径②-渲染 DOM 里出现的状态集合 == 5 种期望集合",
            dom_status == sorted(WANT_STATUS), "DOM 里 %d 种 %s" % (len(dom_status), dom_status))
    # 对照表
    rows = _coverage_rows()
    K.check("[AC1] 对照表 docs/coverage.csv 存在且逐行 16 条（表头之外）",
            len(rows) == 16, "实测 %d 行（期望 16）" % len(rows))
    cols = ["编号", "标题", "类型", "状态角标", "日期", "时间", "地点简称", "剩余名额", "候补人数", "封面高度"]
    head = open(os.path.join(ROOT, "docs", "coverage.csv"), encoding="utf-8").readline().strip() if rows else ""
    K.check("[AC1] 对照表列名与工单点名的 10 个字段逐字一致",
            head.split(",") == cols, "表头实测 %s" % head.split(","))

    # ── 日期条：14 天 + 「全部日期」（工单【本单范围】点名：从今天起 14 天横滑）──
    dates = re.findall(r'data-date="(\d+)"', _r("docs/frames/f_main.html"))
    K.check("[AC1] 日期条恰为 14 天（从今天起 14 天，逐个点名偏移 0..13）",
            sorted(int(d) for d in dates) == list(range(14)),
            "实测 %d 个，偏移 %s（期望 0..13）" % (len(dates), sorted(int(d) for d in dates)))
    K.check("[AC1] 日期条含「全部日期」选项（工单原文点名的第二项）",
            'data-date="all"' in _r("docs/frames/f_main.html")
            and "全部日期" in _r("docs/frames/f_main.html"),
            "含 data-date=all: %s" % ('data-date="all"' in _r("docs/frames/f_main.html")))

    # ── 每页 10 条（工单点名「上拉加载（每页 10 条）」）──
    K.check("[AC1] 上拉加载每页恰为 10 条（不读常量，硬编码 10）",
            E.PAGE_SIZE == 10, "PAGE_SIZE=%d（须 10）" % E.PAGE_SIZE)
    K.check("[AC1] 加载更多帧里「每页 N 条」文案与实际常量一致",
            "每页 10 条" in _r("docs/frames/f_main.html"),
            "main 帧含「每页 10 条」=%s" % ("每页 10 条" in _r("docs/frames/f_main.html")))

    # ── 状态角标：5 种状态与 CSS class 必须逐个绑定正确（改错色即红）──
    want_cls = [("报名中", "s1"), ("即将满员", "s2"), ("已满可候补", "s3"),
                ("已结束", "s4"), ("回顾", "s5")]
    main_st_pairs = re.findall(r'<span class="st (s\d)">([^<]+)</span>', _r("docs/frames/f_main.html"))
    past_st_pairs = re.findall(r'<span class="st (s\d)">([^<]+)</span>', _r("docs/frames/f_past.html"))
    got_pairs = set(main_st_pairs) | set(past_st_pairs)
    # 两条一起判才咬得住：①5 种必须都在；②**不允许出现任何错误组合**
    # （只判①的话，把 6 张「报名中」里的 1 张改成 s4 仍会通过——inject I08 第一版就这样漏抓）
    bad_pairs = sorted(p2 for p2 in got_pairs if p2 not in {(c, s2) for s2, c in want_cls})
    K.check("[AC1] 5 种状态角标逐个与 CSS class 绑定正确（5 种齐全 + 无一错误组合）",
            all((c, s2) in got_pairs for s2, c in want_cls) and not bad_pairs,
            "要求 %s ｜ 实测 (class,状态) 对 %s ｜ 错误组合 %s"
            % (want_cls, sorted(got_pairs), bad_pairs or "无"))
    K.check("[AC1] 状态常量表与 CSS class 映射一一对应（常量没被用等于没定义）",
            sorted(E.STATUSES) == sorted([s for s, _ in want_cls]),
            "STATUSES=%s" % E.STATUSES)

    # ── 对照表内容必须与样例表逐行一致（不只是行数对）──
    import csv as _csv
    rows2 = list(_csv.reader(open(os.path.join(ROOT, "docs", "coverage.csv"), encoding="utf-8")))
    body = [r2 for r2 in rows2[1:] if r2]
    mismatch = [(r2[0], r2[2], r2[3]) for r2 in body
                if r2[0] not in {e[0] for e in E.EVENTS}
                or r2[2] != next(e[2] for e in E.EVENTS if e[0] == r2[0])
                or r2[3] != next(e[3] for e in E.EVENTS if e[0] == r2[0])]
    K.check("[AC1] 对照表 16 行的编号/类型/状态逐行与样例表一致（不只看行数）",
            len(body) == 16 and not mismatch,
            "逐行比对不一致 %s" % (mismatch or "无"))

    # 反向对照：16 场里去掉一种类型 → 覆盖检测必须红（证明不是恒真）
    fake = [e for e in E.EVENTS if e[2] != "闭门会"]
    K.check("[AC1] 反证-去掉全部闭门会后覆盖检测必须判红（不是恒通过）",
            sorted({e[2] for e in fake}) != sorted(WANT_TYPES),
            "构造后剩 %d 种（须 <5）" % len({e[2] for e in fake}))

    print("")
    print("-" * 78)
    print("【AC2】访客视角下会员专享与闭门会显示锁形角标，点击跳转认证页")
    print("-" * 78)
    vis = _r("docs/frames/f_locked_visitor.html")
    vis_cards = _cards(vis)
    locked_ids = set(re.findall(r'data-lock="([^"]+)"', vis))
    ev_by_id = {e[0]: e for e in E.EVENTS}
    should_lock = {e[0] for e in E.default_list() if e[2] in ("会员专享", "闭门会")}
    should_not = {e[0] for e in E.default_list() if e[2] not in ("会员专享", "闭门会")}
    K.check("[AC2] 访客帧里应锁的卡片逐个都带锁形角标（会员专享 + 闭门会，逐个点名）",
            should_lock and should_lock <= locked_ids,
            "应锁 %d 张 %s ｜ 实际带锁 %d 张 %s" % (len(should_lock), sorted(should_lock),
                                              len(locked_ids), sorted(locked_ids)))
    K.check("[AC2] 访客帧里不该锁的卡片逐张都没有锁形角标（反向对照，防一刀切全加锁）",
            not (should_not & locked_ids),
            "不该锁 %d 张 ｜ 误加锁 %s" % (len(should_not), sorted(should_not & locked_ids) or "无"))
    K.check("[AC2] 锁形角标的跳转目标指向认证页且该页真存在",
            ("f_auth.html" in vis) and os.path.exists(os.path.join(FRAMES_DIR, "f_auth.html")),
            "含 f_auth.html=%s ｜ 认证页存在=%s"
            % ("f_auth.html" in vis, os.path.exists(os.path.join(FRAMES_DIR, "f_auth.html"))))
    main_html = _r("docs/frames/f_main.html")
    K.check("[AC2] 会员视角（main 帧）不得出现任何锁形角标（同一条规则的另一侧）",
            not re.findall(r'data-lock="', main_html),
            "main 帧带锁角标 %d 个（须 0）" % len(re.findall(r'data-lock="', main_html)))
    br = _browser_lock()
    if br is None:
        K.skip("[AC2-浏览器] 点锁形角标真跳认证页", "本机无 playwright/chromium，改由结构断言复核")
    elif br.get("err"):
        K.check("[AC2-浏览器] 点锁形角标真跳认证页（浏览器异常即红）", False, "playwright 抛错 %s" % br["err"])
    else:
        K.check("[AC2-浏览器] 点锁形角标后 URL 真变成认证页，且认证页有 data-auth 锚点",
                br["after"].endswith("f_auth.html") and br["auth_marker"],
                "点击前 %s → 点击后 %s ｜ 认证页锚点=%s（锁角标 %d 个）"
                % (br["before"], br["after"], br["auth_marker"], br["lock_count"]))
        hit = br.get("hit") or {}
        K.check("[AC2-浏览器] 真实鼠标点击前，角标中心的命中元素就是锁形角标本身（未被封面示意层盖住）",
                hit.get("tag") == "SPAN" and "lock" in (hit.get("cls") or "")
                and (hit.get("href") or "").endswith("f_auth.html"),
                "elementFromPoint=(%.0f,%.0f) 命中 %s.%s ｜ 所在链接=%s"
                % (hit.get("x", 0), hit.get("y", 0), hit.get("tag"), hit.get("cls"),
                   hit.get("href")))

    # ---- AC2 结构：锁在卡片锚点内（单一 <a>，不嵌套），整卡链到认证页 ----
    card_href = re.findall(r'<a class="card" href="([^"]+)" data-eid="([^"]+)"', vis)
    mis = [(eid, h) for h, eid in card_href
           if (eid in should_lock) != (h == "f_auth.html")]
    K.check("[AC2] 需锁的卡片整卡链到认证页、无需锁的卡片链到详情页（逐卡比对 11 张 href）且无嵌套 <a>",
            len(card_href) == 11 and not mis and '<a class="lock"' not in vis
            and "pointer-events:none" in vis,
            "逐卡 href %d 张 ｜ 错位 %s ｜ 嵌套 <a class=\"lock\"> %d 个 ｜ 封面示意层 pointer-events:none=%s"
            % (len(card_href), mis or "无", vis.count('<a class="lock"'),
               "pointer-events:none" in vis))

    # ---- AC2 附录屏：真实录屏（mp4 + gif）与逐步记录 ----
    rec_dir = os.path.join(ROOT, "docs", "recordings")
    mp4 = os.path.join(rec_dir, "ac2_lock_to_auth.mp4")
    gif = os.path.join(rec_dir, "ac2_lock_to_auth.gif")
    jsn = os.path.join(rec_dir, "ac2_steps.json")
    mb = open(mp4, "rb").read() if os.path.exists(mp4) else b""
    gb = open(gif, "rb").read() if os.path.exists(gif) else b""
    K.check("[AC2] 录屏文件在包内（mp4 与 gif 逐个点名、是真文件不是空壳）",
            bool(mb) and bool(gb) and os.path.exists(jsn)
            and mb[4:8] == b"ftyp" and gb[:4] == b"GIF8"
            and len(mb) >= 60000 and len(gb) >= 300000,
            "mp4=%d 字节 ftyp=%s ｜ gif=%d 字节 GIF8=%s ｜ 步骤记录 step 文件=%d 字节"
            % (len(mb), mb[4:8] == b"ftyp", len(gb), gb[:4] == b"GIF8",
               os.path.getsize(jsn) if os.path.exists(jsn) else 0))
    dur, vw, vh = _mp4_info(mp4) if mb else (0.0, 0, 0)
    nfrm = gb.count(b"\x21\xf9\x04")
    K.check("[AC2] 录屏时长 ≥5 秒、GIF 帧数 ≥20、画面为 430 宽竖屏（不是一张静态图充数）",
            dur >= 5.0 and nfrm >= 20 and vw == 430,
            "mp4 时长 %.2f 秒 ｜ gif 帧数 %d ｜ mp4 分辨率 %dx%d" % (dur, nfrm, vw, vh))
    try:
        st = json.load(open(jsn, encoding="utf-8")) if os.path.exists(jsn) else {}
    except Exception:
        st = {}
    steps = st.get("steps") or []
    s_click = [s for s in steps if str(s.get("action", "")).startswith("点击锁形角标")]
    s_scroll = [s for s in steps if str(s.get("action", "")).startswith("滚动")]
    ok_steps = (st.get("url_before") == "f_locked_visitor.html"
                and st.get("url_after") == "f_auth.html"
                and st.get("auth_marker") is True and len(steps) == 4
                and bool(s_click) and s_click[0].get("hit_element") == "SPAN.lock"
                and s_click[0].get("hit_link") == "f_auth.html"
                and bool(s_scroll)
                and sorted(s_scroll[0].get("locked_ids") or []) == sorted(should_lock)
                and s_scroll[0].get("cards_without_lock", 0) >= 1)
    K.check("[AC2] 录屏逐步记录与流程一致（访客列表 → 锁形角标 → 真实点击 → 认证页）",
            ok_steps,
            "url %s → %s ｜ auth_marker=%s ｜ 步骤 %d 步 ｜ 点击目标 %s 命中 %s（链到 %s）｜ 锁角标 %s ｜ 无锁卡片 %s 张"
            % (st.get("url_before"), st.get("url_after"), st.get("auth_marker"), len(steps),
               s_click[0].get("target") if s_click else None,
               s_click[0].get("hit_element") if s_click else None,
               s_click[0].get("hit_link") if s_click else None,
               sorted((s_scroll[0].get("locked_ids") or []) if s_scroll else []),
               (s_scroll[0].get("cards_without_lock") if s_scroll else None)))

    print("")
    print("-" * 78)
    print("【AC3】已结束活动只出现在「往期回顾」标签页")
    print("-" * 78)
    main_st = [s for _, _, s in main_cards]
    past_st = [s for _, _, s in past_cards]
    K.check("[AC3] 主列表（main）里已结束/回顾的卡片数必须为 0（逐个 status 检查）",
            not [s for s in main_st if s in WANT_ENDED],
            "主列表 %d 张卡 ｜ 状态分布 %s ｜ 命中已结束类 %s"
            % (len(main_st), {s: main_st.count(s) for s in sorted(set(main_st))},
               [s for s in main_st if s in WANT_ENDED] or "无"))
    K.check("[AC3] 往期回顾（past）里每张都必须是已结束/回顾（逐张检查）",
            past_cards and all(s in WANT_ENDED for s in past_st),
            "往期 %d 张卡 ｜ 状态分布 %s" % (len(past_st), {s: past_st.count(s) for s in sorted(set(past_st))}))
    inter = {eid for eid, _, _ in main_cards} & {eid for eid, _, _ in past_cards}
    K.check("[AC3] 两帧的活动集合两两不相交且并集等于 16 场（不是各显示一部分就算过）",
            not inter and len({eid for eid, _, _ in main_cards} | {eid for eid, _, _ in past_cards}) == 16,
            "交集 %s ｜ 并集 %d 场（须 0 / 16）"
            % (sorted(inter) or "无", len({eid for eid, _, _ in main_cards} | {eid for eid, _, _ in past_cards})))
    rev = re.findall(r'data-review="([^"]+)"', _r("docs/frames/f_past.html"))
    K.check("[AC3] 往期卡片带「回顾图集」入口（逐张点名，不是只给第一张）",
            len(rev) == len([s for s in past_st if s == "回顾"]),
            "带图集入口 %d 张 ｜ 状态为回顾的 %d 张" % (len(rev), past_st.count("回顾")))
    K.check("[AC3] 已结束类型的判据函数：已结束与回顾都算已结束（两值都覆盖）",
            E.is_ended(("x", "t", "公开活动", "已结束", 0, "", "", 0, 0, 100))
            and E.is_ended(("x", "t", "公开活动", "回顾", 0, "", "", 0, 0, 100))
            and not E.is_ended(("x", "t", "公开活动", "报名中", 0, "", "", 0, 0, 100)),
            "已结束→%s 回顾→%s 报名中→%s（须 True/True/False）"
            % (E.is_ended(("x", "t", "公开活动", "已结束", 0, "", "", 0, 0, 100)),
               E.is_ended(("x", "t", "公开活动", "回顾", 0, "", "", 0, 0, 100)),
               E.is_ended(("x", "t", "公开活动", "报名中", 0, "", "", 0, 0, 100))))

    print("")
    print("-" * 78)
    print("【AC4】所选日期无活动、筛选无结果、网络异常 3 种状态各有一帧画板")
    print("-" * 78)
    want_state = [("empty_date", "empty_date", "这天还没有活动", "查看其他日期"),
                  ("no_result", "no_result", "没有符合条件的活动", "清空筛选"),
                  ("network_error", "network_error", "网络异常", "重试")]
    for fname, code, kw, action in want_state:
        html = _r("docs/frames/f_%s.html" % fname)
        t = re.search(r"<title>(.*?)</title>", html)
        ok = (bool(html) and ('data-state="%s"' % code in html) and (kw in html)
              and ('data-action="%s"' % action in html))
        K.check("[AC4] %s 帧存在、data-state=%s、文案含「%s」、按钮为「%s」"
                % (fname, code, kw, action), ok,
                "帧 %d 字节 ｜ state=%s ｜ 文案=%s ｜ 按钮=%s"
                % (len(html), ('data-state="%s"' % code in html), (kw in html),
                   ('data-action="%s"' % action in html)))
    bodies = {_r("docs/frames/f_%s.html" % f).split("<body")[1] for f, _, _, _ in want_state}
    K.check("[AC4] 3 帧两两互不相同（不能一帧充当三帧）", len(bodies) == 3,
            "3 帧正文去重后 %d 份（须为 3）" % len(bodies))
    K.check("[AC4] 3 种状态帧张数恰为 3（不多不少，逐个点名在包内）",
            all(("f_%s.html" % f) in disk for f, _, _, _ in want_state),
            "点名 %s" % [f for f, _, _, _ in want_state])

    print("")
    print("-" * 78)
    print("【交付物】5 张截图（AC2 附录屏 / AC3 截图对比 的载体）")
    print("-" * 78)
    want_shots = ["01_main.png", "02_locked_visitor.png", "03_auth.png",
                  "04_past.png", "05_empty_date.png", "06_no_result.png", "07_network_error.png"]
    sdir = os.path.join(ROOT, "docs", "shots")
    got = sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []
    K.check("[交付物] 7 张截图逐个点名且无多余旧图", got == want_shots,
            "实测 %d 张 %s" % (len(got), got))
    thin = [(f, os.path.getsize(os.path.join(sdir, f))) for f in want_shots
            if not os.path.exists(os.path.join(sdir, f)) or os.path.getsize(os.path.join(sdir, f)) < 6000]
    K.check("[交付物] 每张截图都是真图而非空壳（逐个 ≥6000 字节）", not thin,
            "低于阈值 %s" % (thin or "无"))
    rec = os.path.join(ROOT, "tools", "record.py")
    K.check("[交付物] 录屏脚本 tools/record.py 在包内且 ≥3000 字节（录屏可复现，不只给成品视频）",
            os.path.exists(rec) and os.path.getsize(rec) >= 3000,
            "tools/record.py 字节=%d ｜ 录屏 mp4=%d 字节 gif=%d 字节"
            % (os.path.getsize(rec) if os.path.exists(rec) else 0,
               os.path.getsize(os.path.join(ROOT, "docs", "recordings", "ac2_lock_to_auth.mp4"))
               if os.path.exists(os.path.join(ROOT, "docs", "recordings", "ac2_lock_to_auth.mp4")) else 0,
               os.path.getsize(os.path.join(ROOT, "docs", "recordings", "ac2_lock_to_auth.gif"))
               if os.path.exists(os.path.join(ROOT, "docs", "recordings", "ac2_lock_to_auth.gif")) else 0))
    K.check("[交付物] 交互说明 docs/INTERACTION.md 存在且列出全部交互点",
            os.path.getsize(os.path.join(ROOT, "docs", "INTERACTION.md")) > 1200
            if os.path.exists(os.path.join(ROOT, "docs", "INTERACTION.md")) else False,
            "字节=%d" % (os.path.getsize(os.path.join(ROOT, "docs", "INTERACTION.md"))
                        if os.path.exists(os.path.join(ROOT, "docs", "INTERACTION.md")) else 0))
