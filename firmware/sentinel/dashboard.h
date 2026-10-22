// dashboard.h : single-file dashboard served from flash. No CDN, no external
// fonts, so it works on the soft AP with no internet. Live data arrives over
// Server-Sent Events (/events), one JSON object per second.
#pragma once
#include <pgmspace.h>

const char DASHBOARD_HTML[] PROGMEM = R"HTML(<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sentinel Console</title>
<style>
:root{--bg:#0b0e13;--panel:#12171f;--line:#232b36;--tx:#e7ecf2;--mut:#8592a3;
--gas:#5aa9ff;--fsr:#e0a43a;--tmp:#4cc38a;--s:#e7ecf2;--ok:#2f9e66;--warn:#c98a1b;--alarm:#d64545;--quiet:#3d6fb6}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 ui-sans-serif,system-ui,"Segoe UI",Roboto,sans-serif}
header{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;align-items:center;padding:16px 20px;border-bottom:1px solid var(--line)}
h1{font-size:15px;font-weight:600;letter-spacing:.02em;margin:0}
.sub{color:var(--mut);font-size:12px}
#pill{min-width:96px;text-align:center;padding:6px 14px;border-radius:999px;font-weight:700;letter-spacing:.08em;background:var(--line);transition:background .25s}
main{display:grid;gap:14px;padding:16px 20px;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));max-width:1200px;margin:0 auto}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.k{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.08em;display:flex;align-items:center;gap:8px}
.dot{width:8px;height:8px;border-radius:2px;display:inline-block}
.v{font-size:28px;font-variant-numeric:tabular-nums;margin-top:6px}
.row{display:flex;justify-content:space-between;color:var(--mut);font-size:12px;font-variant-numeric:tabular-nums;margin-top:4px}
.z{font-weight:600;color:var(--tx)}
.wide{grid-column:1/-1}
canvas{width:100%;height:280px;display:block}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
button,a.btn{font:inherit;font-size:12px;color:var(--tx);background:#1a212b;border:1px solid var(--line);border-radius:6px;padding:7px 11px;cursor:pointer;text-decoration:none}
button:hover,a.btn:hover{border-color:#3a4656}
.fault{color:var(--alarm);font-weight:600}
footer{color:var(--mut);font-size:11px;text-align:center;padding:12px 20px 24px}
</style></head><body>
<header>
  <div><h1>Smart Battery Leak and Anomaly Sentinel</h1>
  <div class="sub">RV University, School of CSE, CS2404 &middot; local console, no network needed for the alarm</div></div>
  <div id="pill">...</div>
</header>
<main>
  <div class="card"><div class="k">Fused score S</div><div class="v" id="S">-</div>
    <div class="row"><span>warn 2.0 &middot; trip 3.5</span><span id="co"></span></div></div>
  <div class="card"><div class="k"><span class="dot" style="background:var(--gas)"></span>Gas (MQ-135, mV)</div>
    <div class="v" id="x0">-</div><div class="row"><span>baseline <b id="m0">-</b></span><span>z <b class="z" id="z0">-</b></span></div></div>
  <div class="card"><div class="k"><span class="dot" style="background:var(--fsr)"></span>Swelling (FSR, mV)</div>
    <div class="v" id="x1">-</div><div class="row"><span>baseline <b id="m1">-</b></span><span>z <b class="z" id="z1">-</b></span></div></div>
  <div class="card"><div class="k"><span class="dot" style="background:var(--tmp)"></span>Temperature (C)</div>
    <div class="v" id="x2">-</div><div class="row"><span>baseline <b id="m2">-</b></span><span>z <b class="z" id="z2">-</b></span></div></div>
  <div class="card wide"><div class="k">z-scores and fused score, last 5 minutes (dashed lines: warn and trip)</div><canvas id="cv"></canvas></div>
  <div class="card wide bar">
    <span class="k">Evaluation marks</span>
    <button onclick="mark('gas')">Mark gas event</button>
    <button onclick="mark('force')">Mark force event</button>
    <button onclick="mark('both')">Mark combined event</button>
    <button onclick="mark('control')">Mark control</button>
    <a class="btn" href="/log.csv">Download event log (CSV)</a>
    <button onclick="if(confirm('Clear the on-device log?'))fetch('/clear',{method:'POST'})">Clear log</button>
    <span class="sub" id="msg"></span>
  </div>
</main>
<footer id="sys">waiting for first sample</footer>
<script>
const N=300,H=[],cv=document.getElementById('cv'),cx=cv.getContext('2d');
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const stc={QUIET:'--quiet',NORMAL:'--ok',WARN:'--warn',ALARM:'--alarm'};
function mark(t){fetch('/mark?type='+t,{method:'POST'}).then(r=>r.text()).then(x=>{document.getElementById('msg').textContent=x;});}
function draw(){
  const dpr=window.devicePixelRatio||1,w=cv.width=cv.clientWidth*dpr,h=cv.height=280*dpr;
  cx.clearRect(0,0,w,h);
  const lo=-3,hi=12,y=v=>h-(Math.max(lo,Math.min(hi,v))-lo)/(hi-lo)*h;
  cx.lineWidth=dpr;cx.strokeStyle=css('--line');cx.setLineDash([]);
  cx.beginPath();cx.moveTo(0,y(0));cx.lineTo(w,y(0));cx.stroke();
  cx.setLineDash([5*dpr,5*dpr]);
  [[2,'--warn'],[3.5,'--alarm']].forEach(([v,c])=>{cx.strokeStyle=css(c);cx.beginPath();cx.moveTo(0,y(v));cx.lineTo(w,y(v));cx.stroke();});
  cx.setLineDash([]);
  [['--gas',d=>d.z[0]],['--fsr',d=>d.z[1]],['--tmp',d=>d.z[2]],['--s',d=>d.S]].forEach(([c,f],k)=>{
    cx.strokeStyle=css(c);cx.lineWidth=(k==3?2:1.4)*dpr;cx.beginPath();
    H.forEach((d,i)=>{const X=i/(N-1)*w;i?cx.lineTo(X,y(f(d))):cx.moveTo(X,y(f(d)));});cx.stroke();});
}
const es=new EventSource('/events');
es.addEventListener('s',e=>{
  const d=JSON.parse(e.data);H.push(d);if(H.length>N)H.shift();
  const p=document.getElementById('pill');p.textContent=d.st;p.style.background=css(stc[d.st]||'--line');
  document.getElementById('S').textContent=d.S.toFixed(2);
  document.getElementById('co').textContent=d.co?'gas and force co-occur':'';
  for(let i=0;i<3;i++){const dp=i==2?2:0;
    document.getElementById('x'+i).textContent=d.x[i].toFixed(dp);
    document.getElementById('m'+i).textContent=d.mu[i].toFixed(dp);
    document.getElementById('z'+i).textContent=(d.z[i]>=0?'+':'')+d.z[i].toFixed(1);}
  const f=(d.fault?' | <span class="fault">fault: '+d.fault+'</span>':'')+(d.latched?' | <span class="fault">earlier ALARM not yet acknowledged</span>':'');
  document.getElementById('sys').innerHTML='uptime '+d.t+' s | read '+d.ur+' us | detect '+d.ud+' us | heap '+d.heap+' B'+f;
  draw();
});
es.onerror=()=>{document.getElementById('sys').textContent='connection lost; the on-board buzzer and LED still work';};
window.addEventListener('resize',draw);
</script></body></html>)HTML";
