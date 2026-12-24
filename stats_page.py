# ruff: noqa: E501  (the page is one embedded HTML/JS string)
"""The /stats page of the local watch server: one inline script, inline SVG, no outside loads.

It is built on watch_ui's BASE_CSS and BASE_JS (palette, fonts, backend logos), so it looks
like the run and swarm windows. The numbers come from /stats.json on the same origin (see
stats_tools.stats_payload), asked again on every range switch, and agy's quota once from
/stats/quota.json, because reading it can take seconds. Every value reaches the DOM through
textContent or an SVG attribute set from a number, never as HTML, so nothing in the
statistics file can inject markup.

--ok and --bad fill the chart and the bars. They are calmer than the accents, which are made
for text and small marks, and were checked for colour-blind readers in both themes. Nothing
rests on colour alone: every bar has its numbers beside it, and the chart has a table view.
"""

from __future__ import annotations

import watch_ui

_PAGE = r"""<!doctype html><html lang="en" translate="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="google" content="notranslate">
<title>agent-intern stats</title>
<style>
__BASE_CSS__
:root{--ok:#1fa5ba;--bad:#e25555;--soft:rgba(31,165,186,.2);--none:#333b4a}
@media (prefers-color-scheme:light){:root{--ok:#0a8aa3;--bad:#c9302f;--soft:rgba(10,138,163,.16);--none:#cfd6e1}}
.wrap{max-width:1160px;margin:0 auto;padding:20px 24px 28px}
.top{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:18px}
.logo{flex:none;width:36px;height:36px;border-radius:11px;display:grid;place-items:center;color:var(--onacc);background:linear-gradient(135deg,var(--green),var(--cyan));box-shadow:0 4px 18px rgb(var(--g)/.28)}
.logo svg{width:18px;height:18px}
.top .ti{flex:1 1 250px;min-width:0}
.top h1{font:650 18px/1.25 var(--sans);margin:0;letter-spacing:-.01em}
.top .by{color:var(--tx3);font-size:12px;margin-top:1px}
.tright{margin-left:auto;display:flex;align-items:center;gap:12px}
.upd{color:var(--tx3);font-size:11.5px;display:flex;align-items:center;gap:7px;white-space:nowrap}
.upd .ring{width:10px;height:10px}
.seg{display:inline-flex;background:var(--s1);border:1px solid var(--bd);border-radius:999px;padding:3px;gap:2px}
.seg button,.lk{appearance:none;border:0;background:transparent;cursor:pointer;font:600 12px/1 var(--sans);color:var(--tx2)}
.seg button{padding:7px 14px;border-radius:999px;transition:background .15s,color .15s}
.seg button:hover{color:var(--tx);background:var(--s2)}
.seg button[aria-pressed=true]{background:var(--tx);color:var(--bg)}
.lk{padding:4px 9px;border-radius:7px;border:1px solid var(--bd);font-size:11px;color:var(--tx3)}
.lk:hover{color:var(--tx);border-color:var(--bdh)}.lk.ok{color:var(--green);border-color:rgb(var(--g)/.35)}
.note{margin:0 0 12px;padding:9px 13px;border-radius:12px;color:var(--atx);background:rgb(var(--a)/.08);border:1px solid rgb(var(--a)/.25);font-size:12.5px}
main{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px;transition:opacity .15s}main.busy{opacity:.5}
.card{background:var(--s1);border:1px solid var(--bd2);border-radius:18px;padding:17px 18px;min-width:0;box-shadow:0 1px 2px var(--sh1)}
.w6{grid-column:span 6}.w2{grid-column:span 2}
.hd{display:flex;align-items:baseline;gap:10px;margin-bottom:12px}
.hd h2{font:650 13.5px/1.3 var(--sans);margin:0;white-space:nowrap}
.hd .aside{color:var(--tx3);font-size:12px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.lbl{color:var(--tx2);font-size:12.5px;font-weight:600}
.delta{display:inline-flex;align-items:center;gap:4px;font:600 11.5px/1 var(--sans);padding:4px 8px;border-radius:999px;color:var(--tx2);background:var(--s2)}
.delta svg{width:10px;height:10px}
.delta.good{color:var(--gtx);background:rgb(var(--g)/.12)}.delta.poor{color:var(--rtx);background:rgb(var(--r)/.12)}
.vs{color:var(--tx3);font-size:11.5px}
.hero{display:grid;grid-template-columns:206px minmax(0,1fr);gap:26px;padding:20px 20px 14px}
.hero .big{font:680 60px/1 var(--sans);letter-spacing:-.035em;margin:10px 0 12px}
.hero .cmp{display:flex;flex-wrap:wrap;align-items:center;gap:7px;min-height:20px}
.facts{margin:20px 0 0;display:grid;gap:9px}
.facts div{display:flex;justify-content:space-between;gap:10px;font-size:12px;padding-top:9px;border-top:1px solid var(--bd2)}
.facts dt{color:var(--tx3)}.facts dd{margin:0;font-weight:600;text-align:right}
.key{display:flex;align-items:center;gap:14px;justify-content:flex-end;color:var(--tx2);font-size:12px;min-height:24px}
.key i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.chartbox{position:relative}
.chart svg{overflow:visible;border-radius:8px}.chart svg:focus-visible{outline-offset:4px}
.chart .gl{stroke:var(--bd2);stroke-width:1}
.chart .ax{fill:var(--tx3);font:10.5px var(--sans);font-variant-numeric:tabular-nums}.chart .ax.now{fill:var(--tx);font-weight:600}
.chart .ok{fill:var(--ok)}.chart .er{fill:var(--bad)}.chart .nil{fill:var(--none)}
.chart .hit{fill:transparent}.chart .col.on .hit{fill:var(--zebra)}
.chart .m{transition:opacity .15s}.chart .any .col:not(.on) .m{opacity:.38}
.fresh .m{transform-box:fill-box;transform-origin:50% 100%;animation:grow .5s cubic-bezier(.2,.8,.2,1) backwards}
@keyframes grow{from{transform:scaleY(0);opacity:0}}
.tip{position:absolute;pointer-events:none;background:var(--s3);border:1px solid var(--bdh);border-radius:11px;padding:8px 11px;font-size:12px;white-space:nowrap;box-shadow:0 10px 28px var(--sh2);transform:translate(-50%,-100%);margin-top:-10px;z-index:2}
.tip .h{color:var(--tx2);font-size:11px;margin-bottom:3px}
.tip .l{display:flex;align-items:center;gap:7px;color:var(--tx2)}.tip .l b{color:var(--tx);font-weight:650;min-width:1.2em;text-align:right}
.tip .l i{width:10px;height:3px;border-radius:2px}
.tile{display:flex;flex-direction:column}
.tile .val{font:660 30px/1.1 var(--sans);letter-spacing:-.025em;margin:9px 0 2px;display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.tile .bar{margin:12px 0 9px}
.tile .foot{color:var(--tx3);font-size:12px;line-height:1.5}
.bar{height:8px;border-radius:8px;display:flex;gap:2px;overflow:hidden;background:var(--s3)}
.bar.gap{background:none}
.bar b{display:block;height:100%;min-width:3px}
.tw{overflow-x:auto;margin:0 -6px}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th{font:600 11px/1 var(--sans);color:var(--tx3);text-align:left;padding:0 10px 10px;white-space:nowrap}
td{padding:10px;border-top:1px solid var(--bd2);vertical-align:middle;white-space:nowrap;font-size:13px}
th.n,td.n{text-align:right}
tr.r:hover td{background:var(--zebra)}
.bname{display:flex;align-items:center;gap:11px;font-weight:600}
.vol{display:flex;align-items:center;gap:10px;min-width:170px}.vol .bar{background:none;flex:none}.vol span{font-weight:600}
.span{display:flex;align-items:center;gap:12px}
.span .rail{position:relative;flex:none;width:96px;height:4px;border-radius:4px;background:var(--s3)}
.span .rail b{position:absolute;top:0;height:4px;border-radius:4px;background:var(--ok);opacity:.45}
.span .rail i{position:absolute;top:-3px;width:10px;height:10px;margin-left:-5px;border-radius:50%;background:var(--ok);box-shadow:0 0 0 2px var(--s1)}
.pill{display:inline-block;font:600 11px/1.8 var(--sans);padding:0 8px;border-radius:999px;color:var(--rtx);background:rgb(var(--r)/.11)}
.mut{color:var(--tx3)}
.small{font-size:11.5px}
.empty{color:var(--tx3);padding:18px 6px;text-align:center;font-size:12.5px;line-height:1.6}
.empty b{display:block;color:var(--tx);font-size:14px;font-weight:650;margin-bottom:3px}
.empty.tall{padding:64px 6px}
.li{padding:11px 0;border-top:1px solid var(--bd2)}.li:first-child{border-top:0;padding-top:0}.li:last-child{padding-bottom:0}
.li .a{display:flex;align-items:center;gap:9px}
.li .t{font-weight:600;font-size:13px}.li .c{margin-left:auto;font-weight:650;font-variant-numeric:tabular-nums}
.li .s{color:var(--tx3);font-size:12px;margin-top:2px;line-height:1.45}
.li .bar{height:5px;margin:7px 0 5px;background:var(--s3)}
.who{display:flex;gap:3px;align-items:center}.who .av{width:20px;height:20px;border-radius:6px;box-shadow:none}
.pips{display:flex;gap:3px;flex-wrap:wrap;margin-left:auto}.pips i{width:9px;height:9px;border-radius:3px;background:var(--ok)}.pips i.x{background:var(--bad)}
.fam{font-weight:600;font-size:12.5px;color:var(--tx2);margin:14px 0 8px}.fam:first-child{margin-top:0}
.q{margin-top:11px}.fam+.q{margin-top:0}
.q .a{display:flex;align-items:baseline;gap:8px}.q .t{font-size:12.5px}.q .p{margin-left:auto;font:650 15px/1.2 var(--sans)}
.q .bar{height:7px;margin:6px 0 4px}
.foot2{color:var(--tx3);font-size:11.5px;margin:16px 2px 0;line-height:1.6}
@media (max-width:1010px){.hide-lg{display:none}.half{grid-column:span 3}.full{grid-column:span 6}}
@media (max-width:870px){.hide-md{display:none}}
@media (max-width:690px){.hide-sm{display:none}}
@media (max-width:760px){.hero{grid-template-columns:minmax(0,1fr);gap:14px}.facts{margin-top:14px}}
@media (max-width:600px){.wrap{padding:14px 12px 22px}.tright{margin-left:0;width:100%;justify-content:space-between}.w2,.half,.full{grid-column:span 6}.hero .big{font-size:48px}}
@media (max-width:460px){.vol{min-width:0}.vol .bar{display:none}}
</style></head><body><div class="wrap">
<div class="top">
 <div class="logo" id="logo"></div>
 <div class="ti"><h1>Usage</h1><div class="by">What you delegated, from a local file of numbers. No prompts or answers are stored.</div></div>
 <div class="tright"><span class="upd" id="upd" role="status"></span><div class="seg" id="seg" role="group" aria-label="Range"></div></div>
</div>
<div id="note"></div>
<main id="main">
 <section class="card w6 hero"><div id="hero"></div>
  <div><div class="key"><span><i style="background:var(--ok)"></i>OK</span><span><i style="background:var(--bad)"></i>Failed</span><button type="button" class="lk" id="asTable" aria-pressed="false">Table</button></div>
   <div class="chartbox" id="chartbox"><div id="chart" class="chart"></div></div></div></section>
 <section class="card tile w2" id="kSuccess"></section>
 <section class="card tile w2" id="kTime"></section>
 <section class="card tile w2" id="kTokens"></section>
 <section class="card w6"><div class="hd"><h2>Backends</h2><span class="aside" id="bkaside"></span></div><div class="tw" id="backends"></div></section>
 <section class="card w2 half"><div class="hd"><h2>What went wrong</h2></div><div id="wrong"></div></section>
 <section class="card w2 half"><div class="hd"><h2>Antigravity quota</h2><span class="aside">reading it is free</span></div><div id="quota"></div></section>
 <section class="card w2 full"><div class="hd"><h2>Recent swarms</h2><span class="aside" id="swaside"></span></div><div id="swarms"></div></section>
</main>
<p class="foot2">Times are this computer's local time. A call refused for a bad argument is not held against its backend. Failure causes are best effort. Turn recording off with AGENT_INTERN_NO_STATS=1.</p>
</div>
<script>
__BASE_JS__
const RANGES=[[1,"24h","24 hours"],[7,"7d","7 days"],[30,"30d","30 days"],[90,"90d","90 days"]];
let DAYS=Number(Q.get("days"));if(!RANGES.some(r=>r[0]===DAYS))DAYS=7;
let LAST=null,SEQ=0,TABLE=false;
const NS="http://www.w3.org/2000/svg";
// The page is in English, so its dates are too; an English browser keeps its own style.
const LOC=/^en/i.test(navigator.language||"")?navigator.language:"en-GB";
const KIND={preset:"Preset swarm",swarm:"Agent swarm",image:"Image swarm"};
const CAT={
 quota:["Out of quota","Wait for the reset, or send this work to another backend."],
 auth:["Not signed in","Sign in to that CLI once; its status tool names the command."],
 timeout:["Timed out","Raise timeout_s, or ask for less in one call."],
 not_installed:["Not installed","Run uvx agent-intern doctor for the install command."],
 cancelled:["Cancelled","You or the host app ended the call."],
 nesting:["Nested call","An agent tried to start another one."],
 exit_error:["CLI error","The CLI stopped with an error of its own."],
 error:["Error","The call failed before an answer came."],
 partial:["Partly done","Some of the work came back, not all."],
 other:["Other","No known cause fits."]};
function sv(tag,attrs,parent){const e=document.createElementNS(NS,tag);for(const k in attrs)e.setAttribute(k,String(attrs[k]));if(parent)parent.appendChild(e);return e;}
function glyph(d,w){const s=sv("svg",{viewBox:"0 0 16 16","aria-hidden":"true"});sv("path",{d:d,fill:"none",stroke:"currentColor","stroke-width":w||2,"stroke-linecap":"round","stroke-linejoin":"round"},s);return s;}
function compact(n){n=+n||0;if(n>=1e6)return (n/1e6).toFixed(n>=1e7?0:1)+"M";if(n>=1e4)return Math.round(n/1e3)+"k";if(n>=1e3)return (n/1e3).toFixed(1)+"k";return String(n);}
function plural(n,w){return n+" "+w+(n===1?"":"s");}
function secs(s){s=+s||0;return s<10?s.toFixed(1)+"s":s<60?Math.round(s)+"s":fmtS(s);}
function dt(ts,o){return new Date(ts*1000).toLocaleString(LOC,o);}
const DAY={month:"short",day:"numeric"},HM={hour:"2-digit",minute:"2-digit"};
function when(ts){return dt(ts,DAY)+", "+dt(ts,HM);}
function bucketTitle(ts,unit){
 if(unit==="hour")return dt(ts,{weekday:"short"})+", "+dt(ts,HM);
 return (unit==="week"?"Week of ":dt(ts,{weekday:"short"})+", ")+dt(ts,DAY);}
function until(iso){const t=Date.parse(iso);if(!t)return "";let s=Math.round((t-Date.now())/1000);if(s<=0)return "resets now";
 const d=Math.floor(s/86400),h=Math.floor(s%86400/3600),m=Math.floor(s%3600/60);
 return "resets in "+(d?d+"d "+h+"h":h?h+"h "+m+"m":m+"m");}
function niceStep(v){const p=Math.pow(10,Math.floor(Math.log10(v)));const f=v/p;return (f<=1?1:f<=2?2:f<=5?5:10)*p;}
function logo(b){if(BK[b])return avatar(b);const a=el("div","av",(b||"?").slice(0,2));a.title=b;return a;}
function prettyName(b){return b==="swarm"?"Swarms":NAMES[BK[b]]||b;}
const span=()=>RANGES.find(r=>r[0]===DAYS)[2];
// A bar split into parts, each [value, colour]; `of` is what its full width stands for.
function bar(parts,of,cls){const b=el("div","bar"+(cls?" "+cls:""));
 for(const [v,col] of parts){if(!v)continue;const p=el("b");p.style.width=(100*v/of)+"%";p.style.background=col;b.appendChild(p);}
 return b;}
function empty(title,text,tall){const e=el("div","empty"+(tall?" tall":""));if(title)e.appendChild(el("b",null,title));e.appendChild(document.createTextNode(text));return e;}

function segment(){const s=$("seg");s.textContent="";
 RANGES.forEach(([n,label,long])=>{const b=el("button",null,label);b.type="button";b.setAttribute("aria-pressed",String(n===DAYS));
  b.title=b.ariaLabel="Last "+long;
  b.onclick=()=>{if(n===DAYS)return;DAYS=n;segment();load(true);s.querySelector("[aria-pressed=true]").focus();};s.appendChild(b);});}

// The change since the stretch before. `good` is the direction that is an improvement (1 or
// -1), or 0 where more is neither good nor bad.
function delta(change,text,good){
 const d=el("span","delta"+(!change||!good?"":Math.sign(change)===good?" good":" poor"));
 if(change)d.appendChild(glyph(change>0?"M8 13V3M3.5 7.5L8 3l4.5 4.5":"M8 3v10M3.5 8.5L8 13l4.5-4.5"));
 d.appendChild(el("span",null,change?text:"No change"));d.title="Against the "+span()+" before";
 d.appendChild(el("span","sr",change>0?" more":change<0?" less":""));return d;}

function renderHero(t,was,series){const h=$("hero"),n=t.calls;h.textContent="";
 h.append(el("div","lbl","Delegated calls"),el("div","big",n.toLocaleString(LOC)));
 const c=el("div","cmp");
 if(was&&was.calls){const p=Math.round(100*(n-was.calls)/was.calls);c.append(delta(p,Math.abs(p)+"%",0),el("span","vs","vs "+was.calls.toLocaleString(LOC)+" in the "+span()+" before"));}
 else c.appendChild(el("span","vs",was?"none in the "+span()+" before":"in the last "+span()));
 h.appendChild(c);
 if(!n)return;
 const B=series.buckets,top=B.reduce((a,b)=>b.calls>a.calls?b:a),busy=B.filter(b=>b.calls).length,u=series.unit,f=el("dl","facts");
 const fact=(k,v)=>{const r=el("div");r.append(el("dt",null,k),el("dd",null,v));f.appendChild(r);};
 fact("Busiest "+u,(u==="hour"?dt(top.start,HM):dt(top.start,DAY))+" · "+top.calls);
 fact("Active "+u+"s",busy+" of "+B.length);
 fact("Swarms",String(t.swarms||0));
 h.appendChild(f);}

function tile(id,label,val,d,b,foot){const c=$(id);c.textContent="";const v=el("div","val",val);if(d)v.appendChild(d);
 c.append(el("div","lbl",label),v,b,el("div","foot",foot));}
function renderTiles(t,was){
 const n=t.calls,old=was&&was.calls?was:null;
 const rate=n?100-t.error_rate:0,dr=old?rate-(100-old.error_rate):0;
 tile("kSuccess","Success rate",n?rate+"%":"–",n&&old?delta(dr,Math.abs(dr)+(Math.abs(dr)===1?" pt":" pts"),1):null,
  bar([[t.ok,"var(--ok)"],[t.errors,"var(--bad)"],[t.refused,"var(--none)"]],n||1,n?"gap":""),
  n?t.ok+" OK · "+t.errors+" failed"+(t.refused?" · "+t.refused+" refused":""):"Nothing to rate yet");
 const ds=old?Math.round(t.p50_s-old.p50_s):0;
 tile("kTime","Typical time",n?secs(t.p50_s):"–",n&&old?delta(ds,secs(Math.abs(ds)),-1):null,
  bar([[t.p50_s,"var(--ok)"],[t.p90_s-t.p50_s,"var(--soft)"]],t.p90_s||1,n?"gap":""),
  n?"Half of the calls end within this, nine in ten within "+secs(t.p90_s):"From the start of a call to its answer");
 const k=t.tokens||{},i=k.i||0,o=k.o||0;
 tile("kTokens","Tokens",i+o?compact(i+o):"–",null,bar([[i,"var(--soft)"],[o,"var(--ok)"]],i+o||1,i+o?"gap":""),
  i+o?compact(i)+" in · "+compact(o)+" out"+(k.c?" · "+compact(k.c)+" cached":"")+", where reported":"Shown where a backend reports them");}

function axisLabel(b,unit){return unit==="hour"?dt(b.start,HM):dt(b.start,DAY);}
const NOW={hour:"Now",day:"Today",week:"This week"};
function chartTable(B,unit){const w=el("div","tw"),t=el("table"),h=el("tr");
 [[unit[0].toUpperCase()+unit.slice(1),""],["Calls","n"],["OK","n"],["Failed","n"]].forEach(([x,c])=>h.appendChild(el("th",c||null,x)));t.appendChild(h);
 B.slice().reverse().filter(b=>b.calls).forEach(b=>{const r=el("tr","r");r.append(el("td",null,bucketTitle(b.start,unit)),el("td","n",String(b.calls)),el("td","n",String(b.ok)),el("td","n",String(b.err)));t.appendChild(r);});
 w.appendChild(t);w.style.maxHeight="232px";w.style.overflowY="auto";w.style.marginTop="10px";w.tabIndex=0;return w;}
function renderChart(series,fresh){
 const box=$("chart"),unit=series.unit,B=series.buckets||[];box.textContent="";box.className="chart"+(fresh?" fresh":"");
 const old=$("tip");if(old)old.remove();
 const total=B.reduce((a,b)=>a+b.calls,0);$("asTable").hidden=!total;
 if(!total){box.appendChild(empty("Nothing delegated in this range","Ask for something like “summarise these files with opencode” and it shows up here.",true));return;}
 if(TABLE){box.appendChild(chartTable(B,unit));return;}
 const W=Math.max(240,box.clientWidth||600),H=232,L=26,T=12,BM=24,ih=H-T-BM,iw=W-L;
 const peak=Math.max(...B.map(b=>b.calls)),step=Math.max(1,niceStep(peak/4)),max=step*Math.ceil(peak/step);
 const s=sv("svg",{viewBox:"0 0 "+W+" "+H,width:W,height:H,role:"img",tabindex:0,"aria-label":plural(total,"call")+" per "+unit+" over the last "+span()+". Use the arrow keys to read each "+unit+", or the Table button."},box);
 for(let v=0;v<=max+1e-9;v+=step){const y=T+ih-ih*v/max;
  sv("line",{class:"gl",x1:L,x2:W,y1:y,y2:y},s);
  sv("text",{class:"ax",x:L-9,y:y+3.5,"text-anchor":"end"},s).textContent=String(Math.round(v));}
 const colw=iw/B.length,bw=Math.max(2,Math.min(24,colw*.66)),every=Math.max(1,Math.ceil(58/colw)),r=Math.min(4,bw/2);
 const cap=(x,y,h)=>{const q=Math.min(r,h);return "M"+x+" "+(y+h)+"v"+-(h-q)+"q0 "+-q+" "+q+" "+-q+"h"+(bw-2*q)+"q"+q+" 0 "+q+" "+q+"v"+(h-q)+"z";};
 const tip=el("div","tip");tip.id="tip";tip.hidden=true;$("chartbox").appendChild(tip);
 const cols=[],tops=[];let on=-1;
 function pick(i){
  if(on>=0)cols[on].classList.remove("on");on=i;s.classList.toggle("any",i>=0);tip.hidden=i<0;if(i<0)return;
  const b=B[i];cols[i].classList.add("on");tip.textContent="";tip.appendChild(el("div","h",bucketTitle(b.start,unit)));
  const line=(v,t,col)=>{const l=el("div","l"),k=el("i");k.style.background=col;l.append(k,el("b",null,String(v)),el("span",null,t));tip.appendChild(l);};
  if(b.calls){line(b.ok,"OK","var(--ok)");if(b.err)line(b.err,"failed","var(--bad)");}else tip.appendChild(el("div","l","No calls"));
  const half=tip.offsetWidth/2;tip.style.left=Math.max(half,Math.min(W-half,L+colw*(i+.5)))+"px";tip.style.top=Math.max(tip.offsetHeight-12,tops[i])+"px";}
 B.forEach((b,i)=>{const g=sv("g",{class:"col"},s),x=L+colw*i,bx=x+(colw-bw)/2,base=T+ih;cols.push(g);
  sv("rect",{class:"hit",x:x,y:0,width:colw,height:H-BM,rx:6},g);
  // A 2px gap parts the failed calls from the rest; only the top of a column is rounded.
  const hok=ih*b.ok/max,her=ih*b.err/max,gap=b.ok&&b.err?2:0,m=sv("g",{class:"m"},g);m.style.animationDelay=(i*220/B.length)+"ms";
  if(b.err)sv("path",{class:"er",d:cap(bx,base-hok-her,Math.max(2,her-gap))},m);
  if(b.ok&&b.err)sv("rect",{class:"ok",x:bx,y:base-hok,width:bw,height:hok},m);
  else if(b.ok)sv("path",{class:"ok",d:cap(bx,base-hok,hok)},m);
  if(!b.calls)sv("rect",{class:"nil",x:x+colw/2-1.5,y:base-3,width:3,height:3,rx:1.5},m);
  tops.push(base-hok-her);
  const last=i===B.length-1;
  if(last||(B.length-1-i)%every===0&&x+colw/2>L+12)sv("text",{class:"ax"+(last?" now":""),x:last&&colw<54?W:x+colw/2,y:H-5,"text-anchor":last&&colw<54?"end":"middle"},s).textContent=last?NOW[unit]:axisLabel(b,unit);
  g.addEventListener("pointerenter",()=>pick(i));});
 s.addEventListener("pointerleave",()=>pick(-1));s.addEventListener("blur",()=>pick(-1));
 s.addEventListener("focus",()=>{if(on<0&&s.matches(":focus-visible"))pick(B.length-1);});
 s.addEventListener("keydown",e=>{const d={ArrowLeft:-1,ArrowRight:1}[e.key];if(e.key==="Escape"){pick(-1);return;}if(!d)return;e.preventDefault();
  pick(Math.max(0,Math.min(B.length-1,(on<0?B.length-1:on)+(on<0?0:d))));announce(tip.textContent);});}

function renderBackends(bk){const box=$("backends"),sw=(bk.swarm||{}).calls||0;box.textContent="";
 // A swarm is one call in the totals and has no backend of its own, so say where the rest went.
 $("bkaside").textContent="most used first"+(sw?" · "+plural(sw,"swarm")+" counted separately":"");
 const rows=Object.entries(bk).filter(([n])=>n!=="swarm").sort((a,b)=>b[1].calls-a[1].calls);
 if(!rows.length){box.appendChild(empty("","No backend calls in this range."));return;}
 const most=rows[0][1].calls,slow=Math.max(...rows.map(r=>r[1].p90_s||0),1),t=el("table"),h=el("tr");
 [["Backend",""],["Calls",""],["Success","n"],["Typical and slow (p50 – p90)","hide-sm"],["Tokens in / out","n hide-md"],["Last failure","hide-md"]].forEach(([x,c])=>h.appendChild(el("th",c||null,x)));
 t.appendChild(h);
 rows.forEach(([n,b])=>{const tr=el("tr","r"),cell=(c,...x)=>{const d=el("td",c||null);d.append(...x);tr.appendChild(d);return d;};
  const nm=el("div","bname");nm.append(logo(n),el("span",null,prettyName(n)));cell("",nm);
  const refused=b.refused||0,failed=b.err-refused,v=el("div","vol"),m=bar([[b.ok,"var(--ok)"],[failed,"var(--bad)"],[refused,"var(--none)"]],b.calls,"gap");
  m.style.width=Math.max(4,Math.round(130*b.calls/most))+"px";v.append(m,el("span",null,String(b.calls)));
  v.title=b.ok+" OK · "+failed+" failed"+(refused?" · "+refused+" refused":"");cell("",v);
  cell("n",(100-b.error_rate)+"%");
  const sp=el("div","span"),rail=el("div","rail"),seg=el("b"),dot=el("i"),p5=100*(b.p50_s||0)/slow,p9=100*(b.p90_s||0)/slow;
  seg.style.left=p5+"%";seg.style.width=(p9-p5)+"%";dot.style.left=p5+"%";rail.append(seg,dot);
  sp.append(rail,el("span",null,secs(b.p50_s)+" – "+secs(b.p90_s)));sp.title="Average "+secs(b.avg_s);cell("hide-sm",sp);
  const k=b.tokens||{};cell("n hide-md"+(k.i||k.o?"":" mut"),k.i||k.o?compact(k.i||0)+" / "+compact(k.o||0):"not reported");
  if(b.last_err)cell("hide-md",el("span","pill",(CAT[b.last_err.cat]||[b.last_err.cat])[0]),el("span","mut small hide-lg","  "+when(b.last_err.ts))).title=when(b.last_err.ts);
  else cell("hide-md mut","none");
  t.appendChild(tr);});
 box.appendChild(t);}

function renderWrong(bk){const box=$("wrong"),by={};box.textContent="";
 for(const [n,b] of Object.entries(bk))for(const [c,k] of Object.entries(b.cats||{})){const e=by[c]=by[c]||{n:0,who:[]};e.n+=k;e.who.push([n,k]);}
 const rows=Object.entries(by).sort((a,b)=>b[1].n-a[1].n);
 if(!rows.length){box.appendChild(empty("All clear","No call failed in this range."));return;}
 rows.slice(0,5).forEach(([c,e])=>{const [name,hint]=CAT[c]||[c,""],r=el("div","li"),a=el("div","a"),w=el("div","who");
  e.who.filter(x=>x[0]!=="swarm").sort((x,y)=>y[1]-x[1]).slice(0,4).forEach(([n,k])=>{const v=logo(n);v.title=prettyName(n)+": "+k;w.appendChild(v);});
  if(e.who.some(x=>x[0]==="swarm"))w.appendChild(el("span","mut small","in swarms"));
  a.append(el("span","t",name),w,el("span","c",String(e.n)));
  r.append(a,bar([[e.n,"var(--bad)"]],rows[0][1].n),el("div","s",hint));box.appendChild(r);});}

function renderSwarms(list,total){const box=$("swarms");box.textContent="";
 $("swaside").textContent=total>list.length?"newest "+list.length+" of "+total:"";
 if(!list.length){box.appendChild(empty("","No swarms in this range."));return;}
 list.forEach(r=>{const ok=r.workers_ok,all=r.workers,row=el("div","li"),a=el("div","a"),s=el("div","a s");
  a.appendChild(el("span","t",KIND[r.kind]||r.kind));
  if(all!==undefined){const p=el("div","pips");p.setAttribute("aria-hidden","true");for(let i=0;i<Math.min(all,12);i++)p.appendChild(el("i",i<(ok||0)?null:"x"));a.appendChild(p);}
  s.appendChild(el("span",null,when(r.ts)+" · "+secs((r.ms||0)/1000)+(all===undefined?"":" · "+(ok||0)+" of "+all+" OK")));
  if(r.run){const path="~/.agent-intern/runs/"+r.run,b=el("button","lk","Copy path");b.type="button";b.style.marginLeft="auto";b.title="Long answers saved in "+path;b.onclick=()=>copyText(path,b);s.appendChild(b);}
  row.append(a,s);box.appendChild(row);});}

function renderQuota(q){const box=$("quota");box.textContent="";
 if(q===undefined){const w=el("div","upd");w.append(el("span","ring"),el("span",null,"Reading agy’s quota…"));box.appendChild(w);return;}
 if(!q||!q.length){box.appendChild(empty("","Not available: Antigravity is not enabled here, or this agy cannot report its quota."));return;}
 q.forEach(f=>{box.appendChild(el("div","fam",f.family));
  f.limits.forEach(l=>{const r=el("div","q"),a=el("div","a"),v=l.left,known=typeof v==="number";
   a.append(el("span","t",l.name),el("span","p",known?v+"%":l.text));if(known)a.appendChild(el("span","mut small","left"));r.appendChild(a);
   if(known){const c=v>50?"--g":v>20?"--a":"--r",m=bar([[Math.max(0,Math.min(100,v)),"rgb(var("+c+"))"]],100);m.style.background="rgb(var("+c+")/.16)";r.appendChild(m);}
   if(l.resets)r.appendChild(el("div","mut small",until(l.resets)));
   box.appendChild(r);});});}

function render(d,fresh){LAST=d;
 const note=$("note");note.textContent="";if(d.recording)note.appendChild(el("div","note","Note: "+d.recording));
 const s=d.summary,series=s.series||{unit:"day",buckets:[]};
 renderHero(s.totals,d.previous,series);renderTiles(s.totals,d.previous);renderChart(series,fresh);
 renderBackends(s.backends);renderWrong(s.backends);renderSwarms(s.swarms,s.totals.swarms);}

function stamp(busy){const u=$("upd");u.textContent="";
 if(busy){u.append(el("span","ring"),el("span",null,"Loading…"));return;}
 u.appendChild(el("span",null,"Updated "+new Date().toLocaleTimeString(LOC,HM)));}

// `asked`: the first load or a new range. The refresh every minute changes the numbers in
// place, without fading the page or growing the columns again.
async function load(asked){const my=++SEQ;if(asked){$("main").classList.add("busy");stamp(true);}
 try{history.replaceState(null,"","?days="+DAYS+"&k="+K);}catch(e){}
 try{const r=await fetch("/stats.json?days="+DAYS+"&k="+K,{cache:"no-store"});
  if(!r.ok)throw new Error("HTTP "+r.status);const d=await r.json();if(my!==SEQ)return;render(d,asked);stamp(false);}
 catch(e){if(my!==SEQ)return;$("upd").textContent="Could not load the statistics ("+e.message+")";}
 finally{if(my===SEQ)$("main").classList.remove("busy");}}

async function loadQuota(){renderQuota(undefined);
 try{const r=await fetch("/stats/quota.json?k="+K,{cache:"no-store"});if(!r.ok)throw new Error();renderQuota((await r.json()).quota);}
 catch(e){renderQuota(null);}}

function redraw(){if(LAST)renderChart(LAST.summary.series||{unit:"day",buckets:[]},false);}
$("asTable").onclick=()=>{TABLE=!TABLE;$("asTable").textContent=TABLE?"Chart":"Table";redraw();};
let RZ=0;addEventListener("resize",()=>{clearTimeout(RZ);RZ=setTimeout(redraw,120);});
setInterval(()=>{if(!document.hidden)load(false);},60000);
$("logo").appendChild(glyph("M3.5 13V8.5M8 13V3M12.5 13V6"));
segment();load(true);loadQuota();
</script></body></html>
"""

PAGE = _PAGE.replace("__BASE_CSS__", watch_ui.BASE_CSS).replace("__BASE_JS__", watch_ui.BASE_JS)
