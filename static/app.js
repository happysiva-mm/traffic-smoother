const $=id=>document.getElementById(id),fmt=new Intl.NumberFormat("en-IN");
const color={clear:"#57c995",moving:"#a3c87c",heavy:"#f5ac55",severe:"#ff6471"};let selected="";
const trips={
 silk:[{name:"Hosur Road",roads:["silk","electronic"],km:15},{name:"Via BTM Layout",roads:["silk","btm","electronic"],km:19}],
 hsr:[{name:"Outer Ring Road",roads:["hsr","bellandur","marathahalli","krpuram"],km:29},{name:"Inner corridor",roads:["hsr","mg","indiranagar","krpuram"],km:33}],
 hebbal:[{name:"Bellary Road",roads:["hebbal","mg"],km:12},{name:"Central corridor",roads:["hebbal","mg","indiranagar"],km:16}]
};
function draw(d,target){
 const p=d.roads,paths=d.links.map(pair=>{let a=p[pair[0]],b=p[pair[1]];return '<path class="under" d="M'+a.x+' '+a.y+' L'+b.x+' '+b.y+'"/><path class="road" d="M'+a.x+' '+a.y+' L'+b.x+' '+b.y+'"/>'}).join("");
 const nodes=p.map(r=>'<g class="node" data-id="'+r.id+'"><circle class="halo" cx="'+r.x+'" cy="'+r.y+'" r="17" fill="'+color[r.level]+'"/><circle cx="'+r.x+'" cy="'+r.y+'" r="6" fill="'+color[r.level]+'"/><text x="'+(r.x+14)+'" y="'+(r.y-7)+'">'+r.name+'</text><text class="speed" x="'+(r.x+14)+'" y="'+(r.y+10)+'">'+r.speed+' km/h</text></g>').join("");
 $(target).innerHTML='<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#1d2a36"/></pattern></defs><rect width="1000" height="600" fill="url(#grid)"/>'+paths+nodes;
 document.querySelectorAll("#"+target+" .node").forEach(n=>n.onclick=()=>{selected=n.dataset.id;document.querySelectorAll("tr").forEach(tr=>tr.classList.toggle("selected",tr.dataset.id===selected))});
}
function routeCards(d){
 const options=trips[$("journey").value].map(t=>{let secs=0;for(const id of t.roads){let r=d.roads.find(x=>x.id===id);secs+=r?60/r.speed:0}
 return {name:t.name,km:t.km,minutes:Math.round(secs*t.km/t.roads.length)};}).sort((a,b)=>a.minutes-b.minutes);
 $("routes").innerHTML=options.map((r,i)=>'<div class="route '+(i===0?"recommended":"")+'"><div><strong>'+r.name+'</strong><small>'+(i===0?"LOWER ESTIMATED TIME":"ALTERNATE OPTION")+'</small></div><b>'+r.minutes+' <i>min</i></b><span>'+r.km+' km · simulated estimate</span></div>').join("");
}
function render(d){
 $("clock").textContent=String(d.hour).padStart(2,"0")+":"+String(d.tick*5%60).padStart(2,"0");
 $("pub-avg").textContent=d.average;$("pub-pinches").textContent=d.pinches;$("pub-worst").textContent=d.worst;
 $("public-updated").textContent="SYNTHETIC INTERVAL "+d.tick+" · "+new Date(d.updated).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit",timeZone:"UTC"})+" UTC";
 $("public-rows").innerHTML=d.roads.slice().sort((a,b)=>a.speed-b.speed).map(r=>'<tr data-id="'+r.id+'" class="'+(selected===r.id?"selected":"")+'"><td><b>'+r.name+'</b></td><td>'+r.corridor+'</td><td>'+r.speed+' km/h</td><td><i class="status '+r.level+'">● '+r.level+'</i></td></tr>').join("");
 routeCards(d);draw(d,"public-map");
 $("avg").textContent=d.average;$("pinches").textContent=d.pinches;$("flow").textContent=fmt.format(d.flow);$("worst").textContent=d.worst;
 $("updated").textContent="SIMULATED INTERVAL "+d.tick+" · "+new Date(d.updated).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit",timeZone:"UTC"})+" UTC";
 $("rows").innerHTML=d.roads.slice().sort((a,b)=>a.speed-b.speed).map(r=>'<tr data-id="'+r.id+'" class="'+(selected===r.id?"selected":"")+'"><td><b>'+r.name+'</b></td><td>'+r.corridor+'</td><td>'+r.speed+' km/h</td><td>'+fmt.format(r.queue)+' m</td><td>'+fmt.format(r.flow)+'</td><td><i class="status '+r.level+'">● '+r.level+'</i></td></tr>').join("");
 $("actions").innerHTML=d.actions.length?d.actions.map((a,i)=>'<div class="action"><b>0'+(i+1)+'</b><div class="action-body"><strong>'+a.name+' · '+a.corridor+'</strong><p>'+a.speed+' km/h · estimated queue '+fmt.format(a.queue)+' m</p><p class="trend '+a.trend+'">'+(a.trend==="worsening"?"Queue building":a.trend==="improving"?"Conditions easing":"Conditions steady")+(a.speed_change===0?"":" · speed "+(a.speed_change>0?"up ":"down ")+Math.abs(a.speed_change)+" km/h since last interval")+'</p><p class="impact"><b>Potential impact</b> '+a.impact+'</p><label>Options to review</label><ol>'+a.options.map(x=>'<li>'+x+'</li>').join("")+'</ol></div></div>').join(""):'<p class="empty">No heavy pinch points in this interval. Keep monitoring.</p>';
 $("count").textContent=d.actions.length;draw(d,"map");
 document.querySelectorAll("#rows tr").forEach(tr=>tr.onclick=()=>{selected=tr.dataset.id;render(d)});
 document.querySelectorAll("#public-rows tr").forEach(tr=>tr.onclick=()=>{selected=tr.dataset.id;document.querySelectorAll("tr").forEach(row=>row.classList.toggle("selected",row.dataset.id===selected))});
}
async function load(path,method){const r=await fetch(path,{method:method||"GET"});render(await r.json())}
document.querySelectorAll(".mode").forEach(b=>b.onclick=()=>{document.querySelectorAll(".mode").forEach(x=>x.classList.toggle("active",x===b));$("public-view").hidden=b.dataset.mode!=="public";$("officials-view").hidden=b.dataset.mode!=="officials"});
if(new URLSearchParams(window.location.search).get("mode")==="officials")document.querySelector('.mode[data-mode="officials"]').click();
$("advance").onclick=()=>load("/api/advance","POST");$("public-advance").onclick=()=>load("/api/advance","POST");
$("journey").onchange=()=>load("/api/state");load("/api/state");
