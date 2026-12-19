# -*- coding: utf-8 -*-
"""生成 docs/VERIFICATION_MATRIX.md 与 docs/INTERACTION.md（取自实跑输出与代码清单）。"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
sys.path.insert(0, os.path.join(ROOT, "tools"))

ORDER = ["main", "locked_visitor", "past", "empty_date", "no_result",
         "network_error", "loading_more", "end", "auth"]


def main():
    r = subprocess.run([sys.executable, "tools/verify.py"], cwd=ROOT, env=ENV,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout or ""
    rows = []
    for ln in out.splitlines():
        m = re.match(r"^\[(PASS|FAIL|SKIP)\] (\[(?:AC\d|交付物)\]) (.+)$", ln)
        if m:
            rows.append((m.group(1), m.group(2), m.group(3)[:120]))
    import inject as INJ
    import mutate as MU

    L = ["# 验证矩阵", "",
         "本表由 `tools/build_matrix.py` 从 `python tools/verify.py` 的实跑 stdout 生成；"
         "注入与变异条目取自代码清单。", "", "## 一、逐条 AC 的断言", ""]
    cur = None
    for st, ac, name in rows:
        if ac != cur:
            L += ["", "### %s" % ac, "", "| 状态 | 断言 |", "|---|---|"]
            cur = ac
        L.append("| %s | %s |" % (st, name.replace("|", "/")))
    L += ["", "## 二、交付物存在性", "",
          "9 帧 HTML 逐帧点名 + 每帧 ≥4000 字节（防空壳）+ index.html 的 ?frame= 与下拉 + "
          "7 张截图逐张点名且 ≥6000 字节。", "",
          "## 三、缺陷注入（%d 处）" % len(INJ.INJECTIONS), "",
          "| 编号 | 目标文件 | 注入 |", "|---|---|---|"]
    for iid, rel, old, new in INJ.INJECTIONS:
        if old == "" and new == "__DEL__":
            what = "删除文件"
        elif isinstance(old, (list, tuple)):
            what = "；".join("`%s` → `%s`" % (str(o)[:36], str(nw)[:36]) for o, nw in old)
        elif old == "" and str(new).startswith("__TRUNC__:"):
            what = "截断到 %s 字节" % new.split(":")[1]
        else:
            what = "`%s` → `%s`" % (old[:40], new[:40])
        L.append("| %s | `%s` | %s |" % (iid, rel, what))
    L += ["", "## 四、口径变异（%d 处）" % len(MU.MUTATIONS), "",
          "变异改**口径代码**（改完先重跑 gen 让 10 帧产物跟上）；注入改**已生成的 HTML 与截图**（绝不 regen）。", "",
          "| 编号 | 目标文件 | 改法 |", "|---|---|---|"]
    for mid, rel, old, new in MU.MUTATIONS:
        L.append("| %s | `%s` | `%s` → `%s` |" % (mid, rel, str(old)[:36], str(new)[:36]))
    L += ["", "## 五、阈值与处置", "",
          "- 通过线：verify 100% PASS 且 0 SKIP；mutate 全抓、MISSED 0、INVALID 0；inject 全抓；PII hits=0。",
          "- 任一 MISSED：先问「数据里有没有能走到该分支的输入」，再怀疑断言；补定向用例后重跑。",
          "- 变异与注入全程比对交付树 sha256，差异必须为 0（防变异残留进包）。",
          "- 跨平台：Windows 与 Ubuntu 各跑一遍，日志在 `report/`。", ""]
    open(os.path.join(ROOT, "docs", "VERIFICATION_MATRIX.md"), "w",
         encoding="utf-8", newline="\n").write("\n".join(L))

    I = ["# 交互说明（INTERACTION）", "",
         "10 帧各自是独立 HTML，断网双击可打开（430 宽小程序视口）；"
         "`docs/index.html?frame=xxx` 或顶部「画板索引」下拉可直达任一帧。", "",
         "## 帧一览", "",
         "| 帧 | 内容 |", "|---|---|",
         "| `main` | 主列表：双列瀑布流、14 天日期条、「全部日期」、5 类型筛选、「我报名的」入口、上拉加载提示 |",
         "| `locked_visitor` | 访客视角：会员专享与闭门会卡片带锁形角标（🔒 需认证） |",
         "| `auth` | 认证页：从锁形角标点进来的落点 |",
         "| `past` | 往期回顾：只显示已结束/回顾，卡片带「回顾图集」入口，底部到底提示 |",
         "| `empty_date` | 所选日期无活动空态（建议查看其他日期） |",
         "| `no_result` | 筛选无结果空态（清空筛选） |",
         "| `network_error` | 网络异常（错误码 E-NET-000 + 重试） |",
         "| `loading_more` | 上拉加载更多中（骨架屏 4 张 + 加载提示） |",
         "| `end` | 到底提示（共 N 场即将开始的活动） |", "",
         "## 交互点", "",
         "| 编号 | 交互 | 触发 | 结果 | 对应帧 |", "|---|---|---|---|---|",
         "| I1 | 选日期 | 点日期条某一日 | 该日高亮、`body[data-date]` 变成该日偏移；该日无活动则显示空态 | `main` / `empty_date` |",
         "| I2 | 全部日期 | 点「全部日期」 | `body[data-date]=all`，恢复全量列表 | `main` |",
         "| I3 | 类型筛选 | 点类型标签 | 该标签高亮、`body[data-type]` 变更、只显示该类型卡片、`body[data-visible]` 为可见张数 | `main` / `no_result` |",
         "| I4 | 我报名的 | 点入口 | 进入「我报名的」列表（原型占位，本次未画） | `main` |",
         "| I5 | 上拉加载 | 滚到底 | 显示骨架屏与「加载更多中…」，加载完追加下一页（每页 10 条） | `loading_more` / `end` |",
         "| I6 | 下拉刷新 | 顶部下拉 | 重新拉取第一页（原型占位） | `main` |",
         "| I7 | 点卡片 | 点卡片本体 | 进入活动详情占位页 `f_detail.html?eid=…`；访客视角下带锁的卡片（会员专享/闭门会）整卡链到认证页 `f_auth.html` | 全部列表帧 / `locked_visitor` |",
         "| I8 | 长按卡片 | 按住 600ms | 弹出「分享给同事」菜单，`body[data-share]` 记录被长按的活动编号 | 全部列表帧 |",
         "| I9 | 锁形角标 | 点 🔒 需认证（角标是卡片链接内的 span，整卡可点，真实鼠标点得到） | 跳转认证页 `f_auth.html`（访客视角下的会员专享与闭门会） | `locked_visitor` → `auth` |",
         "| I10 | 往期回顾标签 | 点「往期回顾」 | 只显示已结束/回顾的活动，卡片带回顾图集入口 | `past` |", "",
         "## 规则（与工单【本单范围】一致）", "",
         "- 已结束活动默认不出现在列表：`is_ended()` 判定「已结束」与「回顾」两种状态，主列表过滤掉，只在往期回顾显示。",
         "- 访客锁形角标：`lock_required()` 只对「会员专享」与「闭门会」两种类型返回真；会员视角一律不加锁。",
         "- 封面高度不等：卡片封面高度取自样例表第 10 列（160~260px），双列瀑布流用 CSS `column-count:2` + `break-inside:avoid`。",
         "- 标题两行截断：`-webkit-line-clamp:2` + 固定高度 35px。",
         "- 每页 10 条；状态角标 5 种（报名中 / 即将满员 / 已满可候补 / 已结束 / 回顾），"
         "「已满可候补」显示候补人数、「报名中/即将满员」显示剩余名额。", "",
         "## AC2 录屏", "",
         "`docs/recordings/ac2_lock_to_auth.mp4`（H.264，430×900）与同名 `.gif` 为真实 Chromium 录屏，"
         "`docs/recordings/ac2_steps.json` 为逐步记录。内容：访客打开活动列表 "
         "`docs/index.html?frame=locked_visitor` → 会员专享与闭门会卡片带「🔒 需认证」角标"
         "（公开活动卡片无角标作对照）→ 真实鼠标点锁形角标 → 跳认证页 `f_auth.html`。"
         "视频里的红圈是录制时叠加的点击位置提示（`pointer-events:none`），不改页面逻辑。"
         "复现：`python tools/record.py`（需 Playwright + imageio_ffmpeg）。", ""]
    open(os.path.join(ROOT, "docs", "INTERACTION.md"), "w",
         encoding="utf-8", newline="\n").write("\n".join(I))
    print("WROTE VERIFICATION_MATRIX.md 与 INTERACTION.md ｜ 断言行 %d ｜ 注入 %d ｜ 变异 %d"
          % (len(rows), len(INJ.INJECTIONS), len(MU.MUTATIONS)))
    return 0 if r.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
