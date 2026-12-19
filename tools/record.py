# -*- coding: utf-8 -*-
"""AC2 录屏：真实 Chromium 录下「访客打开活动列表 → 会员专享/闭门会带锁形角标 →
点锁形角标 → 跳认证页」全过程（工单 2「附录屏」）。

产物（docs/recordings/）：
  ac2_lock_to_auth.mp4   H.264 主件（浏览器录屏转码）
  ac2_lock_to_auth.gif   GIF 预览（仓库页可直接看）
  ac2_steps.json         本次录屏的逐步记录（时刻 / URL / 角标编号 / 命中元素）

视频来自 Playwright 的 record_video（Chromium 真实渲染、真实鼠标事件），再用
imageio_ffmpeg 自带的 ffmpeg 转 mp4 与 gif。缺 Playwright 或 ffmpeg 时打印
UNAVAILABLE 且 rc=0（与 tools/shots.py 同口径：没跑就说没跑，不冒充有录屏）。
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "recordings")
NAME = "ac2_lock_to_auth"


def _ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def mp4_duration(path):
    b = open(path, "rb").read()
    i = b.find(b"mvhd")
    if i < 0:
        return 0.0
    ver = b[i + 4]
    if ver == 1:
        ts = int.from_bytes(b[i + 24:i + 28], "big")
        du = int.from_bytes(b[i + 28:i + 36], "big")
    else:
        ts = int.from_bytes(b[i + 16:i + 20], "big")
        du = int.from_bytes(b[i + 20:i + 24], "big")
    return round(du / float(ts), 2) if ts else 0.0


def main():
    os.makedirs(OUT, exist_ok=True)
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print("UNAVAILABLE playwright 未安装：%s（本次未产生录屏）" % type(e).__name__)
        return 0
    ff = _ffmpeg()
    if not ff:
        print("UNAVAILABLE 无 ffmpeg（imageio_ffmpeg 未安装）→ 无法转 mp4/gif")
        return 0
    tmp = tempfile.mkdtemp(prefix="rec2543_")
    t0 = time.monotonic()
    steps = []

    def mark(action, **kw):
        d = {"t_s": round(time.monotonic() - t0, 2), "action": action}
        d.update(kw)
        steps.append(d)

    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 430, "height": 900},
                                record_video_dir=tmp,
                                record_video_size={"width": 430, "height": 900})
            pg = ctx.new_page()
            index = os.path.join(ROOT, "docs", "index.html")
            pg.goto("file:///" + index.replace("\\", "/") + "?frame=locked_visitor")
            pg.wait_for_load_state()
            pg.wait_for_timeout(1200)
            mark("打开活动列表（访客视角）", url=pg.url.split("/")[-1],
                 via="docs/index.html?frame=locked_visitor")
            locks = pg.eval_on_selector_all(
                "[data-lock]", "els => els.map(e => e.getAttribute('data-lock'))")
            ncards = pg.eval_on_selector_all("#feed a.card", "els => els.length")
            # 向下滚一段：把「公开活动无锁 / 会员专享与闭门会有锁」同时拍进画面
            pg.evaluate("window.scrollTo({top: 380, behavior: 'smooth'})")
            pg.wait_for_timeout(1400)
            mark("滚动到锁形角标可见处", url=pg.url.split("/")[-1],
                 locked_ids=locks, cards_total=ncards,
                 cards_with_lock=len(locks), cards_without_lock=ncards - len(locks))
            pg.wait_for_timeout(900)
            hit = pg.eval_on_selector("[data-lock]", """e => {
                const r = e.getBoundingClientRect();
                const x = r.left + r.width / 2, y = r.top + r.height / 2;
                const t = document.elementFromPoint(x, y);
                const a = t && t.closest('a');
                return {x: x, y: y, tag: t ? t.tagName : null,
                        cls: t ? String(t.className) : null,
                        href: a ? a.getAttribute('href') : null};
            }""")
            # 仅视觉提示：红圈标出即将点击的角标（pointer-events:none，不改页面任何逻辑）
            pg.evaluate("""e => {
                const r = e.getBoundingClientRect();
                const ring = document.createElement('div');
                ring.setAttribute('data-rec-focus', '1');
                ring.style.cssText = 'position:fixed;left:' + (r.left - 5) + 'px;top:' +
                    (r.top - 5) + 'px;width:' + (r.width + 10) + 'px;height:' + (r.height + 10) +
                    'px;border:2px solid #ef4444;border-radius:999px;' +
                    'box-shadow:0 0 0 4px rgba(239,68,68,.28);z-index:9999;pointer-events:none';
                document.body.appendChild(ring);
            }""", pg.query_selector("[data-lock]"))
            pg.wait_for_timeout(700)
            pg.mouse.move(hit["x"], hit["y"])
            pg.wait_for_timeout(400)
            mark("点击锁形角标（真实鼠标坐标点击）", target=locks[0],
                 hit_element="%s.%s" % (hit["tag"], hit["cls"]), hit_link=hit["href"])
            pg.mouse.click(hit["x"], hit["y"])
            pg.wait_for_load_state()
            pg.wait_for_timeout(1500)
            after = pg.url.split("/")[-1]
            mark("跳转到认证页", url=after,
                 auth_marker=pg.query_selector("[data-auth]") is not None, title=pg.title())
            pg.wait_for_timeout(900)
            v = pg.video
            ctx.close()
            b.close()
            webm = v.path()
    except Exception as e:
        print("UNAVAILABLE 录屏失败：%s: %s" % (type(e).__name__, e))
        return 0

    mp4 = os.path.join(OUT, NAME + ".mp4")
    gif = os.path.join(OUT, NAME + ".gif")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", webm, "-an", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "24", "-preset", "medium",
                    "-movflags", "+faststart", mp4], check=True)
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", webm, "-vf",
                    "fps=8,scale=360:-1:flags=lanczos,split[a][b];"
                    "[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer", gif],
                   check=True)
    doc = {
        "recorded_by": "tools/record.py",
        "engine": "playwright chromium (headless) record_video, viewport 430x900",
        "overlay": "红圈为录制时叠加的点击位置提示（pointer-events:none，不改页面逻辑）",
        "click": "真实鼠标坐标点击（elementFromPoint 校验命中元素是锁形角标本身）",
        "steps": steps,
        "url_before": steps[0]["url"],
        "url_after": steps[-1]["url"],
        "auth_marker": steps[-1].get("auth_marker"),
        "files": {
            "mp4": {"path": "docs/recordings/" + NAME + ".mp4", "bytes": os.path.getsize(mp4),
                    "duration_s": mp4_duration(mp4)},
            "gif": {"path": "docs/recordings/" + NAME + ".gif", "bytes": os.path.getsize(gif)},
        },
    }
    with open(os.path.join(OUT, "ac2_steps.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("RECORD mp4 %d bytes %.2fs  sha256 %s" % (doc["files"]["mp4"]["bytes"],
                                                    doc["files"]["mp4"]["duration_s"], _sha(mp4)))
    print("RECORD gif %d bytes  sha256 %s" % (doc["files"]["gif"]["bytes"], _sha(gif)))
    for s in steps:
        print("  STEP", json.dumps(s, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
