# 数据来源与可复核性

- 16 场活动全部虚构：编号 `EVT-DEMO-001~016`、标题一律以「示例」开头、地点为「3F 多功能厅 / 2F 贵宾室 / 1F 演播厅 / 5F 会议室 A/B / 线上」等场所描述，不含真实机构名。
- 数据由 `pkg/engine.py` 手写常量定义，`tools/gen.py` 生成 HTML 与 docs/coverage.csv；基准日固定 2026-03-02（周一），无随机数、无时间戳、不联网。
- 复现：`python tools/gen.py && sha256sum -c SHA256SUMS.txt`（重跑必须全 OK）。
- 日期条从固定基准日 2026-03-02 起算 14 天，产物可复现。
- PII 扫描：`python tools/pii_scan.py` → `scanned=39 hits=0`（判据 hits=0；文件数随产物增减，不作契约）。
