"""MOCK_LLM 模式下的内置站点模板。

作用：没有模型 key 时，整条链路（SSE、版本、回滚、预览、导出）依然可以完整演示。
模板用 __PRIMARY__ / __SOFT__ / __TITLE__ / __TAGLINE__ 占位，便于按用户指令换主题，
从而在 mock 模式下也能演示"增量修改 → 新版本"的真实 diff。
"""

LANDING = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<style>
:root{--primary:__PRIMARY__;--primary-soft:__SOFT__;--ink:#0f172a;--muted:#64748b;--line:#e6ebf2;--card:#fff;--bg:#f7f9fc}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--bg);line-height:1.65;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1060px;margin:0 auto;padding:0 22px}
header{position:sticky;top:0;z-index:9;background:rgba(255,255,255,.88);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.nav{display:flex;align-items:center;justify-content:space-between;height:64px}
.logo{display:flex;align-items:center;gap:9px;font-weight:800;font-size:17px;letter-spacing:.2px}
.logo i{width:11px;height:11px;border-radius:4px;background:var(--primary);display:block}
nav{display:flex;gap:26px;font-size:14px;color:var(--muted)}
nav a:hover{color:var(--primary)}
.hero{padding:72px 0 56px;display:grid;grid-template-columns:1.05fr .95fr;gap:48px;align-items:center}
.eyebrow{display:inline-block;font-size:12px;font-weight:700;letter-spacing:1px;color:var(--primary);
  background:var(--primary-soft);padding:6px 12px;border-radius:999px;margin-bottom:18px}
h1{font-size:44px;line-height:1.18;margin:0 0 18px;letter-spacing:-.5px}
h1 em{font-style:normal;color:var(--primary)}
.lede{font-size:16px;color:var(--muted);margin:0 0 28px;max-width:460px}
.cta{display:flex;gap:12px;flex-wrap:wrap}
.btn{border:0;cursor:pointer;font:inherit;font-weight:600;padding:13px 22px;border-radius:12px;transition:.16s}
.btn-primary{background:var(--primary);color:#fff}
.btn-primary:hover{filter:brightness(1.06);transform:translateY(-1px)}
.btn-ghost{background:#fff;color:var(--ink);border:1px solid var(--line)}
.btn-ghost:hover{border-color:var(--primary);color:var(--primary)}
.card-visual{background:#fff;border:1px solid var(--line);border-radius:22px;padding:26px;box-shadow:0 18px 50px -28px rgba(15,23,42,.35)}
.cup{height:132px;border-radius:16px;background:var(--primary-soft);display:flex;align-items:center;justify-content:center;font-size:52px}
.meter{margin-top:20px;display:flex;justify-content:space-between;font-size:13px;color:var(--muted)}
.bar{height:8px;border-radius:99px;background:#eef2f7;margin:8px 0 16px;overflow:hidden}
.bar span{display:block;height:100%;width:68%;background:var(--primary);border-radius:99px}
section.pad{padding:56px 0}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.feat{background:#fff;border:1px solid var(--line);border-radius:18px;padding:24px}
.feat .ico{font-size:24px;margin-bottom:12px}
.feat h3{margin:0 0 8px;font-size:16px}
.feat p{margin:0;color:var(--muted);font-size:14px}
h2.sec{font-size:28px;margin:0 0 8px;letter-spacing:-.3px}
p.sec-sub{margin:0 0 32px;color:var(--muted)}
.plans{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.plan{background:#fff;border:1px solid var(--line);border-radius:20px;padding:26px;position:relative;transition:.18s}
.plan:hover{transform:translateY(-3px);box-shadow:0 20px 40px -30px rgba(15,23,42,.5)}
.plan.hot{border:2px solid var(--primary)}
.badge{position:absolute;top:-12px;left:24px;background:var(--primary);color:#fff;font-size:11px;font-weight:700;
  padding:4px 10px;border-radius:999px}
.price{font-size:34px;font-weight:800;margin:10px 0 4px}
.price small{font-size:13px;font-weight:500;color:var(--muted)}
.plan ul{list-style:none;padding:0;margin:18px 0 22px;font-size:14px;color:#334155}
.plan li{padding:6px 0 6px 22px;position:relative}
.plan li:before{content:"✓";position:absolute;left:0;color:var(--primary);font-weight:700}
.plan .btn{width:100%}
.subscribe{background:#fff;border:1px solid var(--line);border-radius:24px;padding:32px;display:grid;
  grid-template-columns:1fr 1fr;gap:32px;align-items:center}
.form-row{display:flex;gap:10px;margin-top:16px;flex-wrap:wrap}
input,select{font:inherit;padding:12px 14px;border:1px solid var(--line);border-radius:11px;outline:none;background:#fbfcfe;flex:1;min-width:150px}
input:focus,select:focus{border-color:var(--primary);background:#fff}
.hint{font-size:12px;color:var(--muted);margin-top:10px}
.done{display:none;margin-top:14px;padding:12px 14px;border-radius:11px;background:var(--primary-soft);
  color:var(--primary);font-size:14px;font-weight:600}
footer{border-top:1px solid var(--line);padding:28px 0;color:var(--muted);font-size:13px;
  display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px}
@media(max-width:860px){
  .hero{grid-template-columns:1fr;padding:44px 0 32px;gap:28px}
  h1{font-size:32px}
  .grid,.plans,.subscribe{grid-template-columns:1fr}
  nav{display:none}
}
</style>
</head>
<body>
<header><div class="wrap nav">
  <div class="logo"><i></i>__TITLE__</div>
  <nav><a href="#features">特色</a><a href="#pricing">订阅方案</a><a href="#join">立即订阅</a></nav>
</div></header>

<main class="wrap">
  <section class="hero">
    <div>
      <span class="eyebrow">每日现烘 · 冷链直送</span>
      <h1>把一杯<em>刚烘好</em>的咖啡<br />送到你的清晨</h1>
      <p class="lede">__TAGLINE__</p>
      <div class="cta">
        <button class="btn btn-primary" onclick="document.getElementById('join').scrollIntoView({behavior:'smooth'})">开始订阅</button>
        <button class="btn btn-ghost" onclick="document.getElementById('pricing').scrollIntoView({behavior:'smooth'})">查看方案</button>
      </div>
    </div>
    <div class="card-visual">
      <div class="cup">☕</div>
      <div class="meter"><span>本周烘焙批次</span><span>68%</span></div>
      <div class="bar"><span></span></div>
      <div class="meter"><span>已预约用户</span><span id="cupCount">1,284 人</span></div>
      <button class="btn btn-ghost" style="width:100%;margin-top:18px" onclick="addOne()">我也来一杯</button>
    </div>
  </section>

  <section class="pad" id="features">
    <h2 class="sec">为什么选我们</h2>
    <p class="sec-sub">从产地到杯子，每一步都可追溯。</p>
    <div class="grid">
      <div class="feat"><div class="ico">🌱</div><h3>单一产地直采</h3><p>与 6 个庄园签订长期协议，豆子从采摘到你手上不超过 21 天。</p></div>
      <div class="feat"><div class="ico">🔥</div><h3>下单后现烘</h3><p>不囤货、不预烘，你的订单进入烘焙队列后才开始处理。</p></div>
      <div class="feat"><div class="ico">🚚</div><h3>48 小时送达</h3><p>顺丰冷链，全程温度记录，到手仍在最佳风味窗口内。</p></div>
    </div>
  </section>

  <section class="pad" id="pricing">
    <h2 class="sec">订阅方案</h2>
    <p class="sec-sub">随时暂停或取消，不绑定长期合约。</p>
    <div class="plans">
      <div class="plan">
        <div class="badge" style="display:none"></div>
        <div style="font-weight:700">尝鲜装</div>
        <div class="price">¥59<small> / 月</small></div>
        <ul><li>每月 1 袋 200g</li><li>经典拼配</li><li>手冲参数卡</li></ul>
        <button class="btn btn-ghost" onclick="pick('尝鲜装',59)">选择</button>
      </div>
      <div class="plan hot">
        <div class="badge">最受欢迎</div>
        <div style="font-weight:700">标准装</div>
        <div class="price">¥99<small> / 月</small></div>
        <ul><li>每月 2 袋 200g</li><li>可自选产地</li><li>每月风味小样</li></ul>
        <button class="btn btn-primary" onclick="pick('标准装',99)">选择</button>
      </div>
      <div class="plan">
        <div class="badge" style="display:none"></div>
        <div style="font-weight:700">咖啡搭子</div>
        <div class="price">¥169<small> / 月</small></div>
        <ul><li>每月 4 袋 200g</li><li>稀有批次优先购</li><li>1 对 1 冲煮咨询</li></ul>
        <button class="btn btn-ghost" onclick="pick('咖啡搭子',169)">选择</button>
      </div>
    </div>
  </section>

  <section class="pad" id="join">
    <div class="subscribe">
      <div>
        <h2 class="sec" style="font-size:24px">订阅你的第一杯</h2>
        <p class="sec-sub" style="margin-bottom:0">填写邮箱与口味偏好，我们会在下一个烘焙日为你安排。</p>
        <div class="hint" id="picked">当前选择：标准装 · ¥99/月</div>
      </div>
      <form onsubmit="return submitForm(event)">
        <div class="form-row" style="margin-top:0">
          <input id="email" type="email" placeholder="你的邮箱" required />
        </div>
        <div class="form-row">
          <select id="taste">
            <option>果酸明亮</option><option>坚果可可</option><option>花香清透</option>
          </select>
          <select id="freq"><option>每月一次</option><option>每两周一次</option></select>
        </div>
        <div class="form-row"><button class="btn btn-primary" style="width:100%" type="submit">确认订阅</button></div>
        <div class="hint">不会发送广告邮件，可随时退订。</div>
        <div class="done" id="done"></div>
      </form>
    </div>
  </section>
</main>

<footer class="wrap">
  <span>© 2026 __TITLE__ · 手冲咖啡订阅</span>
  <span>烘焙日：每周二 / 周五</span>
</footer>

<script>
let selected = { name: "标准装", price: 99 };
function pick(name, price) {
  selected = { name, price };
  document.getElementById("picked").textContent = "当前选择：" + name + " · ¥" + price + "/月";
  document.getElementById("join").scrollIntoView({ behavior: "smooth" });
}
function addOne() {
  const el = document.getElementById("cupCount");
  const n = parseInt(el.textContent.replace(/[^0-9]/g, ""), 10) + 1;
  el.textContent = n.toLocaleString() + " 人";
}
function submitForm(e) {
  e.preventDefault();
  const email = document.getElementById("email").value.trim();
  if (!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(email)) {
    alert("请填写正确的邮箱地址");
    return false;
  }
  const done = document.getElementById("done");
  done.style.display = "block";
  done.textContent = "已订阅：" + selected.name + "（¥" + selected.price + "/月），确认邮件已发送至 " + email;
  return false;
}
</script>
</body>
</html>
"""

KANBAN = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<style>
:root{--primary:__PRIMARY__;--primary-soft:__SOFT__;--ink:#0f172a;--muted:#64748b;--line:#e6ebf2;--bg:#f6f8fb}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
header{background:#fff;border-bottom:1px solid var(--line);padding:0 22px}
.bar{display:flex;align-items:center;justify-content:space-between;height:62px;max-width:1160px;margin:0 auto;gap:14px}
.title{font-weight:800;font-size:17px;display:flex;align-items:center;gap:9px}
.title i{width:11px;height:11px;border-radius:4px;background:var(--primary);display:block}
.sub{font-size:12px;color:var(--muted);font-weight:400;margin-left:6px}
.addbar{display:flex;gap:8px;flex:1;max-width:420px}
input{font:inherit;padding:9px 13px;border:1px solid var(--line);border-radius:10px;outline:none;flex:1;background:#fbfcfe}
input:focus{border-color:var(--primary);background:#fff}
button{font:inherit;cursor:pointer;border:0;border-radius:10px;padding:9px 16px;font-weight:600;background:var(--primary);color:#fff}
button.ghost{background:#fff;color:var(--muted);border:1px solid var(--line);font-weight:500}
main{max-width:1160px;margin:0 auto;padding:22px}
.board{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.col{background:#eef2f7;border-radius:16px;padding:12px;min-height:420px;transition:.15s}
.col.over{background:var(--primary-soft);outline:2px dashed var(--primary)}
.col h3{margin:4px 6px 12px;font-size:13px;letter-spacing:.4px;color:#475569;display:flex;justify-content:space-between}
.col h3 span{background:#fff;border-radius:999px;padding:1px 9px;font-size:12px;color:var(--muted)}
.task{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 13px;margin-bottom:10px;cursor:grab;
  box-shadow:0 1px 2px rgba(15,23,42,.04)}
.task:active{cursor:grabbing}
.task .t{font-size:14px;font-weight:600;line-height:1.4}
.task .m{display:flex;justify-content:space-between;align-items:center;margin-top:9px;font-size:11px;color:var(--muted)}
.tag{background:var(--primary-soft);color:var(--primary);border-radius:6px;padding:2px 7px;font-weight:600}
.del{background:none;color:#cbd5e1;padding:0 4px;font-size:15px;line-height:1}
.del:hover{color:#ef4444}
.empty{border:1px dashed #cfd8e5;border-radius:10px;padding:16px;text-align:center;color:#94a3b8;font-size:12px}
footer{max-width:1160px;margin:0 auto;padding:0 22px 26px;color:var(--muted);font-size:12px}
@media(max-width:820px){.board{grid-template-columns:1fr}.col{min-height:auto}.addbar{max-width:none}nav{display:none}.bar{flex-wrap:wrap;height:auto;padding:12px 0}}
</style>
</head>
<body>
<header><div class="bar">
  <div class="title"><i></i>__TITLE__<span class="sub">__TAGLINE__</span></div>
  <form class="addbar" onsubmit="return addTask(event)">
    <input id="newTask" placeholder="输入任务后回车，例如：整理周报数据" />
    <button type="submit">添加</button>
  </form>
</div></header>

<main>
  <div class="board" id="board">
    <section class="col" data-col="todo">
      <h3>待处理 <span data-count="todo">0</span></h3>
      <div class="list" data-list="todo"></div>
    </section>
    <section class="col" data-col="doing">
      <h3>进行中 <span data-count="doing">0</span></h3>
      <div class="list" data-list="doing"></div>
    </section>
    <section class="col" data-col="done">
      <h3>已完成 <span data-count="done">0</span></h3>
      <div class="list" data-list="done"></div>
    </section>
  </div>
</main>
<footer>拖拽卡片可在列之间移动 · 数据仅保存在当前页面内存中</footer>

<script>
const tasks = [
  { id: 1, title: "跑通生成管线的 SSE 事件", col: "doing", tag: "核心" },
  { id: 2, title: "确认版本回滚口径", col: "todo", tag: "设计" },
  { id: 3, title: "搭建预览沙箱", col: "done", tag: "前端" },
  { id: 4, title: "整理产品演示脚本", col: "todo", tag: "杂项" }
];
let nextId = 5;
const lists = { todo: [], doing: [], done: [] };

function render() {
  Object.keys(lists).forEach(k => (lists[k] = []));
  tasks.forEach(t => (lists[t.col] || lists.todo).push(t));
  ["todo", "doing", "done"].forEach(col => {
    const wrap = document.querySelector('[data-list="' + col + '"]');
    wrap.innerHTML = "";
    const items = lists[col];
    document.querySelector('[data-count="' + col + '"]').textContent = items.length;
    if (!items.length) {
      const e = document.createElement("div");
      e.className = "empty";
      e.textContent = "拖拽卡片到这里";
      wrap.appendChild(e);
      return;
    }
    items.forEach(t => {
      const el = document.createElement("div");
      el.className = "task";
      el.draggable = true;
      el.dataset.id = t.id;
      el.innerHTML = '<div class="t"></div><div class="m"><span class="tag"></span>' +
        '<button class="del" title="删除">×</button></div>';
      el.querySelector(".t").textContent = t.title;
      el.querySelector(".tag").textContent = t.tag;
      el.querySelector(".del").onclick = () => {
        const i = tasks.findIndex(x => x.id === t.id);
        if (i > -1) { tasks.splice(i, 1); render(); }
      };
      el.addEventListener("dragstart", ev => ev.dataTransfer.setData("text/plain", String(t.id)));
      wrap.appendChild(el);
    });
  });
}

function addTask(e) {
  e.preventDefault();
  const input = document.getElementById("newTask");
  const value = input.value.trim();
  if (!value) return false;
  tasks.push({ id: nextId++, title: value, col: "todo", tag: "新增" });
  input.value = "";
  render();
  return false;
}

document.querySelectorAll(".col").forEach(col => {
  col.addEventListener("dragover", ev => { ev.preventDefault(); col.classList.add("over"); });
  col.addEventListener("dragleave", () => col.classList.remove("over"));
  col.addEventListener("drop", ev => {
    ev.preventDefault();
    col.classList.remove("over");
    const id = Number(ev.dataTransfer.getData("text/plain"));
    const task = tasks.find(t => t.id === id);
    if (task) { task.col = col.dataset.col; render(); }
  });
});

render();
</script>
</body>
</html>
"""

FORM = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<style>
:root{--primary:__PRIMARY__;--primary-soft:__SOFT__;--ink:#0f172a;--muted:#64748b;--line:#e6ebf2;--bg:#f7f9fc}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);line-height:1.6;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.shell{max-width:960px;margin:0 auto;padding:40px 22px}
.head{margin-bottom:26px}
h1{margin:0 0 8px;font-size:28px;letter-spacing:-.3px}
.lede{margin:0;color:var(--muted);font-size:14px}
.panel{background:#fff;border:1px solid var(--line);border-radius:20px;padding:28px;box-shadow:0 18px 50px -34px rgba(15,23,42,.4)}
.row{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.field{display:flex;flex-direction:column;gap:6px}
label{font-size:13px;font-weight:600;color:#334155}
label b{color:#ef4444}
input,select,textarea{font:inherit;padding:11px 13px;border:1px solid var(--line);border-radius:10px;outline:none;background:#fbfcfe;width:100%}
input:focus,select:focus,textarea:focus{border-color:var(--primary);background:#fff;box-shadow:0 0 0 3px var(--primary-soft)}
textarea{resize:vertical;min-height:88px}
.err{border-color:#ef4444!important;background:#fef2f2!important}
.tip{font-size:12px;color:#ef4444;min-height:16px}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:7px 14px;font-size:13px;cursor:pointer;color:var(--muted)}
.chip.on{border-color:var(--primary);color:var(--primary);background:var(--primary-soft);font-weight:600}
.actions{display:flex;gap:12px;margin-top:22px;flex-wrap:wrap}
button{font:inherit;cursor:pointer;border-radius:11px;padding:12px 22px;font-weight:600;border:0}
.primary{background:var(--primary);color:#fff}
.primary:hover{filter:brightness(1.06)}
.ghost{background:#fff;border:1px solid var(--line);color:var(--muted)}
.ok{margin-top:18px;padding:14px 16px;border-radius:12px;background:var(--primary-soft);color:var(--primary);font-weight:600;display:none}
.list{margin-top:26px}
.list h2{font-size:15px;margin:0 0 12px;color:#334155}
table{width:100%;border-collapse:collapse;font-size:13px;background:#fff;border-radius:14px;overflow:hidden}
th,td{padding:11px 14px;text-align:left;border-bottom:1px solid var(--line)}
th{background:#f8fafc;color:var(--muted);font-weight:600;font-size:12px}
tr:last-child td{border-bottom:0}
.empty{padding:24px;text-align:center;color:#94a3b8;font-size:13px;background:#fff;border:1px dashed #cfd8e5;border-radius:14px}
@media(max-width:700px){.row{grid-template-columns:1fr}.shell{padding:24px 16px}}
</style>
</head>
<body>
<div class="shell">
  <div class="head">
    <h1>__TITLE__</h1>
    <p class="lede">__TAGLINE__</p>
  </div>

  <form class="panel" id="form" novalidate>
    <div class="row">
      <div class="field">
        <label>姓名 <b>*</b></label>
        <input id="name" placeholder="请输入真实姓名" />
        <div class="tip" id="nameTip"></div>
      </div>
      <div class="field">
        <label>手机号 <b>*</b></label>
        <input id="phone" placeholder="11 位手机号" maxlength="11" />
        <div class="tip" id="phoneTip"></div>
      </div>
    </div>
    <div class="row">
      <div class="field">
        <label>邮箱</label>
        <input id="email" placeholder="用于接收确认通知" />
        <div class="tip" id="emailTip"></div>
      </div>
      <div class="field">
        <label>参与场次</label>
        <select id="session">
          <option>周六上午场 10:00</option>
          <option>周六下午场 14:00</option>
          <option>周日上午场 10:00</option>
        </select>
        <div class="tip"></div>
      </div>
    </div>
    <div class="field" style="margin-bottom:16px">
      <label>感兴趣的方向</label>
      <div class="chips" id="chips">
        <span class="chip" data-v="产品设计">产品设计</span>
        <span class="chip" data-v="前端工程">前端工程</span>
        <span class="chip" data-v="数据智能">数据智能</span>
        <span class="chip" data-v="增长运营">增长运营</span>
      </div>
    </div>
    <div class="field">
      <label>备注</label>
      <textarea id="remark" placeholder="想让我们提前了解的信息（选填）"></textarea>
      <div class="tip"></div>
    </div>
    <div class="actions">
      <button class="primary" type="submit">提交报名</button>
      <button class="ghost" type="button" onclick="resetForm()">重置</button>
    </div>
    <div class="ok" id="ok"></div>
  </form>

  <div class="list">
    <h2>已提交 <span id="count" style="color:#94a3b8;font-weight:400">0 条</span></h2>
    <div id="records"><div class="empty">还没有提交记录，填写上面的表单试试</div></div>
  </div>
</div>

<script>
const records = [];
const selected = new Set();

document.querySelectorAll(".chip").forEach(chip => {
  chip.addEventListener("click", () => {
    const v = chip.dataset.v;
    if (selected.has(v)) { selected.delete(v); chip.classList.remove("on"); }
    else { selected.add(v); chip.classList.add("on"); }
  });
});

function setError(id, tipId, message) {
  document.getElementById(id).classList.toggle("err", !!message);
  document.getElementById(tipId).textContent = message || "";
  return !message;
}

document.getElementById("form").addEventListener("submit", e => {
  e.preventDefault();
  const name = document.getElementById("name").value.trim();
  const phone = document.getElementById("phone").value.trim();
  const email = document.getElementById("email").value.trim();

  let ok = true;
  ok = setError("name", "nameTip", name.length < 2 ? "姓名至少 2 个字" : "") && ok;
  ok = setError("phone", "phoneTip", /^1[3-9]\\d{9}$/.test(phone) ? "" : "请输入有效的 11 位手机号") && ok;
  ok = setError("email", "emailTip", email && !/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(email) ? "邮箱格式不正确" : "") && ok;
  if (!ok) return;

  records.push({
    name, phone,
    email: email || "-",
    session: document.getElementById("session").value,
    tags: Array.from(selected).join("、") || "-"
  });
  document.getElementById("ok").style.display = "block";
  document.getElementById("ok").textContent = "报名成功：" + name + "（" + phone + "），我们会在活动前一天短信提醒你。";
  renderRecords();
  resetForm(true);
});

function resetForm(keepTip) {
  document.getElementById("form").reset();
  selected.clear();
  document.querySelectorAll(".chip").forEach(c => c.classList.remove("on"));
  document.querySelectorAll(".err").forEach(el => el.classList.remove("err"));
  if (!keepTip) {
    ["nameTip", "phoneTip", "emailTip"].forEach(id => (document.getElementById(id).textContent = ""));
    document.getElementById("ok").style.display = "none";
  }
}

function renderRecords() {
  document.getElementById("count").textContent = records.length + " 条";
  const box = document.getElementById("records");
  if (!records.length) {
    box.innerHTML = '<div class="empty">还没有提交记录，填写上面的表单试试</div>';
    return;
  }
  const rows = records.slice().reverse().map(r =>
    "<tr><td>" + r.name + "</td><td>" + r.phone + "</td><td>" + r.email +
    "</td><td>" + r.session + "</td><td>" + r.tags + "</td></tr>").join("");
  box.innerHTML = "<table><thead><tr><th>姓名</th><th>手机号</th><th>邮箱</th><th>场次</th><th>方向</th></tr></thead><tbody>" +
    rows + "</tbody></table>";
}
</script>
</body>
</html>
"""

PERSONAL = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__TITLE__</title>
<style>
:root{--primary:__PRIMARY__;--primary-soft:__SOFT__;--ink:#0f172a;--muted:#64748b;--line:#e6ebf2;--bg:#f7f9fc}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);line-height:1.65;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:880px;margin:0 auto;padding:56px 22px}
.hero{display:flex;gap:24px;align-items:center;margin-bottom:40px}
.avatar{width:88px;height:88px;border-radius:26px;background:var(--primary-soft);display:flex;
  align-items:center;justify-content:center;font-size:38px;flex:0 0 auto}
h1{margin:0 0 6px;font-size:30px;letter-spacing:-.4px}
.lede{margin:0;color:var(--muted)}
.block{background:#fff;border:1px solid var(--line);border-radius:20px;padding:26px;margin-bottom:18px}
.block h2{margin:0 0 16px;font-size:16px}
.skills{display:flex;gap:8px;flex-wrap:wrap}
.skill{background:var(--primary-soft);color:var(--primary);border-radius:999px;padding:6px 14px;font-size:13px;font-weight:600}
.item{display:flex;justify-content:space-between;gap:16px;padding:12px 0;border-bottom:1px dashed var(--line)}
.item:last-child{border-bottom:0;padding-bottom:0}
.item .name{font-weight:600;font-size:14px}
.item .meta{color:var(--muted);font-size:12px}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}
.tile{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px;transition:.16s;cursor:pointer}
.tile:hover{border-color:var(--primary);transform:translateY(-2px)}
.tile .k{font-size:22px;font-weight:800;color:var(--primary)}
.tile .l{font-size:12px;color:var(--muted)}
footer{text-align:center;color:var(--muted);font-size:12px;padding:18px 0 40px}
@media(max-width:640px){.hero{flex-direction:column;text-align:center;gap:14px}.grid{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div class="avatar">🧑‍💻</div>
    <div>
      <h1>__TITLE__</h1>
      <p class="lede">__TAGLINE__</p>
    </div>
  </div>

  <div class="grid" style="margin-bottom:18px">
    <div class="tile" onclick="this.querySelector('.k').textContent=(+this.querySelector('.k').textContent+1)+''">
      <div class="k">128</div><div class="l">已完成任务（点我 +1）</div>
    </div>
    <div class="tile" onclick="document.getElementById('contact').scrollIntoView({behavior:'smooth'})">
      <div class="k">4.9</div><div class="l">协作评价 · 点击联系我</div>
    </div>
  </div>

  <div class="block">
    <h2>技能栈</h2>
    <div class="skills">
      <span class="skill">Vue 3</span><span class="skill">TypeScript</span><span class="skill">FastAPI</span>
      <span class="skill">PostgreSQL</span><span class="skill">LLM 应用</span><span class="skill">Docker</span>
    </div>
  </div>

  <div class="block">
    <h2>近期项目</h2>
    <div class="item"><div><div class="name">AtomLite 智能体建站平台</div><div class="meta">对话生成网页 · 版本回滚</div></div><div class="meta">2026</div></div>
    <div class="item"><div><div class="name">数据看板重构</div><div class="meta">首屏耗时下降 62%</div></div><div class="meta">2025</div></div>
    <div class="item"><div><div class="name">内部工具平台</div><div class="meta">服务 200+ 同事</div></div><div class="meta">2025</div></div>
  </div>

  <div class="block" id="contact">
    <h2>联系我</h2>
    <p class="lede" style="margin:0 0 14px">留下邮箱，我会在 24 小时内回复。</p>
    <div style="display:flex;gap:10px;flex-wrap:wrap">
      <input id="mail" placeholder="your@email.com" style="flex:1;min-width:180px;font:inherit;padding:11px 13px;border:1px solid var(--line);border-radius:11px;outline:none;background:#fbfcfe" />
      <button onclick="send()" style="font:inherit;cursor:pointer;border:0;border-radius:11px;padding:11px 20px;
        background:var(--primary);color:#fff;font-weight:600">发送</button>
    </div>
    <div id="msg" style="margin-top:12px;font-size:13px;color:var(--primary);font-weight:600"></div>
  </div>

  <footer>© 2026 __TITLE__</footer>
</div>
<script>
function send() {
  const el = document.getElementById("mail");
  const v = el.value.trim();
  const msg = document.getElementById("msg");
  if (!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(v)) {
    msg.style.color = "#ef4444";
    msg.textContent = "邮箱格式不正确";
    return;
  }
  msg.style.color = "var(--primary)";
  msg.textContent = "已收到，我会尽快回复 " + v;
  el.value = "";
}
</script>
</body>
</html>
"""
