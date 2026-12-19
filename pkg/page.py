# -*- coding: utf-8 -*-
"""服务端渲染各帧（内容全进 DOM，JS 只做跳转与显隐）。

★ 每帧一个独立 HTML 落在 docs/frames/，index.html 用 ?frame= 真跳转。
★ 双列瀑布流用 CSS columns 实现，封面高度取自 engine 的像素值（高度不等是工单要求）。
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine as E

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f5f6f8;color:#1f2937;
font:13px/1.55 -apple-system,"Segoe UI","Noto Sans CJK SC",sans-serif}
.wrap{max-width:430px;margin:0 auto;background:#fff;min-height:900px;padding-bottom:28px}
.top{position:sticky;top:0;background:#fff;border-bottom:1px solid #e5e7eb;padding:10px 12px;z-index:5}
h1{font-size:16px;margin:0 0 2px}.sub{color:#6b7280;font-size:11px}
.dates{display:flex;gap:6px;overflow-x:auto;padding:8px 0 2px}
.dates a{flex:0 0 auto;border:1px solid #d1d5db;border-radius:16px;padding:4px 11px;
font-size:12px;color:#374151;text-decoration:none;white-space:nowrap}
.dates a.on{background:#2563eb;border-color:#2563eb;color:#fff}
.dates a.all{border-style:dashed}
.types{display:flex;gap:6px;overflow-x:auto;padding:6px 0 2px}
.types a{flex:0 0 auto;background:#f3f4f6;border-radius:6px;padding:3px 9px;font-size:12px;
color:#4b5563;text-decoration:none;white-space:nowrap}
.types a.on{background:#dbeafe;color:#1d4ed8;font-weight:600}
.mine{display:flex;justify-content:space-between;align-items:center;background:#eff6ff;
border:1px solid #bfdbfe;border-radius:8px;padding:7px 10px;margin:8px 12px}
.mine a{color:#1d4ed8;font-size:12px;text-decoration:none;font-weight:600}
.feed{column-count:2;column-gap:9px;padding:9px 12px}
.card{break-inside:avoid;margin:0 0 9px;border:1px solid #e5e7eb;border-radius:10px;overflow:hidden;
background:#fff;display:block;text-decoration:none;color:inherit}
.cv{background:#e5e7eb;position:relative}
.cv .lbl{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
color:#9ca3af;font-size:11px;pointer-events:none}
.bd{padding:7px 8px}
.ti{font-size:12.5px;font-weight:600;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;
-webkit-box-orient:vertical;overflow:hidden;height:35px}
.mt{color:#6b7280;font-size:11px;margin-top:3px}
.st{display:inline-block;border-radius:999px;padding:1px 7px;font-size:10.5px;margin-top:4px}
.st.s1{background:#dcfce7;color:#15803d}.st.s2{background:#fef3c7;color:#b45309}
.st.s3{background:#ffedd5;color:#c2410c}.st.s4{background:#e5e7eb;color:#4b5563}
.st.s5{background:#ede9fe;color:#6d28d9}
.lock{position:absolute;top:6px;right:6px;background:rgba(17,24,39,.72);
color:#fff;border-radius:999px;padding:2px 7px;font-size:10.5px;text-decoration:none}
.review{position:absolute;left:6px;bottom:6px;background:rgba(109,40,217,.85);color:#fff;
border-radius:4px;padding:1px 6px;font-size:10.5px}
.state{padding:44px 22px;text-align:center}
.scode{color:#dc2626;font-weight:600;font-size:12px}
.et{font-size:14px;font-weight:600;margin:6px 0 4px}
.btn{display:inline-block;background:#2563eb;color:#fff;border:0;border-radius:8px;
padding:7px 15px;font-size:12px;text-decoration:none;margin-top:10px}
.hint{color:#6b7280;font-size:11.5px;margin-top:8px}
.sk{border:1px solid #e5e7eb;border-radius:10px;padding:8px;margin:0 0 9px;break-inside:avoid}
.sk i{display:block;background:#eef1f4;border-radius:4px;margin-bottom:5px}
.prog{text-align:center;color:#6b7280;font-size:11.5px;padding:10px}
.tag{display:inline-block;background:#eef2ff;color:#4338ca;border-radius:4px;padding:1px 6px;
font-size:10.5px;margin-left:4px}
"""

STATUS_CLS = {"报名中": "s1", "即将满员": "s2", "已满可候补": "s3", "已结束": "s4", "回顾": "s5"}


def _head(frame, title):
    return ['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            "<title>%s</title>" % title, "<style>%s</style></head>" % CSS,
            '<body data-cur-frame="%s">' % frame, '<div class="wrap">']


def _nav(cur):
    L = ['<div style="padding:8px 12px 0"><span class="sub">画板索引 </span>',
         '<select id="frameJump">']
    for f in E.FRAMES + ["auth"]:
        L.append('<option value="%s"%s>%s</option>' % (f, " selected" if f == cur else "", f))
    L += ["</select></div>"]
    return "\n".join(L)


def _card(ev, is_visitor, with_lock=True):
    eid, title, typ, st, off, tm, place, seats, wait, h = ev
    cls = STATUS_CLS[st]
    extra = ""
    if st == "已满可候补":
        extra = '<span class="tag">候补 %d 人</span>' % wait
    elif st in ("报名中", "即将满员"):
        extra = '<span class="tag">余 %d</span>' % seats
    # 访客视角下会员专享 / 闭门会：整张卡片就是一个指向认证页的链接，锁形角标是
    # 卡片内的 <span data-lock>（不再嵌套 <a>——嵌套锚点会被 HTML 解析器拆开，卡片
    # 内容会掉到链接外面，角标也会被封面示意层挡住，真实鼠标点不到）。
    locked = bool(with_lock and E.lock_required(ev, is_visitor))
    lock = ('<span class="lock" data-lock="%s">🔒 需认证</span>' % eid) if locked else ""
    rev = ""
    if st == "回顾":
        rev = '<span class="review" data-review="%s">回顾图集</span>' % eid
    href = E.AUTH_PAGE if locked else ("f_detail.html?eid=%s" % eid)
    return ('<a class="card" href="%s" data-eid="%s" data-type="%s" data-status="%s">'
            '<div class="cv" style="height:%dpx">%s%s%s'
            '<div class="lbl">封面示意</div></div>'
            '<div class="bd"><div class="ti">%s</div>'
            '<div class="mt">%s %s ｜ %s</div>'
            '<div><span class="st %s">%s</span>%s</div></div></a>'
            % (href, eid, typ, st, h, lock, rev, "", title, tm, place, typ, cls, st, extra))


def _top(active_type="全部类型", active_date=None, is_visitor=False):
    L = ['<div class="top">']
    L.append('<h1>活动列表</h1><div class="sub">pages/event/list ｜ 双列瀑布流 ｜ 示例数据（全部虚构）</div>')
    L.append('<div class="dates" id="dateBar">')
    L.append('<a href="#" class="all%s" data-date="all">全部日期</a>'
             % (" on" if active_date is None else ""))
    for label, i in E.date_bar():
        L.append('<a href="#" data-date="%d"%s>%s</a>'
                 % (i, " on" if active_date == i else "", label))
    L.append("</div>")
    L.append('<div class="types" id="typeBar">')
    L.append('<a href="#" data-type="全部类型"%s>全部类型</a>'
             % (" on" if active_type == "全部类型" else ""))
    for t in E.TYPES:
        L.append('<a href="#" data-type="%s"%s>%s</a>'
                 % (t, " on" if t == active_type else "", t))
    L.append("</div>")
    if is_visitor:
        L.append('<div class="sub" id="visitorBadge" data-visitor="1">'
                 '访客视角：会员专享与闭门会显示锁形角标</div>')
    L.append("</div>")
    L.append('<div class="mine" id="myEntry" data-entry="my"><span>我报名的</span>'
             '<a href="f_my.html">查看 3 场 →</a></div>')
    return "\n".join(L)


def _tabs(active="upcoming"):
    up = "on" if active == "upcoming" else ""
    pa = "on" if active == "past" else ""
    return ('<div class="types" style="padding:8px 12px 0" id="tabs">'
            '<a href="f_main.html" data-tab="upcoming" class="%s">即将开始</a>'
            '<a href="f_past.html" data-tab="past" class="%s">往期回顾</a></div>' % (up, pa))


def render(frame):
    is_visitor = frame == "locked_visitor"
    L = _head(frame, "活动列表原型 · " + frame)
    L.append(_nav(frame))

    if frame == "main":
        L.append(_top())
        L.append(_tabs("upcoming"))
        L.append('<div class="feed" id="feed">')
        for ev in E.default_list():
            L.append(_card(ev, False))
        L.append("</div>")
        L.append('<div class="prog" id="loadMore" data-load-more="1">'
                 '上拉加载更多（每页 %d 条）</div>' % E.PAGE_SIZE)
    elif frame == "locked_visitor":
        L.append(_top(is_visitor=True))
        L.append(_tabs("upcoming"))
        L.append('<div class="feed" id="feed">')
        for ev in E.default_list():
            L.append(_card(ev, True))
        L.append("</div>")
        L.append('<div class="prog" id="loadMore">上拉加载更多（每页 %d 条）</div>' % E.PAGE_SIZE)
    elif frame == "past":
        L.append(_top())
        L.append(_tabs("past"))
        L.append('<div class="feed" id="feed">')
        for ev in E.past_list():
            L.append(_card(ev, False))
        L.append("</div>")
        L.append('<div class="prog" id="endHint" data-end="1">已经到底了（共 %d 场往期活动）</div>'
                 % len(E.past_list()))
    elif frame == "empty_date":
        L.append(_top(active_date=2))
        L.append(_tabs("upcoming"))
        L.append('<div class="state" id="stateEmptyDate" data-state="empty_date">'
                 '<div class="et">这天还没有活动</div>'
                 '<div class="hint">建议查看其他日期，或切换到「全部日期」看看。</div>'
                 '<a class="btn" href="f_main.html" data-action="查看其他日期">查看其他日期</a></div>')
    elif frame == "no_result":
        L.append(_top(active_type="闭门会"))
        L.append(_tabs("upcoming"))
        L.append('<div class="state" id="stateNoResult" data-state="no_result">'
                 '<div class="et">没有符合条件的活动</div>'
                 '<div class="hint">当前筛选：闭门会（该类型暂无即将开始的活动）。</div>'
                 '<a class="btn" href="f_main.html" data-action="清空筛选">清空筛选</a></div>')
    elif frame == "network_error":
        L.append(_top())
        L.append(_tabs("upcoming"))
        L.append('<div class="state" id="stateNetworkError" data-state="network_error">'
                 '<div class="scode">E-NET-000</div>'
                 '<div class="et">网络异常，加载失败</div>'
                 '<div class="hint">请检查网络后重试。</div>'
                 '<a class="btn" href="f_main.html" data-action="重试">重试</a></div>')
    elif frame == "loading_more":
        L.append(_top())
        L.append(_tabs("upcoming"))
        L.append('<div class="feed" id="feed">')
        for ev in E.default_list()[:6]:
            L.append(_card(ev, False))
        L.append("</div>")
        L.append('<div class="feed" id="skeleton" data-skeleton="1">')
        for i in range(4):
            L.append('<div class="sk"><i style="height:%dpx"></i><i style="height:12px"></i>'
                     '<i style="height:12px;width:60%%"></i></div>' % (150 + (i % 2) * 40))
        L.append("</div>")
        L.append('<div class="prog" id="loadingText" data-loading="1">加载更多中…</div>')
    elif frame == "end":
        L.append(_top())
        L.append(_tabs("upcoming"))
        L.append('<div class="feed" id="feed">')
        for ev in E.default_list():
            L.append(_card(ev, False))
        L.append("</div>")
        L.append('<div class="prog" id="endHint" data-end="1">已经到底了（共 %d 场即将开始的活动）</div>'
                 % len(E.default_list()))
    elif frame == "auth":
        L.append('<div class="top"><h1>需要认证</h1>'
                 '<div class="sub">auth ｜ 会员专享与闭门会需完成企业认证后报名</div></div>')
        L.append('<div class="state" id="authPage" data-auth="1">'
                 '<div class="et">该活动仅对认证会员开放</div>'
                 '<div class="hint">完成企业认证后即可查看详情并报名。</div>'
                 '<a class="btn" href="f_locked_visitor.html" data-action="去认证">去认证</a>'
                 '<div class="hint"><a href="f_locked_visitor.html" data-action="返回">返回活动列表</a></div>'
                 '</div>')

    L.append("</div>")  # wrap

    js = """
function fb(){ return /\\/frames\\//.test(location.pathname) ? '' : 'frames/'; }
function goFrame(f){
  if(!f || !/^[a-z0-9_]+$/.test(f)) return;
  location.href = fb() + 'f_' + f + '.html';
}
(function(){
  var m = /[?&]frame=([a-z0-9_]+)/i.exec(location.search || '');
  if(m){ location.replace(fb() + 'f_' + m[1].toLowerCase() + '.html'); }
})();
var fj = document.getElementById('frameJump');
if(fj){ fj.addEventListener('change', function(){ goFrame(fj.value); }); }

// 日期条与类型筛选：真改动 data 锚点（预检读得到，js 也能验证确实变了）
document.querySelectorAll('#dateBar a').forEach(function(a){
  a.addEventListener('click', function(e){
    e.preventDefault();
    document.querySelectorAll('#dateBar a').forEach(function(x){ x.classList.remove('on'); });
    a.classList.add('on');
    document.body.setAttribute('data-date', a.getAttribute('data-date'));
  });
});
document.querySelectorAll('#typeBar a').forEach(function(a){
  a.addEventListener('click', function(e){
    e.preventDefault();
    document.querySelectorAll('#typeBar a').forEach(function(x){ x.classList.remove('on'); });
    a.classList.add('on');
    var t = a.getAttribute('data-type');
    document.body.setAttribute('data-type', t);
    var vis = 0;
    document.querySelectorAll('#feed .card').forEach(function(c){
      var ok = (t === '全部类型') || (c.getAttribute('data-type') === t);
      c.style.display = ok ? '' : 'none';
      if(ok) vis++;
    });
    document.body.setAttribute('data-visible', String(vis));
  });
});
// 长按卡片 → 分享给同事
document.querySelectorAll('#feed .card').forEach(function(c){
  var t = null;
  c.addEventListener('pointerdown', function(){
    t = setTimeout(function(){
      document.body.setAttribute('data-share', c.getAttribute('data-eid'));
      var m = document.getElementById('shareMenu');
      if(!m){
        m = document.createElement('div');
        m.id = 'shareMenu'; m.className = 'state';
        m.setAttribute('data-share-menu','1');
        m.textContent = '分享给同事';
        document.querySelector('.wrap').appendChild(m);
      }
    }, 600);
  });
  ['pointerup','pointerleave','pointercancel'].forEach(function(ev){
    c.addEventListener(ev, function(){ if(t){ clearTimeout(t); t = null; } });
  });
});
"""
    L.append("<script>%s</script>" % js)
    L.append("</body></html>")
    return "\n".join(L)


def write_all(root):
    fd = os.path.join(root, "docs", "frames")
    os.makedirs(fd, exist_ok=True)
    n = 0
    for f in E.FRAMES + ["auth"]:
        with open(os.path.join(fd, "f_%s.html" % f), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render(f))
        n += 1
    with open(os.path.join(root, "docs", "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render("main"))
    return n + 1
