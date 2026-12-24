# ruff: noqa: E501  (the page is one embedded HTML/JS string)
"""The /hub page of the local watch server: one window for everything watched this session.

A list on the left (every watched run and swarm, newest first, and the statistics) and, on
the right, the page that already shows the chosen one, in a frame: the run window, the swarm
dashboard, a worker's log or /stats. The list comes from /hub.json (watch_server._hub_payload)
and is kept in memory only, so it ends with the server.

While this page is open, new runs show up in it instead of opening windows of their own (see
watch_server._hub_takes_over). Titles are prompts, so like all data here they reach the DOM
through textContent.
"""

from __future__ import annotations

import watch_ui

_PAGE = r"""<!doctype html><html lang="en" translate="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="google" content="notranslate">
<title>Agent Intern</title>
<style>
__BASE_CSS__
body{display:grid;grid-template-columns:296px minmax(0,1fr);height:100vh;overflow:hidden}
aside{display:flex;flex-direction:column;min-height:0;background:var(--glass);border-right:1px solid var(--bd2)}
.brand{display:flex;align-items:center;gap:10px;padding:13px 14px 11px}
.logo{flex:none;width:30px;height:30px;border-radius:9px;display:grid;place-items:center;color:var(--onacc);background:linear-gradient(135deg,var(--green),var(--cyan));box-shadow:0 4px 16px rgb(var(--g)/.28)}
.logo svg{width:16px;height:16px}
.name{font-weight:650;font-size:14px}
.subt{font-size:11.5px;color:var(--tx3)}.subt.lost{color:var(--atx)}
nav{flex:1;min-height:0;overflow:auto;padding:2px 8px 12px;display:flex;flex-direction:column;gap:2px}
.it{display:flex;align-items:center;gap:10px;width:100%;flex:none;padding:8px;border:1px solid transparent;border-radius:10px;background:none;text-align:left;cursor:pointer;color:var(--tx2)}
.it:hover{background:var(--s2)}
.it[aria-current=true]{background:var(--s2);border-color:var(--bd);color:var(--tx)}
.it:focus-visible{outline-offset:-2px}
.it .m{flex:1;min-width:0}
.it .t{font-size:12.5px;line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.it.new .t{font-weight:650;color:var(--tx)}
.it .s{font-size:11px;line-height:1.45;color:var(--tx3);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.it .r{flex:none;display:flex;align-items:center;gap:5px;font-size:11px;color:var(--tx3);font-variant-numeric:tabular-nums}
.it .r svg{width:12px;height:12px}.it .r .ring{width:10px;height:10px;border-width:1.6px}
.r.working{color:var(--green)}.r.done svg{color:var(--cyan)}.r.error{color:var(--red)}.r.stopped{color:var(--amber)}.r.stopped svg{width:9px;height:9px}
.tile{flex:none;width:26px;height:26px;border-radius:8px;display:grid;place-items:center;color:var(--tx2);background:var(--s3);border:1px solid var(--bd)}
.tile svg{width:14px;height:14px}
.sub{margin-left:17px;padding-left:7px;border-left:1px solid var(--bd);display:flex;flex-direction:column;gap:1px}
.sub .it{padding:5px 8px;gap:8px}.sub .av{width:20px;height:20px;border-radius:6px;box-shadow:none}.sub .t{font-size:12px}
.lbl{padding:10px 8px 4px;font:600 10.5px/1.4 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--tx3)}
.none{padding:6px 8px;font-size:12px;color:var(--tx3)}
#pane{position:relative;min-width:0;min-height:0}
#pane iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.hello{height:100%;display:grid;place-content:center;justify-items:center;gap:6px;text-align:center;padding:24px;color:var(--tx3)}
.hello b{color:var(--tx);font-size:15px;font-weight:650}.hello span{max-width:42ch}
@media (max-width:720px){body{grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(0,36vh) minmax(0,1fr)}aside{border-right:0;border-bottom:1px solid var(--bd)}}
</style></head><body>
<aside>
 <div class="brand"><div class="logo" id="logo"></div><div><div class="name">Agent Intern</div><div class="subt" id="subt">Connecting…</div></div></div>
 <nav id="nav" aria-label="Runs of this session"></nav>
</aside>
<main id="pane"></main>
<div class="sr" id="live" role="status"></div>
<script>
__BASE_JS__
const WIN=[1180,800];
const GRID=SV('<g fill="currentColor"><rect x="2" y="2" width="5" height="5" rx="1.5"/><rect x="9" y="2" width="5" height="5" rx="1.5"/><rect x="2" y="9" width="5" height="5" rx="1.5"/><rect x="9" y="9" width="5" height="5" rx="1.5" opacity=".55"/></g>');
const BARS=SV('<path d="M3.5 13V8.5M8 13V3M12.5 13V6" '+ST+' stroke-width="2"/>');
const MARK={working:RING,done:IC.check,error:IC.x,stopped:SQUARE,queued:IC.clock};
const SAYS={working:"working",done:"done",error:"failed",stopped:"stopped",queued:"queued"};
const STATS="stats";
$("logo").innerHTML=GRID;
// `sel` is what the pane shows: "stats", a run's or swarm's key, or "key:index" for a worker.
// `follow` moves it to a run that starts next, as a watch window would; choosing anything but
// the newest one turns that off.
let items=[],sel=Q.get("sel")||null,follow=true,shown,sig="",fails=0,seen=new Set(),known=null;
const now=()=>Date.now()/1000;
const secs=i=>i.status==="working"&&i.started?Math.max(i.elapsed||0,now()-i.started):(i.elapsed||0);
const clock=i=>i.status==="queued"?"":fmtS(secs(i)).replace(/\.\ds$/,"s");
const at=ts=>new Date(ts*1000).toLocaleTimeString(undefined,{hour:"2-digit",minute:"2-digit"});
const itemOf=s=>items.find(i=>i.key===String(s).split(":")[0]);

// ---- the pane
function address(s){
 if(s===STATS)return "/stats?days=7&k="+K;
 const [key,w]=s.split(":"),id=encodeURIComponent(key);
 if(w!=null)return "/swarm/worker?run="+id+"&i="+w+"&k="+K;
 return (itemOf(s).kind==="swarm"?"/swarm/?run=":"/?id=")+id+"&k="+K;
}
function show(){
 if(sel===shown)return;
 shown=sel;$("pane").textContent="";
 if(!sel){
  const h=el("div","hello");
  h.append(el("b",null,"Nothing watched yet"),el("span",null,"Agents your assistant starts with watch=true show up here, live, and stay listed after they finish."));
  $("pane").appendChild(h);return;
 }
 const f=el("iframe"),i=itemOf(sel);f.title=sel===STATS?"Usage statistics":i.title;f.src=address(sel);
 $("pane").appendChild(f);
}
function choose(s){sel=s;seen.add(s);follow=items.length>0&&s===items[0].key;sig="";paint();show();}
// A card clicked on the swarm dashboard in the pane opens that worker's log here.
addEventListener("message",e=>{
 const f=$("pane").querySelector("iframe"),i=sel&&itemOf(sel),w=e.data&&e.data.worker;
 if(e.origin!==location.origin||!f||e.source!==f.contentWindow||!i||i.kind!=="swarm")return;
 if(Number.isInteger(w)&&i.workers[w])choose(i.key+":"+w);
});

// ---- the list. It is rebuilt only when something but a clock changed, so a hovered or
// focused row stays put.
function row(id,icon,title,sub,state,cls){
 const b=el("button","it"+(cls||""));b.type="button";b.dataset.id=id;b.onclick=()=>choose(id);
 if(sel===id)b.setAttribute("aria-current","true");
 const m=el("span","m");m.appendChild(el("div","t",title));if(sub)m.appendChild(el("div","s",sub));
 b.append(icon,m);b.title=title;
 if(state){const r=el("span","r "+state.status),t=el("span");r.innerHTML=MARK[state.status]||"";t.dataset.clock=id;t.textContent=clock(state);
  r.append(t,el("span","sr",SAYS[state.status]||""));b.appendChild(r);}
 return b;
}
function tile(svg){const t=el("span","tile");t.innerHTML=svg;return t;}
function subline(i){
 if(i.kind==="run")return at(i.started)+" · "+(NAMES[bkName(i.backend)]||i.backend)+(i.model?" · "+i.model:"");
 const n=s=>i.workers.filter(w=>w.status===s).length,bad=n("error"),cut=n("stopped");
 return at(i.started)+" · "+n("done")+" of "+i.workers.length+" done"+(bad?" · "+bad+" failed":"")+(cut?" · "+cut+" stopped":"");
}
function paint(){
 const running=items.filter(i=>i.status==="working").length;
 $("subt").className="subt";$("subt").textContent=running?running+" running":items.length?plural(items.length,"run")+" this session":"This session";
 document.title=(running?"● "+running+" running · ":"")+"Agent Intern";
 const s=JSON.stringify([sel,[...seen],items.map(i=>[i.key,i.title,i.status,(i.workers||[]).map(w=>w.status)])]);
 if(s!==sig){
  sig=s;
  const nav=$("nav"),top=nav.scrollTop,had=nav.contains(document.activeElement)?document.activeElement.dataset.id:null;
  nav.textContent="";
  nav.append(row(STATS,tile(BARS),"Usage statistics"),el("div","lbl","Runs"));
  if(!items.length)nav.appendChild(el("div","none","None yet"));
  for(const i of items){
   const swarm=i.kind==="swarm",fresh=!seen.has(i.key)&&i.key!==sel;
   nav.appendChild(row(i.key,swarm?tile(GRID):avatar(i.backend),i.title,subline(i),i,fresh?" new":""));
   if(swarm&&sel&&itemOf(sel)===i){
    const box=el("div","sub");
    i.workers.forEach(w=>box.appendChild(row(i.key+":"+w.index,avatar(w.backend||"agy"),w.label||"Worker "+w.index,"",w)));
    nav.appendChild(box);
   }
  }
  nav.scrollTop=top;
  if(had){const b=[...nav.querySelectorAll(".it")].find(x=>x.dataset.id===had);if(b)b.focus();}
 }
 for(const c of document.querySelectorAll("[data-clock]")){
  const [key,w]=c.dataset.clock.split(":"),i=itemOf(key);if(i)c.textContent=clock(w!=null?i.workers[w]:i);
 }
}
function plural(n,w){return n+" "+w+(n===1?"":"s");}
document.addEventListener("keydown",e=>{
 if(e.key!=="ArrowDown"&&e.key!=="ArrowUp")return;
 const rows=[...document.querySelectorAll(".it")],on=rows.indexOf(document.activeElement);
 e.preventDefault();
 rows[on<0?0:Math.max(0,Math.min(rows.length-1,on+(e.key==="ArrowDown"?1:-1)))].focus();
});

function arrived(){
 const first=known===null,fresh=items.filter(i=>first||!known.has(i.key));
 known=new Set(items.map(i=>i.key));
 if(first){
  // What was there before this window opened is not news.
  fresh.forEach(i=>seen.add(i.key));
  if(sel&&sel!==STATS){const i=itemOf(sel),w=sel.split(":")[1];if(!i||w!=null&&!(i.workers&&i.workers[w]))sel=null;}
  if(sel)follow=items.length>0&&sel===items[0].key;
 }else if(sel&&sel!==STATS&&!itemOf(sel)){sel=null;follow=true;}
 const cur=sel&&itemOf(sel);
 if(items.length&&(!sel||follow&&fresh.length&&!(cur&&cur.status==="working"))){sel=items[0].key;seen.add(sel);}
 if(!first&&fresh.length)announce(fresh.length===1?"New run: "+fresh[0].title:fresh.length+" new runs");
}
async function tick(){
 let d=null;
 try{const r=await fetch("/hub.json?k="+K,{cache:"no-store"});if(r.ok)d=await r.json();}catch(e){}
 if(d){fails=0;items=d.items;arrived();paint();show();}
 else if(++fails>=3){$("subt").className="subt lost";$("subt").textContent="Disconnected: the app closed";document.title="⚠ Agent Intern";}
 setTimeout(tick,fails>=3?2000:700);
}
// Opened from a small watch window: make room for the list, and stay on the screen.
if(Q.get("grow")&&innerWidth<WIN[0]-200){try{
 resizeTo(Math.min(WIN[0],screen.availWidth),Math.min(WIN[1],screen.availHeight));
 const l=screen.availLeft||0,t=screen.availTop||0;
 moveTo(Math.max(l,Math.min(screenX,l+screen.availWidth-WIN[0])),Math.max(t,Math.min(screenY,t+screen.availHeight-WIN[1])));
}catch(e){}}
tick();
</script></body></html>
"""

PAGE = _PAGE.replace("__BASE_CSS__", watch_ui.BASE_CSS).replace("__BASE_JS__", watch_ui.BASE_JS)
