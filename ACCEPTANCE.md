# 验收证据（ACCEPTANCE）

本文件由 `tools/build_docs.py` 从 `python tools/verify.py` 的真实输出生成，每条 AC 的「实际输出原文」逐字摘取。

```
SUMMARY 42/42 PASS
```

## 逐条证据

### AC1 原文：样例 16 场活动覆盖 5 种类型与 5 种状态角标，并附对照表

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-027-event-list && python tools/verify.py 2>&1 | grep "\[AC1\]"
```

实际输出原文：

[PASS] [AC1] 样例活动恰为 16 场（不多不少，逐个点名编号唯一） 实测 16 场，编号去重后 16 个
[PASS] [AC1] 5 种类型逐个至少有 1 场（逐类型点名计数） 逐类型计数 [('公开活动', 4), ('会员专享', 3), ('闭门会', 3), ('创始人播客录制', 3), ('线上直播', 3)]
[PASS] [AC1] 5 种状态角标逐个至少有 1 场（逐状态点名计数） 逐状态计数 [('报名中', 6), ('即将满员', 3), ('已满可候补', 2), ('已结束', 2), ('回顾', 3)]
[PASS] [AC1] 5 种状态角标逐个与 CSS class 绑定正确（5 种齐全 + 无一错误组合） 要求 [('报名中', 's1'), ('即将满员', 's2'), ('已满可候补', 's3'), ('已结束', 's4'), ('回顾', 's5')] ｜ 实测 (class,状态) 对 [('s1', '报名中'), ('s2', '即将满员'), ('s3', '已满可候补'), ('s4', '已结束'), ('s5', '回顾')] ｜ 错误组合 无
[PASS] [AC1] 对照表 16 行的编号/类型/状态逐行与样例表一致（不只看行数） 逐行比对不一致 无

### AC2 原文：访客视角下会员专享与闭门会卡片显示锁形角标，点击跳转认证页（附录屏）

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-027-event-list && python tools/verify.py --require-browser 2>&1 | grep -E "\[AC2"
```

实际输出原文：

[PASS] [AC2] 访客帧里应锁的卡片逐个都带锁形角标（会员专享 + 闭门会，逐个点名） 应锁 4 张 ['EVT-DEMO-002', 'EVT-DEMO-004', 'EVT-DEMO-007', 'EVT-DEMO-008'] ｜ 实际带锁 4 张 ['EVT-DEMO-002', 'EVT-DEMO-004', 'EVT-DEMO-007', 'EVT-DEMO-008']
[PASS] [AC2] 访客帧里不该锁的卡片逐张都没有锁形角标（反向对照，防一刀切全加锁） 不该锁 7 张 ｜ 误加锁 无
[PASS] [AC2-浏览器] 点锁形角标后 URL 真变成认证页，且认证页有 data-auth 锚点 点击前 f_locked_visitor.html → 点击后 f_auth.html ｜ 认证页锚点=True（锁角标 4 个）
[PASS] [AC2-浏览器] 真实鼠标点击前，角标中心的命中元素就是锁形角标本身（未被封面示意层盖住） elementFromPoint=(172,614) 命中 SPAN.lock ｜ 所在链接=f_auth.html
[PASS] [AC2] 需锁的卡片整卡链到认证页、无需锁的卡片链到详情页（逐卡比对 11 张 href）且无嵌套 <a> 逐卡 href 11 张 ｜ 错位 无 ｜ 嵌套 <a class="lock"> 0 个 ｜ 封面示意层 pointer-events:none=True
[PASS] [AC2] 录屏文件在包内（mp4 与 gif 逐个点名、是真文件不是空壳） mp4=178997 字节 ftyp=True ｜ gif=1159708 字节 GIF8=True ｜ 步骤记录 step 文件=1413 字节
[PASS] [AC2] 录屏时长 ≥5 秒、GIF 帧数 ≥20、画面为 430 宽竖屏（不是一张静态图充数） mp4 时长 9.00 秒 ｜ gif 帧数 72 ｜ mp4 分辨率 430x900
[PASS] [AC2] 录屏逐步记录与流程一致（访客列表 → 锁形角标 → 真实点击 → 认证页） url f_locked_visitor.html → f_auth.html ｜ auth_marker=True ｜ 步骤 4 步 ｜ 点击目标 EVT-DEMO-002 命中 SPAN.lock（链到 f_auth.html）｜ 锁角标 ['EVT-DEMO-002', 'EVT-DEMO-004', 'EVT-DEMO-007', 'EVT-DEMO-008'] ｜ 无锁卡片 7 张

### AC3 原文：已结束活动只出现在「往期回顾」标签页（截图对比）

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-027-event-list && python tools/verify.py 2>&1 | grep "\[AC3\]"
```

实际输出原文：

[PASS] [AC3] 主列表（main）里已结束/回顾的卡片数必须为 0（逐个 status 检查） 主列表 11 张卡 ｜ 状态分布 {'即将满员': 3, '已满可候补': 2, '报名中': 6} ｜ 命中已结束类 无
[PASS] [AC3] 往期回顾（past）里每张都必须是已结束/回顾（逐张检查） 往期 5 张卡 ｜ 状态分布 {'回顾': 3, '已结束': 2}
[PASS] [AC3] 两帧的活动集合两两不相交且并集等于 16 场（不是各显示一部分就算过） 交集 无 ｜ 并集 16 场（须 0 / 16）

### AC4 原文：所选日期无活动、筛选无结果、网络异常 3 种状态各有一帧画板

判定方式：见 `docs/VERIFICATION_MATRIX.md` 与 `pkg/checks.py`；每条 AC 都配了反向对照。

复核命令：

```
cd s1-proto-027-event-list && python tools/verify.py 2>&1 | grep "\[AC4\]"
```

实际输出原文：

[PASS] [AC4] empty_date 帧存在、data-state=empty_date、文案含「这天还没有活动」、按钮为「查看其他日期」 帧 7630 字节 ｜ state=True ｜ 文案=True ｜ 按钮=True
[PASS] [AC4] no_result 帧存在、data-state=no_result、文案含「没有符合条件的活动」、按钮为「清空筛选」 帧 7625 字节 ｜ state=True ｜ 文案=True ｜ 按钮=True
[PASS] [AC4] network_error 帧存在、data-state=network_error、文案含「网络异常」、按钮为「重试」 帧 7657 字节 ｜ state=True ｜ 文案=True ｜ 按钮=True
[PASS] [AC4] 3 帧两两互不相同（不能一帧充当三帧） 3 帧正文去重后 3 份（须为 3）
