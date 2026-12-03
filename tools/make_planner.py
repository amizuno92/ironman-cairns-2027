"""Build the rolling 4-week planner (boards/planner.html) from plan/plan.json.

The page carries every future session and shows the current week plus the next three, worked out
from the viewer's date, so it rolls forward on its own. Andrew's moves and ticks are saved in the page
(artifact capability) keyed by session id.

Usage: python tools/make_planner.py [state.json]   (state.json = live state to keep, from the published page)
Publish: python tools/wrap_page.py boards/planner.html .publish/planner/index.html [state.json]
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    plan = json.loads((ROOT / "plan" / "plan.json").read_text())
    weeks = {w["week"]: {"n": w["week"], "start": w["start"], "phase": w["phase"], "kind": w["kind"],
                         "focus": w["focus"], "h": w["planned_hours"]} for w in plan["weeks"]}
    S = []
    for s in plan["sessions"]:
        if s["sport"] == "Rest":
            continue
        t = s["title"].replace(" — ", ": ")
        x = {"id": s["id"], "wk": s["week"], "date": s["date"], "sport": "Bike" if s["sport"] == "Race" else s["sport"],
             "when": {"Midday / any": "Midday"}.get(s.get("when", ""), s.get("when", "")), "title": t,
             "dur": s["duration_min"], "details": s["details"], "target": s["target"], "rpe": s["rpe"], "fuel": s["fuel"] or ""}
        if s.get("distance_km"):
            x["dist"] = s["distance_km"]
        if re.search(r"Intervals|CSS|Cruise|TEST|Race-pace|RACE|rehearsal", t):
            x["hard"] = 1
        if s["title"] == "Long ride":
            x["long"] = 1
        S.append(x)
    data = json.dumps({"weeks": weeks, "S": S, "built": dt.date.today().isoformat()}, ensure_ascii=False).replace("</", "<\\/")
    state = '{"at":{},"done":[]}'
    if len(sys.argv) > 1:
        state = Path(sys.argv[1]).read_text().strip()
    out = TEMPLATE.replace("__DATA__", data).replace("__STATE__", state)
    (ROOT / "boards" / "planner.html").write_text(out)
    print(f"boards/planner.html: {len(S)} sessions, weeks {min(weeks)}–{max(weeks)}")


TEMPLATE = r"""<title>Cairns Planner</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style id="css">
/* Layout: four stacked week bands (this week + next three), seven day cells each; cards drag by their grip or move with the date picker. Rolls forward from the viewer's date. */
:root{
  --bg:#f3f5f8; --surface:#ffffff; --ink:#16202c; --muted:#5d6b7c; --line:#d9dfe7; --soft:#e9edf2; --accent:#0f6e8c;
  --swim:#1479a8; --swim-bg:#e3f1f8; --bike:#3a8a3f; --bike-bg:#e6f3e4; --run:#c2611f; --run-bg:#fbebdf;
  --str:#6b4fb3; --str-bg:#eee9f8; --warn:#a3570b; --warn-bg:#fff3df;
  --display:"Barlow Condensed","Arial Narrow",system-ui,sans-serif;
  --body:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;
  --mono:"IBM Plex Mono",ui-monospace,Menlo,monospace;
}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
  --bg:#0f141b; --surface:#171e27; --ink:#e6ebf1; --muted:#97a3b2; --line:#2a3441; --soft:#1f2833; --accent:#4fb3d4;
  --swim:#5bb8e4; --swim-bg:#16303d; --bike:#7cc77f; --bike-bg:#1a3220; --run:#f0955a; --run-bg:#3a2516;
  --str:#a993ec; --str-bg:#2a2340; --warn:#f2b35f; --warn-bg:#3a2a12; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#0f141b; --surface:#171e27; --ink:#e6ebf1; --muted:#97a3b2; --line:#2a3441; --soft:#1f2833; --accent:#4fb3d4;
  --swim:#5bb8e4; --swim-bg:#16303d; --bike:#7cc77f; --bike-bg:#1a3220; --run:#f0955a; --run-bg:#3a2516;
  --str:#a993ec; --str-bg:#2a2340; --warn:#f2b35f; --warn-bg:#3a2a12; color-scheme:dark}
html,body{background:var(--bg);color:var(--ink)}
body{font-family:var(--body);font-size:14px;line-height:1.45;padding-left:max(12px,env(safe-area-inset-left,0px));padding-right:max(12px,env(safe-area-inset-right,0px))}
.wrap{max-width:1500px;margin:0 auto;padding-block:20px 48px;display:flex;flex-direction:column;gap:18px}
h1{font-family:var(--display);font-weight:700;font-size:clamp(28px,4vw,40px);line-height:1;margin:0;text-wrap:balance}
.eyebrow{font-size:11px;text-transform:uppercase;letter-spacing:.12em;color:var(--muted);font-weight:600}
.top{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:flex-end;justify-content:space-between}
.top p{margin:6px 0 0;color:var(--muted);max-width:70ch}
.actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
button{font:inherit;cursor:pointer;border-radius:8px;border:1px solid var(--line);background:var(--surface);color:var(--ink);padding:8px 14px;font-weight:600}
button:hover{border-color:var(--muted)}
button.primary{background:var(--accent);border-color:var(--accent);color:var(--surface)}
button.primary:disabled{opacity:.45;cursor:default}
button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.status{font-size:12px;color:var(--muted)} .status.dirty{color:var(--warn);font-weight:600}
.week{display:flex;flex-direction:column;gap:8px}
.whead{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 14px;padding:0 2px}
.wn{font-family:var(--display);font-weight:700;font-size:22px}
.wr{color:var(--muted)} .wp{font-weight:600}
.wtag{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;padding:2px 8px;border-radius:999px;background:var(--soft);color:var(--muted)}
.wtag.now{background:var(--accent);color:var(--surface)}
.wh{margin-left:auto;font-family:var(--mono);font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}
.wfocus{font-size:12.5px;color:var(--muted);margin:0 2px;max-width:110ch}
.grid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px}
@media (max-width:1000px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media (max-width:640px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:420px){.grid{grid-template-columns:1fr}}
.day{background:var(--soft);border-radius:8px;padding:6px;display:flex;flex-direction:column;gap:5px;min-width:0;border:1px solid transparent;min-height:84px}
.day.today{border-color:var(--accent)} .day.past{opacity:.55}
.day.over{background:var(--surface);outline:2px dashed var(--accent);outline-offset:-2px}
.dh{display:flex;justify-content:space-between;align-items:baseline;gap:4px;padding:0 2px}
.dn{font-weight:700;font-size:13px} .dd{color:var(--muted);font-size:12px}
.dt{font-family:var(--mono);font-size:11px;color:var(--muted);white-space:nowrap}
.warn{font-size:11px;background:var(--warn-bg);color:var(--warn);border-radius:5px;padding:4px 6px;line-height:1.3}
.list{display:flex;flex-direction:column;gap:5px;min-height:24px}
.rest{font-size:11px;color:var(--muted);text-align:center;padding:8px 4px;border:1px dashed var(--line);border-radius:6px}
.card{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--sc);border-radius:6px;padding:5px 6px 5px 4px;display:grid;grid-template-columns:14px minmax(0,1fr);gap:4px;min-width:0}
.card.ph{opacity:.35;border-style:dashed}
.card.done{opacity:.6} .card.done .ct{text-decoration:line-through}
.grip{background:none;border:0;padding:0;cursor:grab;touch-action:none;width:14px;align-self:stretch;border-radius:3px}
.grip::before{content:"";display:block;width:6px;height:16px;margin:2px auto;background-image:radial-gradient(circle,var(--sc) 1.3px,transparent 1.6px);background-size:3px 4px}
.cb{min-width:0;display:flex;flex-direction:column;gap:2px}
.cr{display:flex;justify-content:space-between;gap:4px;font-size:10px;text-transform:uppercase;letter-spacing:.08em;font-weight:700;color:var(--sc)}
.hard{color:var(--surface);background:var(--sc);border-radius:3px;padding:0 4px;letter-spacing:.04em}
.ct{font-weight:600;font-size:12.5px;line-height:1.25;overflow-wrap:anywhere}
.cm{font-family:var(--mono);font-size:11px;color:var(--muted)}
.moved{font-size:10.5px;color:var(--warn)}
details{font-size:12px}
summary{cursor:pointer;color:var(--accent);font-weight:600;font-size:11px;list-style:none}
summary::-webkit-details-marker{display:none}
summary::before{content:"+ "} details[open] summary::before{content:"− "}
.tg{font-family:var(--mono);font-size:11px;background:var(--sbg);border-radius:4px;padding:3px 5px;margin-top:4px;overflow-wrap:anywhere}
details p{margin:4px 0 0;overflow-wrap:anywhere}
.cf{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:4px;margin-top:4px}
.cf label{display:inline-flex;align-items:center;gap:4px;font-size:11px;color:var(--muted);cursor:pointer}
.cf select{font:inherit;font-size:11px;border:1px solid var(--line);border-radius:5px;background:var(--surface);color:var(--ink);padding:1px 2px;max-width:110px}
.ghost{position:fixed;pointer-events:none;z-index:50;box-shadow:0 12px 30px rgba(0,0,0,.22);transform:rotate(1.5deg)}
.foot{font-size:12px;color:var(--muted);max-width:90ch}
.swim{--sc:var(--swim);--sbg:var(--swim-bg)} .bike{--sc:var(--bike);--sbg:var(--bike-bg)}
.run{--sc:var(--run);--sbg:var(--run-bg)} .strength{--sc:var(--str);--sbg:var(--str-bg)}
@media (prefers-reduced-motion:reduce){.ghost{transform:none}}
</style><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600;700&display=swap"><main id="root" class="wrap"></main><script type="application/json" id="plan">__DATA__</script><script type="application/json" id="state">__STATE__</script><script id="app">
(function(){
var P=JSON.parse(document.getElementById("plan").textContent);
var DN=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"], MON=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
var BY={}; P.S.forEach(function(s){BY[s.id]=s});
var RANK={"AM":0,"Midday":1,"Straight after ride":2,"PM":3,"PM (after run)":4};
function iso(d){return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0")}
function parse(s){var a=s.split("-");return new Date(+a[0],+a[1]-1,+a[2])}
function add(d,n){var x=new Date(d);x.setDate(x.getDate()+n);return x}
function lbl(s){var d=parse(s);return DN[(d.getDay()+6)%7]+" "+d.getDate()+" "+MON[d.getMonth()]}
function fmt(m){var h=Math.floor(m/60),r=m%60;return h?(h+"h"+(r?String(r).padStart(2,"0"):"")):(r+"m")}
function esc(t){return String(t).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function clone(o){return JSON.parse(JSON.stringify(o))}
var saved; try{saved=JSON.parse(document.getElementById("state").textContent)}catch(e){saved={at:{},done:[]}}
saved.at=saved.at||{}; saved.done=saved.done||[];
var state=clone(saved), api=null, canSave=false, note="", resetArmed=false;
try{var pend=sessionStorage.getItem("planner-pending"); if(pend){sessionStorage.removeItem("planner-pending");
  if(pend!==JSON.stringify(saved)){state=JSON.parse(pend);note="Another save landed first. Your changes are back; save again to keep them."} else note="Saved"}}catch(e){}

var today=new Date(); today=new Date(today.getFullYear(),today.getMonth(),today.getDate());
var TODAY=iso(today), START=add(today,-((today.getDay()+6)%7)), DAYS=[];
for(var i=0;i<28;i++)DAYS.push(iso(add(START,i)));
function dateOf(id){return state.at[id]||BY[id].date}
function onDay(d){return P.S.filter(function(s){return dateOf(s.id)===d}).sort(function(a,b){return (a.when in RANK?RANK[a.when]:2)-(b.when in RANK?RANK[b.when]:2)})}
function dirty(){return JSON.stringify(state)!==JSON.stringify(saved)}

function warns(d,list){
  var out=[], wd=(parse(d).getDay()+6)%7, mins=list.reduce(function(a,s){return a+s.dur},0);
  if(wd>=5&&mins>480) out.push("Over 8 h on a weekend day.");
  if(wd===0&&list.length) out.push("Monday is your rest day.");
  if(list.filter(function(s){return s.hard}).length>1) out.push("Two hard sessions on one day.");
  if(list.filter(function(s){return s.sport==="Swim"}).length>1) out.push("Two swims, one midday slot.");
  if(list.filter(function(s){return s.sport==="Run"&&s.title!=="Brick run"}).length>1) out.push("Two runs on one day.");
  if(wd>=4&&list.some(function(s){return s.sport==="Strength"})) out.push("Gym only Tue–Thu: keep legs fresh for the weekend.");
  var prev=iso(add(parse(d),-1));
  if(list.some(function(s){return s.hard&&s.sport==="Bike"})&&onDay(prev).some(function(s){return s.sport==="Strength"})) out.push("Leg day before bike intervals.");
  return {mins:mins,list:out};
}
function card(s,d){
  var done=state.done.indexOf(s.id)>-1, cls=s.sport.toLowerCase();
  var opts=DAYS.map(function(x){return '<option value="'+x+'"'+(x===d?" selected":"")+'>'+lbl(x)+'</option>'}).join("");
  var meta=[fmt(s.dur)]; if(s.dist)meta.push(s.dist+" km"); if(s.when)meta.push(s.when);
  return '<article class="card '+cls+(done?" done":"")+'" data-id="'+esc(s.id)+'"><button class="grip" type="button" aria-label="Drag '+esc(s.title)+'"></button><div class="cb">'+
   '<div class="cr"><span>'+s.sport+'</span>'+(s.hard?'<span class="hard">HARD</span>':'')+'</div>'+
   '<div class="ct">'+esc(s.title)+'</div><div class="cm">'+meta.join(" · ")+'</div>'+
   (s.date!==d?'<div class="moved">Planned '+lbl(s.date)+'</div>':'')+
   '<details><summary>Details</summary><div class="tg">'+esc(s.target)+'</div><p>'+esc(s.details)+'</p>'+(s.fuel?'<p><b>Fuel:</b> '+esc(s.fuel)+'</p>':'')+'</details>'+
   '<div class="cf"><label><input type="checkbox" id="done-'+esc(s.id)+'" data-done="'+esc(s.id)+'"'+(done?" checked":"")+'> Done</label>'+
   '<select id="mv-'+esc(s.id)+'" data-move="'+esc(s.id)+'" aria-label="Move to day">'+opts+'</select></div></div></article>';
}
function weekOf(d){var best=null;for(var k in P.weeks){if(P.weeks[k].start<=d)best=(!best||P.weeks[k].start>best.start)?P.weeks[k]:best}return best}
function render(){
  var html="";
  for(var w=0;w<4;w++){
    var wd=DAYS.slice(w*7,w*7+7), wk=weekOf(wd[0]);
    if(!wk||wd[0]>"2027-06-13")break;
    var plan=0,doneM=0, cells=wd.map(function(d){
      var list=onDay(d), wr=warns(d,list);
      list.forEach(function(s){plan+=s.dur; if(state.done.indexOf(s.id)>-1)doneM+=s.dur});
      return '<section class="day'+(d===TODAY?" today":"")+(d<TODAY?" past":"")+'" data-day="'+d+'" aria-label="'+lbl(d)+'">'+
        '<div class="dh"><span><span class="dn">'+lbl(d).split(" ")[0]+'</span> <span class="dd">'+lbl(d).split(" ").slice(1).join(" ")+(d===TODAY?" · today":"")+'</span></span><span class="dt">'+(wr.mins?fmt(wr.mins):"")+'</span></div>'+
        wr.list.map(function(x){return '<div class="warn">'+x+'</div>'}).join("")+
        '<div class="list">'+(list.map(function(s){return card(s,d)}).join("")||'<div class="rest">Rest</div>')+'</div></section>';
    }).join("");
    var tag={recovery:"Recovery",taper:"Taper",race:"Race week",travel:"Travel",reduced:"Reduced",load_short:"Cut short"}[wk.kind];
    html+='<section class="week"><div class="whead"><span class="wn">Week '+wk.n+'</span><span class="wr">'+lbl(wd[0]).slice(4)+' – '+lbl(wd[6]).slice(4)+'</span><span class="wp">'+esc(wk.phase)+'</span>'+
      (w===0?'<span class="wtag now">This week</span>':'')+(tag?'<span class="wtag">'+tag+'</span>':'')+
      '<span class="wh">'+fmt(plan)+' planned · '+fmt(doneM)+' done</span></div><p class="wfocus">'+esc(wk.focus)+'</p><div class="grid">'+cells+'</div></section>';
  }
  var st=note||(dirty()?(canSave?"Unsaved changes":"Changes kept in this browser"):(canSave?"All changes saved":""));
  document.getElementById("root").innerHTML='<header class="top"><div><div class="eyebrow">IRONMAN Cairns · 13 June 2027 · next 4 weeks</div><h1>'+lbl(DAYS[0]).slice(4)+' – '+lbl(DAYS[27]).slice(4)+'</h1>'+
    '<p>This week and the next three, rolling forward every Monday. Drag a card by its grip or pick a date on the card. Warnings show when a move breaks a rule.</p></div>'+
    '<div class="actions"><span class="status'+(dirty()&&!note?" dirty":"")+'" role="status">'+esc(st)+'</span><button type="button" id="reset">'+(resetArmed?"Click again to reset":"Reset moves")+'</button>'+
    (canSave?'<button type="button" class="primary" id="save"'+(dirty()?"":" disabled")+'>Save</button>':'')+'</div></header>'+html+
    '<p class="foot">Built from plan.json on '+P.built+'. Moves and ticks are saved in this page; a plan update keeps them.</p>';
}
function changed(){note="";resetArmed=false;if(!canSave){try{localStorage.setItem("planner-layout",JSON.stringify(state))}catch(e){}}render()}
var RESET_CSS=null;
function buildDoc(){
  var q=function(id){return document.getElementById(id).textContent};
  var content='<title>Cairns Planner</title><meta name="claude:viewport-fit-sides" content="cover"><style id="css">'+q("css")+'</style>'+
   '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;600;700&display=swap">'+
   '<main id="root" class="wrap"></main><script type="application/json" id="plan">'+q("plan")+'<\/script>'+
   '<script type="application/json" id="state">'+JSON.stringify(state).replace(/</g,"\\u003c")+'<\/script><script id="app">'+q("app")+'<\/script>';
  var reset=RESET_CSS||":root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}html{scroll-padding-top:env(safe-area-inset-top,0px)}body{margin:0;padding:0;font:14px -apple-system,BlinkMacSystemFont,sans-serif;background:#fff;color:#000}img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}";
  return '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover"><style>'+reset+'</style></head><body>'+content+'</body></html>';
}
function save(){
  if(!api||!dirty())return;
  try{sessionStorage.setItem("planner-pending",JSON.stringify(state))}catch(e){}
  note="Saving…";render();
  api.publish(buildDoc()).catch(function(err){
    var c=err&&err.code; if(c==="conflict")return;
    try{sessionStorage.removeItem("planner-pending")}catch(e){}
    if(/not_writer|not_granted|not_declared|consent_required|capability_/.test(c||"")){canSave=false;note="This view is read-only. Changes stay in this browser."}
    else if(c==="rate_limited")note="Saving too often. Wait a moment, then save again.";
    else note="Couldn't save just now. Try again in a moment.";
    render();
  });
}
function moveTo(id,d){ if(d===BY[id].date)delete state.at[id]; else state.at[id]=d; changed() }
var root=document.getElementById("root");
root.addEventListener("change",function(e){var t=e.target;
  if(t.dataset.done!==undefined){var id=t.dataset.done,i=state.done.indexOf(id);if(t.checked&&i<0)state.done.push(id);if(!t.checked&&i>-1)state.done.splice(i,1);changed()}
  if(t.dataset.move!==undefined)moveTo(t.dataset.move,t.value)});
root.addEventListener("click",function(e){var t=e.target.closest("button");if(!t)return;
  if(t.id==="save")save();
  if(t.id==="reset"){if(!resetArmed){resetArmed=true;render();setTimeout(function(){if(resetArmed){resetArmed=false;render()}},4000);return}
    state={at:{},done:state.done.slice()};changed()}});
var drag=null;
root.addEventListener("pointerdown",function(e){var g=e.target.closest(".grip");if(!g||e.button>0)return;e.preventDefault();
  var c=g.closest(".card"),r=c.getBoundingClientRect(),gh=c.cloneNode(true);gh.classList.add("ghost");gh.style.width=r.width+"px";gh.style.left=r.left+"px";gh.style.top=r.top+"px";
  document.body.appendChild(gh);c.classList.add("ph");drag={id:c.dataset.id,c:c,g:gh,dx:e.clientX-r.left,dy:e.clientY-r.top,pid:e.pointerId,y:e.clientY,over:null};
  try{g.setPointerCapture(e.pointerId)}catch(_){} loop()});
document.addEventListener("pointermove",function(e){if(!drag||e.pointerId!==drag.pid)return;drag.y=e.clientY;
  drag.g.style.left=(e.clientX-drag.dx)+"px";drag.g.style.top=(e.clientY-drag.dy)+"px";
  var hit=null;root.querySelectorAll(".day").forEach(function(d){var r=d.getBoundingClientRect();if(e.clientX>=r.left&&e.clientX<=r.right&&e.clientY>=r.top&&e.clientY<=r.bottom)hit=d});
  root.querySelectorAll(".day.over").forEach(function(x){if(x!==hit)x.classList.remove("over")});if(hit)hit.classList.add("over");drag.over=hit});
function end(e,ok){if(!drag||(e&&e.pointerId!==drag.pid))return;var d=drag;drag=null;d.g.remove();
  if(ok&&d.over&&d.over.dataset.day!==dateOf(d.id)){moveTo(d.id,d.over.dataset.day);return} render()}
document.addEventListener("pointerup",function(e){end(e,true)});
document.addEventListener("pointercancel",function(e){end(e,false)});
document.addEventListener("keydown",function(e){if(e.key==="Escape"&&drag)end(null,false)});
function loop(){if(!drag)return;var h=window.innerHeight,v=0;if(drag.y<70)v=-Math.ceil((70-drag.y)/6);else if(drag.y>h-70)v=Math.ceil((drag.y-(h-70))/6);if(v)window.scrollBy(0,v);requestAnimationFrame(loop)}
try{var hs=document.querySelector("head > style");if(hs&&/safe-area-inset/.test(hs.textContent))RESET_CSS=hs.textContent}catch(e){}
render();
function fallback(){canSave=false;try{var l=localStorage.getItem("planner-layout");if(l&&!note)state=JSON.parse(l)}catch(e){}render()}
if(window.claude&&window.claude.use){window.claude.use("artifact").then(function(a){if(!a){fallback();return}api=a;canSave=true;render()}).catch(fallback)}else fallback();
if(note==="Saved")setTimeout(function(){if(note==="Saved"){note="";render()}},2500);
})();
</script>
"""

if __name__ == "__main__":
    main()
