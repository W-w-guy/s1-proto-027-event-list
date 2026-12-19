# -*- coding: utf-8 -*-
"""注入：往**已生成的交付物**注入缺陷（绝不 regen，否则注入被覆盖）。"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

IGNORE = shutil.ignore_patterns("__pycache__", "*.zip", "report", ".pytest_cache", ".git")

INJECTIONS = [
    ("I01", "docs/frames/f_main.html", "", "__DEL__"),
    ("I02", "docs/frames/f_locked_visitor.html", "", "__DEL__"),
    ("I03", "docs/frames/f_past.html", "", "__DEL__"),
    ("I04", "docs/frames/f_auth.html", "", "__DEL__"),
    ("I05", "docs/frames/f_network_error.html", "", "__TRUNC__:400"),
    ("I06", "docs/coverage.csv", 'EVT-DEMO-010,示例公开活动：人才招聘趋势会', 'EVT-DEMO-910,示例公开活动：人才招聘趋势会'),
    ("I07", "docs/frames/f_locked_visitor.html", 'data-lock="EVT-DEMO-002"', 'data-lock-x="EVT-DEMO-002"'),
    ("I08", "docs/frames/f_main.html", '<span class="st s1">报名中</span>', '<span class="st s4">报名中</span>'),
    ("I09", "docs/frames/f_past.html", 'data-review="EVT-DEMO-009"', 'data-review-x="EVT-DEMO-009"'),
    ("I10", "docs/frames/f_empty_date.html", 'data-state="empty_date"', 'data-state="empty"'),
    ("I11", "docs/shots/02_locked_visitor.png", "", "__DEL__"),
    ("I12", "docs/shots/03_auth.png", "", "__TRUNC__:300"),
    ("I13", "docs/INTERACTION.md", "", "__TRUNC__:300"),
    ("I14", "docs/frames/f_no_result.html", 'data-action="清空筛选"', 'data-action="确定"'),
    # I15~I17：AC2 录屏相关的反向注入（返工 #2543 新增，证明确实是「有录屏才过」）
    ("I15", "docs/recordings/ac2_lock_to_auth.mp4", "", "__DEL__"),
    ("I16", "docs/recordings/ac2_lock_to_auth.gif", "", "__DEL__"),
    ("I17", "docs/recordings/ac2_steps.json", '"url_after": "f_auth.html"', '"url_after": "f_locked_visitor.html"'),
    # I18：把封面示意层重新盖到角标上（v1 的真实缺陷：.lbl 无 pointer-events:none）
    ("I18", "docs/frames/f_locked_visitor.html", "font-size:11px;pointer-events:none}", "font-size:11px}"),
    ("I19", "docs/frames/f_locked_visitor.html",
     [('<span class="lock" data-lock="EVT-DEMO-002">', '<a class="lock" href="f_auth.html" data-lock="EVT-DEMO-002">'),
      ('>🔒 需认证</span>', '>🔒 需认证</a>')], None),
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
    r = subprocess.run([sys.executable, os.path.join("tools", "verify.py")], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = (r.stdout or "").strip().splitlines()
    return r.returncode, [l for l in lines if l.startswith("[FAIL]")], (lines[-1] if lines else "")


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    before = _sh(root)
    tmp = tempfile.mkdtemp(prefix="inj_")
    base = os.path.join(tmp, "base")
    shutil.copytree(root, base, ignore=IGNORE)
    rc, fails, tail = _run(base)
    print("[%s] 原件必须全绿：%s" % ("OK" if rc == 0 else "FAIL", tail))
    if rc != 0:
        print("  失败示例 %s" % fails[:2])
        return 1
    caught = missed = invalid = 0
    for iid, rel, old, new in INJECTIONS:
        d = tempfile.mkdtemp(prefix="i1_")
        cand = os.path.join(d, "c")
        shutil.copytree(root, cand, ignore=IGNORE)
        fp = os.path.join(cand, rel.replace("/", os.sep))
        changed = False
        if old == "" and new == "__DEL__":
            if os.path.exists(fp):
                os.remove(fp)
                changed = True
        elif old == "" and new.startswith("__TRUNC__:"):
            n = int(new.split(":")[1])
            if os.path.exists(fp):
                raw = open(fp, "rb").read()[:n]
                open(fp, "wb").write(raw)
                changed = len(raw) == n
        elif os.path.exists(fp) and isinstance(old, (list, tuple)):
            src = open(fp, encoding="utf-8").read()
            cur = src
            for o, nw in old:
                if o in cur:
                    cur = cur.replace(o, nw, 1)
            if cur != src:
                open(fp, "w", encoding="utf-8", newline=chr(10)).write(cur)
            changed = open(fp, encoding="utf-8").read() != src
        elif os.path.exists(fp):
            src = open(fp, encoding="utf-8").read()
            if old in src:
                open(fp, "w", encoding="utf-8", newline=chr(10)).write(src.replace(old, new, 1))
                changed = open(fp, encoding="utf-8").read() != src
        if not changed:
            print("[INVALID] %s 注入没生效：%s" % (iid, rel))
            invalid += 1
            continue
        rc2, fails2, tail2 = _run(cand)
        if rc2 != 0 and fails2:
            print("[CAUGHT] %s %s -> 测试正确地变红了：%s" % (iid, rel, fails2[0][:105]))
            caught += 1
        elif rc2 != 0:
            print("[WEAK] %s 非零退出但无用例级 FAIL：%s" % (iid, tail2))
            missed += 1
        else:
            print("[MISSED] %s 注入后仍全绿：%s" % (iid, tail2))
            missed += 1
    after = _sh(root)
    diff = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
    print("[%s] 交付树只读校验 差异=%d %s" % ("OK" if not diff else "FAIL", len(diff), diff[:5]))
    print("INJECT SUMMARY  抓到 %d/%d，未抓 %d，失效 %d" % (caught, len(INJECTIONS), missed, invalid))
    return 0 if (missed == 0 and invalid == 0 and not diff) else 1


if __name__ == "__main__":
    sys.exit(main())
