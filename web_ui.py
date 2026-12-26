"""Self-contained cozy mobile-friendly web UI served by the Pico W."""

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>HeartLED</title>
<style>
  :root{--bg:#161118;--card:#221a26;--accent:#ff4a8d;--text:#f8eef4;--muted:#b49fae;--line:#35283a}
  *{box-sizing:border-box;font-family:system-ui,-apple-system,sans-serif}
  body{margin:0;background:radial-gradient(circle at top,#2a1829,#120d14 65%);color:var(--text);min-height:100vh;padding:18px 14px 40px}
  .wrap{max-width:420px;margin:0 auto}
  header{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px}
  h1{font-size:1.35rem;margin:0;letter-spacing:.4px}
  h1 span{color:var(--accent)}
  .card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:16px;margin-bottom:14px;box-shadow:0 8px 24px rgba(0,0,0,.25)}
  .label{font-size:.78rem;text-transform:uppercase;letter-spacing:1px;color:var(--muted);margin-bottom:10px}
  .pwr{border:none;border-radius:999px;padding:8px 18px;font-weight:600;cursor:pointer;background:#3a2d3f;color:var(--text);transition:.2s}
  .pwr.on{background:var(--accent);color:#fff;box-shadow:0 0 18px rgba(255,74,141,.45)}
  .modes{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
  .mbtn{border:1px solid var(--line);background:#1b141e;color:var(--text);padding:11px 6px;border-radius:12px;font-size:.9rem;cursor:pointer;text-transform:capitalize;transition:.15s}
  .mbtn.active{background:rgba(255,74,141,.18);border-color:var(--accent);color:#fff;font-weight:600}
  .row{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:12px 0}
  .row span{font-size:.92rem;min-width:82px}
  input[type=range]{flex:1;accent-color:var(--accent)}
  input[type=color]{width:48px;height:34px;border:none;background:none;cursor:pointer;padding:0}
  .swatches{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
  .sw{width:28px;height:28px;border-radius:50%;border:2px solid rgba(255,255,255,.18);cursor:pointer}
  .timer{text-align:center;font-size:2.6rem;font-weight:700;letter-spacing:2px;margin:4px 0}
  .phase{text-align:center;color:var(--muted);font-size:.9rem;text-transform:uppercase;letter-spacing:1.4px;margin-bottom:10px}
  .pbtns{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:10px}
  .pbtn{border:1px solid var(--line);background:#1b141e;color:var(--text);padding:9px 4px;border-radius:10px;font-size:.82rem;cursor:pointer}
  .pbtn.primary{background:var(--accent);border-color:var(--accent);font-weight:600}
  .num{width:64px;background:#1b141e;border:1px solid var(--line);color:var(--text);border-radius:8px;padding:6px;text-align:center}
  .foot{text-align:center;color:var(--muted);font-size:.75rem;margin-top:10px}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>Heart<span>LED</span></h1>
    <button id="pwrBtn" class="pwr">ON</button>
  </header>

  <div class="card">
    <div class="label">Modes</div>
    <div id="modes" class="modes"></div>
  </div>

  <div class="card">
    <div class="label">Settings</div>
    <div class="row">
      <span>Color</span>
      <input id="color" type="color" value="#ff2878">
    </div>
    <div class="swatches" id="swatches"></div>
    <div class="row">
      <span>Brightness</span>
      <input id="brightness" type="range" min="0.05" max="1" step="0.05" value="0.75">
      <small id="bVal">75%</small>
    </div>
    <div class="row">
      <span>Speed</span>
      <input id="speed" type="range" min="0.4" max="2.5" step="0.1" value="1">
      <small id="sVal">1.0x</small>
    </div>
  </div>

  <div class="card">
    <div class="label">Pomodoro</div>
    <div id="phase" class="phase">IDLE</div>
    <div id="timer" class="timer">25:00</div>
    <div class="row">
      <span>Focus (m)</span>
      <input id="focusMin" class="num" type="number" min="1" max="120" value="25">
      <span>Break (m)</span>
      <input id="breakMin" class="num" type="number" min="1" max="60" value="5">
    </div>
    <div class="pbtns">
      <button class="pbtn primary" onclick="pomo('start')">Start</button>
      <button class="pbtn" onclick="pomo('pause')">Pause</button>
      <button class="pbtn" onclick="pomo('skip')">Skip</button>
      <button class="pbtn" onclick="pomo('reset')">Reset</button>
    </div>
  </div>
  <div class="foot" id="status">Connected</div>
</div>

<script>
const SWATCHES = ['#ff2878','#ff5c8a','#ff8a5b','#ffd28a','#b57cff','#6cd4c5','#fff1d6'];
let cur = null;
const isOn = s => s.power && s.mode !== 'off';
// Controls being changed right now: the refresh must not overwrite them
const editing = new Set();
['color','brightness','speed','focusMin','breakMin'].forEach(id=>
  document.getElementById(id).addEventListener('input',()=>editing.add(id)));

function toHex(rgb){
  return '#' + rgb.map(v => v.toString(16).padStart(2,'0')).join('');
}
function fmt(s){
  const m = Math.floor(s/60), sec = Math.floor(s%60);
  return String(m).padStart(2,'0')+':'+String(sec).padStart(2,'0');
}

const swBox = document.getElementById('swatches');
SWATCHES.forEach(hex=>{
  const d = document.createElement('div');
  d.className='sw'; d.style.background=hex;
  d.onclick=()=>{ document.getElementById('color').value=hex; send({color:hex}); };
  swBox.appendChild(d);
});

let lastSyncMs = Date.now();
function tickLocal(){
  if(cur && cur.pomodoro && cur.pomodoro.running){
    const elapsed = (Date.now() - lastSyncMs) / 1000;
    const est = Math.max(0, Math.round(cur.pomodoro.remaining_s - elapsed));
    document.getElementById('timer').textContent = fmt(est);
  }
}

async function refresh(){
  try{
    const r = await fetch('/api/state');
    cur = await r.json();
    lastSyncMs = Date.now();
    render(cur);
  }catch(e){
    document.getElementById('status').textContent='Reconnecting...';
  }
}

async function send(payload){
  Object.keys(payload).forEach(k=>editing.delete(k));
  const r = await fetch('/api/state',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify(payload)
  });
  cur = await r.json();
  lastSyncMs = Date.now();
  render(cur);
}

async function pomo(action){
  const focus_min = parseInt(document.getElementById('focusMin').value)||25;
  const break_min = parseInt(document.getElementById('breakMin').value)||5;
  editing.delete('focusMin'); editing.delete('breakMin');
  const r = await fetch('/api/pomodoro',{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({action, focus_min, break_min})
  });
  cur = await r.json();
  lastSyncMs = Date.now();
  render(cur);
}

function render(s){
  const pwr = document.getElementById('pwrBtn');
  const on = isOn(s);
  pwr.textContent = on ? 'ON' : 'OFF';
  pwr.className = on ? 'pwr on' : 'pwr';

  const mb = document.getElementById('modes');
  if(!mb.children.length) s.modes.forEach(m=>{
    const b = document.createElement('button');
    b.textContent = m;
    b.onclick=()=>send({mode:m, power: m!=='off'});
    mb.appendChild(b);
  });
  for(const b of mb.children) b.className = 'mbtn' + (b.textContent===s.mode ? ' active':'');

  if(!editing.has('color')) document.getElementById('color').value = toHex(s.color);
  if(!editing.has('brightness')){
    document.getElementById('brightness').value = s.brightness;
    document.getElementById('bVal').textContent = Math.round(s.brightness*100)+'%';
  }
  if(!editing.has('speed')){
    document.getElementById('speed').value = s.speed;
    document.getElementById('sVal').textContent = Number(s.speed).toFixed(1)+'x';
  }

  const p = s.pomodoro;
  if(!editing.has('focusMin')) document.getElementById('focusMin').value = p.focus_min;
  if(!editing.has('breakMin')) document.getElementById('breakMin').value = p.break_min;
  document.getElementById('phase').textContent = p.phase.toUpperCase() + (p.running?'':' (PAUSED)') + (p.cycles?` • ${p.cycles} done`:'');
  document.getElementById('timer').textContent = fmt(p.remaining_s);
  document.getElementById('status').textContent = 'Connected • HeartLED';
}

document.getElementById('pwrBtn').onclick=()=>send({power:!(cur&&isOn(cur))});
document.getElementById('color').onchange=e=>send({color:e.target.value});
document.getElementById('brightness').oninput=e=>{
  document.getElementById('bVal').textContent=Math.round(e.target.value*100)+'%';
};
document.getElementById('brightness').onchange=e=>send({brightness:parseFloat(e.target.value)});
document.getElementById('speed').oninput=e=>{
  document.getElementById('sVal').textContent=Number(e.target.value).toFixed(1)+'x';
};
document.getElementById('speed').onchange=e=>send({speed:parseFloat(e.target.value)});

refresh();
setInterval(tickLocal, 500);
setInterval(refresh, 3000);
</script>
</body>
</html>
"""
