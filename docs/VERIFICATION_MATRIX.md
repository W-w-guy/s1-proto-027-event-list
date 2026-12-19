# 验证矩阵

本表由 `tools/build_matrix.py` 从 `python tools/verify.py` 的实跑 stdout 生成；注入与变异条目取自代码清单。

## 一、逐条 AC 的断言


### [交付物]

| 状态 | 断言 |
|---|---|
| PASS | 9 帧独立 HTML 全部在包内（逐帧点名，集合相等） 实测 9 个 ['f_auth.html', 'f_empty_date.html', 'f_end.html', 'f_loading_more.html', 'f_locked_v |
| PASS | 每帧都是真画板而非空壳（逐个 ≥4000 字节） 低于阈值 无 |
| PASS | index.html 真实现 ?frame= 与画板下拉 index.html 11531 字节 ｜ location.search=True ｜ 下拉=True |

### [AC1]

| 状态 | 断言 |
|---|---|
| PASS | 样例活动恰为 16 场（不多不少，逐个点名编号唯一） 实测 16 场，编号去重后 16 个 |
| PASS | 5 种类型逐个至少有 1 场（逐类型点名计数） 逐类型计数 [('公开活动', 4), ('会员专享', 3), ('闭门会', 3), ('创始人播客录制', 3), ('线上直播', 3)] |
| PASS | 5 种状态角标逐个至少有 1 场（逐状态点名计数） 逐状态计数 [('报名中', 6), ('即将满员', 3), ('已满可候补', 2), ('已结束', 2), ('回顾', 3)] |
| PASS | 路径②-渲染 DOM 里出现的类型集合 == 5 种期望集合 DOM 里 5 种 ['会员专享', '公开活动', '创始人播客录制', '线上直播', '闭门会'] |
| PASS | 路径②-渲染 DOM 里出现的状态集合 == 5 种期望集合 DOM 里 5 种 ['即将满员', '回顾', '已满可候补', '已结束', '报名中'] |
| PASS | 对照表 docs/coverage.csv 存在且逐行 16 条（表头之外） 实测 16 行（期望 16） |
| PASS | 对照表列名与工单点名的 10 个字段逐字一致 表头实测 ['编号', '标题', '类型', '状态角标', '日期', '时间', '地点简称', '剩余名额', '候补人数', '封面高度'] |
| PASS | 日期条恰为 14 天（从今天起 14 天，逐个点名偏移 0..13） 实测 14 个，偏移 [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]（期望 0..13） |
| PASS | 日期条含「全部日期」选项（工单原文点名的第二项） 含 data-date=all: True |
| PASS | 上拉加载每页恰为 10 条（不读常量，硬编码 10） PAGE_SIZE=10（须 10） |
| PASS | 加载更多帧里「每页 N 条」文案与实际常量一致 main 帧含「每页 10 条」=True |
| PASS | 5 种状态角标逐个与 CSS class 绑定正确（5 种齐全 + 无一错误组合） 要求 [('报名中', 's1'), ('即将满员', 's2'), ('已满可候补', 's3'), ('已结束', 's4'), ('回顾', 's5' |
| PASS | 状态常量表与 CSS class 映射一一对应（常量没被用等于没定义） STATUSES=['报名中', '即将满员', '已满可候补', '已结束', '回顾'] |
| PASS | 对照表 16 行的编号/类型/状态逐行与样例表一致（不只看行数） 逐行比对不一致 无 |
| PASS | 反证-去掉全部闭门会后覆盖检测必须判红（不是恒通过） 构造后剩 4 种（须 <5） |

### [AC2]

| 状态 | 断言 |
|---|---|
| PASS | 访客帧里应锁的卡片逐个都带锁形角标（会员专享 + 闭门会，逐个点名） 应锁 4 张 ['EVT-DEMO-002', 'EVT-DEMO-004', 'EVT-DEMO-007', 'EVT-DEMO-008'] ｜ 实际带锁 4 张 [' |
| PASS | 访客帧里不该锁的卡片逐张都没有锁形角标（反向对照，防一刀切全加锁） 不该锁 7 张 ｜ 误加锁 无 |
| PASS | 锁形角标的跳转目标指向认证页且该页真存在 含 f_auth.html=True ｜ 认证页存在=True |
| PASS | 会员视角（main 帧）不得出现任何锁形角标（同一条规则的另一侧） main 帧带锁角标 0 个（须 0） |
| PASS | 需锁的卡片整卡链到认证页、无需锁的卡片链到详情页（逐卡比对 11 张 href）且无嵌套 <a> 逐卡 href 11 张 ｜ 错位 无 ｜ 嵌套 <a class="lock"> 0 个 ｜ 封面示意层 pointer-events:no |
| PASS | 录屏文件在包内（mp4 与 gif 逐个点名、是真文件不是空壳） mp4=178997 字节 ftyp=True ｜ gif=1159708 字节 GIF8=True ｜ 步骤记录 step 文件=1413 字节 |
| PASS | 录屏时长 ≥5 秒、GIF 帧数 ≥20、画面为 430 宽竖屏（不是一张静态图充数） mp4 时长 9.00 秒 ｜ gif 帧数 72 ｜ mp4 分辨率 430x900 |
| PASS | 录屏逐步记录与流程一致（访客列表 → 锁形角标 → 真实点击 → 认证页） url f_locked_visitor.html → f_auth.html ｜ auth_marker=True ｜ 步骤 4 步 ｜ 点击目标 EVT-DEM |

### [AC3]

| 状态 | 断言 |
|---|---|
| PASS | 主列表（main）里已结束/回顾的卡片数必须为 0（逐个 status 检查） 主列表 11 张卡 ｜ 状态分布 {'即将满员': 3, '已满可候补': 2, '报名中': 6} ｜ 命中已结束类 无 |
| PASS | 往期回顾（past）里每张都必须是已结束/回顾（逐张检查） 往期 5 张卡 ｜ 状态分布 {'回顾': 3, '已结束': 2} |
| PASS | 两帧的活动集合两两不相交且并集等于 16 场（不是各显示一部分就算过） 交集 无 ｜ 并集 16 场（须 0 / 16） |
| PASS | 往期卡片带「回顾图集」入口（逐张点名，不是只给第一张） 带图集入口 3 张 ｜ 状态为回顾的 3 张 |
| PASS | 已结束类型的判据函数：已结束与回顾都算已结束（两值都覆盖） 已结束→True 回顾→True 报名中→False（须 True/True/False） |

### [AC4]

| 状态 | 断言 |
|---|---|
| PASS | empty_date 帧存在、data-state=empty_date、文案含「这天还没有活动」、按钮为「查看其他日期」 帧 7630 字节 ｜ state=True ｜ 文案=True ｜ 按钮=True |
| PASS | no_result 帧存在、data-state=no_result、文案含「没有符合条件的活动」、按钮为「清空筛选」 帧 7625 字节 ｜ state=True ｜ 文案=True ｜ 按钮=True |
| PASS | network_error 帧存在、data-state=network_error、文案含「网络异常」、按钮为「重试」 帧 7657 字节 ｜ state=True ｜ 文案=True ｜ 按钮=True |
| PASS | 3 帧两两互不相同（不能一帧充当三帧） 3 帧正文去重后 3 份（须为 3） |
| PASS | 3 种状态帧张数恰为 3（不多不少，逐个点名在包内） 点名 ['empty_date', 'no_result', 'network_error'] |

### [交付物]

| 状态 | 断言 |
|---|---|
| PASS | 7 张截图逐个点名且无多余旧图 实测 7 张 ['01_main.png', '02_locked_visitor.png', '03_auth.png', '04_past.png', '05_empty_date.png', '06_n |
| PASS | 每张截图都是真图而非空壳（逐个 ≥6000 字节） 低于阈值 无 |
| PASS | 录屏脚本 tools/record.py 在包内且 ≥3000 字节（录屏可复现，不只给成品视频） tools/record.py 字节=7752 ｜ 录屏 mp4=178997 字节 gif=1159708 字节 |
| PASS | 交互说明 docs/INTERACTION.md 存在且列出全部交互点 字节=3952 |

## 二、交付物存在性

9 帧 HTML 逐帧点名 + 每帧 ≥4000 字节（防空壳）+ index.html 的 ?frame= 与下拉 + 7 张截图逐张点名且 ≥6000 字节。

## 三、缺陷注入（19 处）

| 编号 | 目标文件 | 注入 |
|---|---|---|
| I01 | `docs/frames/f_main.html` | 删除文件 |
| I02 | `docs/frames/f_locked_visitor.html` | 删除文件 |
| I03 | `docs/frames/f_past.html` | 删除文件 |
| I04 | `docs/frames/f_auth.html` | 删除文件 |
| I05 | `docs/frames/f_network_error.html` | 截断到 400 字节 |
| I06 | `docs/coverage.csv` | `EVT-DEMO-010,示例公开活动：人才招聘趋势会` → `EVT-DEMO-910,示例公开活动：人才招聘趋势会` |
| I07 | `docs/frames/f_locked_visitor.html` | `data-lock="EVT-DEMO-002"` → `data-lock-x="EVT-DEMO-002"` |
| I08 | `docs/frames/f_main.html` | `<span class="st s1">报名中</span>` → `<span class="st s4">报名中</span>` |
| I09 | `docs/frames/f_past.html` | `data-review="EVT-DEMO-009"` → `data-review-x="EVT-DEMO-009"` |
| I10 | `docs/frames/f_empty_date.html` | `data-state="empty_date"` → `data-state="empty"` |
| I11 | `docs/shots/02_locked_visitor.png` | 删除文件 |
| I12 | `docs/shots/03_auth.png` | 截断到 300 字节 |
| I13 | `docs/INTERACTION.md` | 截断到 300 字节 |
| I14 | `docs/frames/f_no_result.html` | `data-action="清空筛选"` → `data-action="确定"` |
| I15 | `docs/recordings/ac2_lock_to_auth.mp4` | 删除文件 |
| I16 | `docs/recordings/ac2_lock_to_auth.gif` | 删除文件 |
| I17 | `docs/recordings/ac2_steps.json` | `"url_after": "f_auth.html"` → `"url_after": "f_locked_visitor.html"` |
| I18 | `docs/frames/f_locked_visitor.html` | `font-size:11px;pointer-events:none}` → `font-size:11px}` |
| I19 | `docs/frames/f_locked_visitor.html` | `<span class="lock" data-lock="EVT-DE` → `<a class="lock" href="f_auth.html" d`；`>🔒 需认证</span>` → `>🔒 需认证</a>` |

## 四、口径变异（14 处）

变异改**口径代码**（改完先重跑 gen 让 10 帧产物跟上）；注入改**已生成的 HTML 与截图**（绝不 regen）。

| 编号 | 目标文件 | 改法 |
|---|---|---|
| M01 | `pkg/engine.py` | `    ("EVT-DEMO-016", "示例线上直播：年终复盘工作坊` → `    # 变异：删掉第 16 场，只剩 15 场` |
| M02 | `pkg/engine.py` | `LOCKED_TYPES = ["会员专享", "闭门会"]` → `LOCKED_TYPES = ["会员专享"]` |
| M03 | `pkg/engine.py` | `LOCKED_TYPES = ["会员专享", "闭门会"]` → `LOCKED_TYPES = ["会员专享", "闭门会", "公开活动` |
| M04 | `pkg/engine.py` | `    return ev[3] in ("已结束", "回顾")` → `    return ev[3] in ("已结束",)` |
| M05 | `pkg/engine.py` | `    return ev[3] in ("已结束", "回顾")` → `    return False` |
| M06 | `pkg/engine.py` | `    return bool(is_visitor) and ev[2` → `    return ev[2] in LOCKED_TYPES` |
| M07 | `pkg/engine.py` | `DATE_BAR_DAYS = 14` → `DATE_BAR_DAYS = 7` |
| M08 | `pkg/engine.py` | `PAGE_SIZE = 10                # 上拉加载` → `PAGE_SIZE = 20                # 上拉加载` |
| M09 | `pkg/engine.py` | `STATUSES = ["报名中", "即将满员", "已满可候补", ` → `STATUSES = ["报名中", "即将满员", "已满可候补", ` |
| M10 | `pkg/page.py` | `<span class="tag">候补 %d 人</span>` → `<span class="tag">候补</span>` |
| M11 | `pkg/page.py` | `data-state="empty_date"` → `data-stat="empty_date"` |
| M12 | `pkg/engine.py` | `LOCKED_TYPES = ["会员专享", "闭门会"]` → `LOCKED_TYPES = []` |
| M13 | `pkg/page.py` | `color:#9ca3af;font-size:11px;pointer` → `color:#9ca3af;font-size:11px}` |
| M14 | `pkg/page.py` | `    href = E.AUTH_PAGE if locked els` → `    href = "f_detail.html?eid=%s" % ` |

## 五、阈值与处置

- 通过线：verify 100% PASS 且 0 SKIP；mutate 全抓、MISSED 0、INVALID 0；inject 全抓；PII hits=0。
- 任一 MISSED：先问「数据里有没有能走到该分支的输入」，再怀疑断言；补定向用例后重跑。
- 变异与注入全程比对交付树 sha256，差异必须为 0（防变异残留进包）。
- 跨平台：Windows 与 Ubuntu 各跑一遍，日志在 `report/`。
