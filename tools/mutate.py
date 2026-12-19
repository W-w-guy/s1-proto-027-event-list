# -*- coding: utf-8 -*-
"""变异：改口径代码 → 先重跑 gen 让产物跟上 → 断言必须变红。"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

MUTATIONS = [
    ("M01", "pkg/engine.py",
     '    ("EVT-DEMO-016", "示例线上直播：年终复盘工作坊", "线上直播", "即将满员", 7, "20:00-21:30", "线上", 4, 0, 175),',
     '    # 变异：删掉第 16 场，只剩 15 场'),
    ("M02", "pkg/engine.py", 'LOCKED_TYPES = ["会员专享", "闭门会"]', 'LOCKED_TYPES = ["会员专享"]'),
    ("M03", "pkg/engine.py", 'LOCKED_TYPES = ["会员专享", "闭门会"]', 'LOCKED_TYPES = ["会员专享", "闭门会", "公开活动"]'),
    ("M04", "pkg/engine.py", '    return ev[3] in ("已结束", "回顾")', '    return ev[3] in ("已结束",)'),
    ("M05", "pkg/engine.py", '    return ev[3] in ("已结束", "回顾")', '    return False'),
    ("M06", "pkg/engine.py", '    return bool(is_visitor) and ev[2] in LOCKED_TYPES', '    return ev[2] in LOCKED_TYPES'),
    ("M07", "pkg/engine.py", 'DATE_BAR_DAYS = 14', 'DATE_BAR_DAYS = 7'),
    ("M08", "pkg/engine.py", 'PAGE_SIZE = 10                # 上拉加载每页 10 条', 'PAGE_SIZE = 20                # 上拉加载每页 20 条'),
    ("M09", "pkg/engine.py", 'STATUSES = ["报名中", "即将满员", "已满可候补", "已结束", "回顾"]',
     'STATUSES = ["报名中", "即将满员", "已满可候补", "已结束"]'),
    ("M10", "pkg/page.py", '<span class="tag">候补 %d 人</span>', '<span class="tag">候补</span>'),
    ("M11", "pkg/page.py", 'data-state="empty_date"', 'data-stat="empty_date"'),
    ("M12", "pkg/engine.py", 'LOCKED_TYPES = ["会员专享", "闭门会"]', 'LOCKED_TYPES = []'),
    # M13/M14/M15：AC2 返工新增的反向口径（录屏 / 真实可点）
    ("M13", "pkg/page.py", 'color:#9ca3af;font-size:11px;pointer-events:none}',
     'color:#9ca3af;font-size:11px}'),
    ("M14", "pkg/page.py", '    href = E.AUTH_PAGE if locked else ("f_detail.html?eid=%s" % eid)',
     '    href = "f_detail.html?eid=%s" % eid'),
]


def _sh(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in ("__pycache__", "report", ".pytest_cache", ".git")]
        for fn in fns:
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, root).replace(os.sep, "/")] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def _run(root):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    subprocess.run([sys.executable, os.path.join("tools", "gen.py")], cwd=root, env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout or "").strip().splitlines()
    return r.returncode, [l for l in lines if l.startswith("[FAIL]")], (lines[-1] if lines else "")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _sh(root)
    tmp = tempfile.mkdtemp(prefix="mut_")
    base = os.path.join(tmp, "base")
    shutil.copytree(root, base, ignore=shutil.ignore_patterns("__pycache__", "*.zip", "report",
                                                             ".pytest_cache", ".git"))
    rc, fails, tail = _run(base)
    print("[%s] 原件必须全绿：%s" % ("OK" if rc == 0 else "FAIL", tail))
    if rc != 0:
        print("  失败示例 %s" % fails[:2])
        return 1
    caught = missed = invalid = 0
    for mid, rel, old, new in MUTATIONS:
        d = tempfile.mkdtemp(prefix="m1_")
        cand = os.path.join(d, "c")
        shutil.copytree(root, cand, ignore=shutil.ignore_patterns("__pycache__", "*.zip", "report",
                                                                 ".pytest_cache", ".git"))
        fp = os.path.join(cand, rel.replace("/", os.sep))
        src = open(fp, encoding="utf-8").read() if os.path.exists(fp) else ""
        if old not in src:
            print("[INVALID] %s 锚点没命中：%s" % (mid, rel))
            invalid += 1
            continue
        open(fp, "w", encoding="utf-8", newline=chr(10)).write(src.replace(old, new, 1))
        if open(fp, encoding="utf-8").read() == src:
            print("[INVALID] %s 写入未改变内容" % mid)
            invalid += 1
            continue
        rc2, fails2, tail2 = _run(cand)
        if rc2 != 0 and fails2:
            print("[CAUGHT] %s -> 测试正确地变红了：%s" % (mid, fails2[0][:115]))
            caught += 1
        elif rc2 != 0:
            print("[WEAK] %s 非零退出但无用例级 FAIL：%s" % (mid, tail2))
            missed += 1
        else:
            print("[MISSED] %s 改坏后仍全绿：%s" % (mid, tail2))
            missed += 1
    after = _sh(root)
    diff = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
    print("[%s] 交付树只读校验 差异=%d %s" % ("OK" if not diff else "FAIL", len(diff), diff[:5]))
    print("MUTATION SUMMARY  CAUGHT %d / MISSED %d / INVALID %d（共 %d 条）"
          % (caught, missed, invalid, len(MUTATIONS)))
    return 0 if (missed == 0 and invalid == 0 and not diff) else 1


if __name__ == "__main__":
    sys.exit(main())
