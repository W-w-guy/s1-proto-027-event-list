# -*- coding: utf-8 -*-
"""一条命令跑完：gen → verify → pytest → mutate → inject → build_docs → make_zip
→ 解压到全新目录 → 校验和 → 重跑 gen 再校验。"""
import os
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from kitlib import pack as PK  # noqa: E402

ZIP = os.path.join(os.path.dirname(ROOT), os.path.basename(ROOT) + ".zip")
STEPS = [["tools/gen.py"], ["tools/verify.py"], ["-m", "pytest", "tests", "-q"],
         ["tools/mutate.py"], ["tools/inject.py"], ["tools/build_docs.py"], ["tools/make_zip.py"]]


def py(root, a):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable] + a, cwd=root, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    t = [l for l in (r.stdout or "").strip().splitlines() if l.strip()][-1:]
    return r.returncode, (t[0] if t else ""), (r.stdout or "") + (r.stderr or "")


def main():
    bad = []
    for st in STEPS:
        rc, tail, full = py(ROOT, st)
        print("[%s] %-22s %s" % (" OK " if rc == 0 else "FAIL", " ".join(st), tail[:110]))
        if rc != 0:
            bad.append(" ".join(st))
            print(full[-1000:])
    if bad:
        print("SELFCHECK FAIL：%s" % bad)
        return 1
    tmp = tempfile.mkdtemp(prefix="fresh_")
    zipfile.ZipFile(ZIP).extractall(tmp)
    n, b = PK.verify_sums(tmp)
    print("[%s] 解压后校验和 %d 条，不一致 %d 条" % (" OK " if not b else "FAIL", n, len(b)))
    rc2, _, _ = py(tmp, ["tools/gen.py"])
    n2, b2 = PK.verify_sums(tmp)
    print("[%s] 全新目录重跑 gen 后校验和 %d 条，不一致 %d 条（%s）"
          % (" OK " if rc2 == 0 and not b2 else "FAIL", n2, len(b2), ",".join(b2) or "无"))
    return (0 if not b else 1) or rc2 or (1 if b2 else 0)


if __name__ == "__main__":
    sys.exit(main())
