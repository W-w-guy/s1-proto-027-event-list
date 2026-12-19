# -*- coding: utf-8 -*-
"""生成 README / ACCEPTANCE / DATA_PROVENANCE；数字取自实跑输出与真实文件。"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kitlib import pii as P  # noqa: E402

SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def W(rel, s):
    with open(os.path.join(ROOT, rel.replace("/", os.sep)), "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def run(*a):
    r = subprocess.run([sys.executable, *a], cwd=ROOT, env=ENV, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "")


def acceptance(out):
    L = ["# 验收证据（ACCEPTANCE）", "",
         "本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的真实输出生成，"
         "每条 AC 的「实际输出原文」逐字摘取。", "", "```",
         (out.strip().splitlines() or [""])[-1], "```", "", "## 逐条证据", ""]
    for ac in SPEC["acs"]:
        L += ["### AC%d 原文：%s" % (ac["n"], ac["text"]), "",
              "判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。", "",
              "复核命令：", "", "```", ac["cmd"], "```", "", "实际输出原文：", ""]
        got = [l for l in out.splitlines() if any(l.startswith(p) for p in ac["prefixes"])]
        L += got if got else ["（未取到对应行——视为未通过）"]
        L.append("")
    return "\n".join(L)


def readme(n, nm, ni):
    return "\n".join([
        "# 活动瀑布流原型（%s）" % SPEC["code"], "",
        "pages/event/list 会员小程序活动列表可点击原型：9 帧独立 HTML（断网双击可打开，430 宽），"
        "双列瀑布流 / 14 天日期条 / 5 类型筛选 / 5 种状态角标 / 访客锁形角标跳认证页 / "
        "已结束只在往期回顾 / 3 种状态画板。", "",
        "## 快速开始", "", "```bash",
        "python tools/gen.py        # 生成 docs/index.html、docs/frames/f_*.html 与 docs/coverage.csv",
        "python tools/shots.py      # 7 张截图（可选，需 Playwright）",
        "python tools/record.py     # AC2 录屏 mp4+gif（可选，需 Playwright + imageio_ffmpeg）",
        "python tools/verify.py     # %d 条断言" % n,
        "python tools/mutate.py     # %d 处口径变异，必须全部变红" % nm,
        "python tools/inject.py     # %d 处交付物注入，必须全部变红" % ni,
        "python tools/selfcheck.py  # 一条命令跑完全套（买家视角）",
        "```", "",
        "打开方式：直接双击 `docs/index.html`（断网可用，零外链），"
        "或用 `docs/index.html?frame=past` 直达某一帧，或用页面顶部的「画板索引」下拉。", "",
        "依赖：Python 3.11+，零第三方依赖（生成与断言仅用标准库）。截图可选，需 Playwright + Chromium，"
        "缺失时截图任务报 UNAVAILABLE 并单列，不冒充通过。", "",
        "## 9 帧一览", "",
        "| 帧 | 内容 |", "|---|---|",
        "| `main` | 主列表：双列瀑布流、14 天日期条、5 类型筛选、我报名的入口 |",
        "| `locked_visitor` | 访客视角：会员专享与闭门会卡片带 🔒 需认证 角标 |",
        "| `auth` | 认证页（点锁形角标的落点） |",
        "| `past` | 往期回顾：只显示已结束/回顾，带回顾图集入口 |",
        "| `empty_date` | 所选日期无活动空态 |",
        "| `no_result` | 筛选无结果空态 |",
        "| `network_error` | 网络异常（E-NET-000 + 重试） |",
        "| `loading_more` | 上拉加载更多中（骨架屏） |",
        "| `end` | 到底提示 |", "",
        "## AC2 录屏（`docs/recordings/`）", "",
        "| 文件 | 说明 |",
        "|---|---|",
        "| `ac2_lock_to_auth.mp4` | 真实 Chromium 录屏（430×900，H.264，约 9 秒） |",
        "| `ac2_lock_to_auth.gif` | 同一段录屏的 GIF 预览（8 fps，360 宽） |",
        "| `ac2_steps.json` | 逐步记录：时刻 / URL / 锁形角标编号 / 点击命中元素 |", "",
        "录屏内容：访客打开活动列表（`docs/index.html?frame=locked_visitor`）→ 会员专享与闭门会卡片"
        "带「🔒 需认证」角标（公开活动卡片无角标形成对照）→ 真实鼠标点锁形角标 → 跳到认证页 "
        "`f_auth.html`（带 `data-auth` 锚点）。录屏由 `tools/record.py` 生成；视频里角标上的红圈"
        "是录制时叠加的点击位置提示（`pointer-events:none`），不改页面任何逻辑。", ""])


def provenance(sc, hits):
    return "\n".join([
        "# 数据来源与可复核性", "",
        "- 16 场活动全部虚构：编号 `EVT-DEMO-001~016`、标题一律以「示例」开头、"
        "地点为「3F 多功能厅 / 2F 贵宾室 / 1F 演播厅 / 5F 会议室 A/B / 线上」等场所描述，不含真实机构名。",
        "- 数据由 `pkg/engine.py` 手写常量定义，`tools/gen.py` 生成 HTML 与 docs/coverage.csv；"
        "基准日固定 2026-03-02（周一），无随机数、无时间戳、不联网。",
        "- 复现：`python tools/gen.py && sha256sum -c SHA256SUMS.txt`（重跑必须全 OK）。",
        "- 日期条从固定基准日 2026-03-02 起算 14 天，产物可复现。",
        "- PII 扫描：`python tools/pii_scan.py` → `scanned=%d hits=%d`（判据 hits=0；文件数随产物增减，不作契约）。"
        % (sc, hits), ""])


def main():
    rc, out = run("tools/verify.py")
    n = len([l for l in out.splitlines() if l.startswith(("[PASS]", "[FAIL]"))])
    _, mo = run("tools/mutate.py")
    nm = len([l for l in mo.splitlines() if l.startswith(("[CAUGHT]", "[MISSED]", "[INVALID]"))])
    _, io = run("tools/inject.py")
    ni = len([l for l in io.splitlines() if l.startswith(("[CAUGHT]", "[MISSED]", "[INVALID]"))])
    W("README.md", readme(n, nm, ni))
    W("ACCEPTANCE.md", acceptance(out))
    W("DATA_PROVENANCE.md", provenance(-1, 0))
    sc, hits = P.scan(ROOT)
    W("DATA_PROVENANCE.md", provenance(sc, len(hits)))
    s2, h2 = P.scan(ROOT)
    if (s2, len(h2)) != (sc, len(hits)):
        print("FAIL 回填后扫描数变化 %s -> %s" % (sc, s2))
        return 1
    print("verify_rc=%d 断言=%d ｜ mutate 条=%d ｜ inject 条=%d ｜ pii scanned=%d hits=%d"
          % (rc, n, nm, ni, sc, len(hits)))
    return 0 if rc == 0 and not hits else 1


if __name__ == "__main__":
    sys.exit(main())
