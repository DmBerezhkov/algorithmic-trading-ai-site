(function(){
var root=document.getElementById("next24h");if(!root)return;
var $=function(id){return document.getElementById(id);};
function num(v,d){return v.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});}
function money(v){return num(v,v>=1000?0:v>=100?1:v>=1?2:4);}
function pc(v){return num(v,1)+" %";}
var MON="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
function day(s){return +s.slice(8,10)+" "+MON[+s.slice(5,7)-1];}
function when(s){return day(s)+", "+s.slice(11,16);}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return "&#"+c.charCodeAt(0)+";";});}
function el(t,a,txt){var e=document.createElementNS("http://www.w3.org/2000/svg",t);for(var k in a)e.setAttribute(k,a[k]);if(txt!=null)e.textContent=txt;return e;}
function inside(p){return p.range>=p.lo&&p.range<=p.hi;}
var D,cur;

function mark(x,y,ok){ // circle: inside the forecast, diamond: outside
  return ok?el("circle",{cx:x,cy:y,r:4.5,fill:"var(--blue)",stroke:"var(--paper)","stroke-width":2})
    :el("path",{d:"M"+x+" "+(y-6.5)+"l6.5 6.5l-6.5 6.5l-6.5-6.5z",fill:"var(--s2)",stroke:"var(--paper)","stroke-width":2});
}
function draw(){
  var c=cur,plot=$("n24plot"),old=plot.querySelector("svg");if(old)old.remove();
  var pts=c.past.concat([{day:D.start_utc.slice(0,10),lo:c.lo,hi:c.hi,now:true}]);
  var W=Math.max(300,plot.clientWidth||600),H=W<500?230:280,ml=42,mr=4,mt=12,mb=26,top=0;
  pts.forEach(function(p){top=Math.max(top,p.hi,p.range||0);});
  var step=[1,2,5,10,20,50].filter(function(s){return top/s<=5.2;})[0]||100;top=Math.ceil(top*1.02/step)*step;
  var slot=(W-ml-mr)/pts.length,x=function(i){return ml+slot*(i+.5);},y=function(v){return mt+(1-v/top)*(H-mt-mb);};
  var n=c.past.length,ok=c.past.filter(inside).length;
  var svg=el("svg",{viewBox:"0 0 "+W+" "+H,role:"img","aria-label":c.coin+": forecast range and actual range for the last "+n+" days. "+ok+" of "+n+" inside the forecast."});
  for(var v=0;v<=top+1e-9;v+=step){svg.appendChild(el("line",{x1:ml,x2:W-mr,y1:y(v),y2:y(v),stroke:v?"var(--thin)":"var(--rule)"}));
    svg.appendChild(el("text",{x:ml-8,y:y(v)+4,"text-anchor":"end"},v+" %"));}
  var hover=el("rect",{y:mt,height:H-mt-mb,width:slot,fill:"var(--shade)",visibility:"hidden"});svg.appendChild(hover);
  var bw=Math.min(16,slot-3);
  pts.forEach(function(p,i){
    svg.appendChild(el("rect",{x:x(i)-bw/2,width:bw,y:y(p.hi),height:Math.max(2,y(p.lo)-y(p.hi)),rx:Math.min(4,bw/2),fill:p.now?"var(--blue)":"var(--sky)"}));
    if((n-i)%7===0&&(i||n<28))svg.appendChild(el("text",{x:x(i),y:H-7,"text-anchor":p.now?"end":"middle",dx:p.now?slot/2:0},p.now?"now":day(p.day)));
  });
  pts.forEach(function(p,i){if(!p.now)svg.appendChild(mark(x(i),y(p.range),inside(p)));});
  plot.insertBefore(svg,plot.firstChild);
  var tip=$("n24tip");
  function move(e){var r=svg.getBoundingClientRect(),i=Math.max(0,Math.min(pts.length-1,Math.floor(((e.clientX-r.left)*W/r.width-ml)/slot))),p=pts[i];
    hover.setAttribute("x",ml+slot*i);hover.setAttribute("visibility","visible");
    tip.innerHTML="<b>"+(p.now?"Next 24 hours":"From "+day(p.day))+"</b><br>Forecast "+num(p.lo,1)+" to "+pc(p.hi)+(p.now?"":"<br>Moved "+pc(p.range)+(inside(p)?"":p.range>p.hi?", more than forecast":", less than forecast")+(p.live?"":"<br>Recalculated"));
    tip.style.display="block";var px=x(i)*r.width/W,l=px+14;if(l+tip.offsetWidth>r.width)l=px-tip.offsetWidth-14;tip.style.left=Math.max(0,l)+"px";}
  function out(){hover.setAttribute("visibility","hidden");tip.style.display="none";}
  svg.addEventListener("pointermove",move);svg.addEventListener("pointerdown",move);svg.addEventListener("pointerleave",out);
}
function show(name){
  cur=D.coins.filter(function(c){return c.coin===name;})[0]||D.coins[0];var c=cur;
  [].forEach.call($("n24coins").children,function(b){b.setAttribute("aria-pressed",String(b.dataset.c===c.coin));});
  $("n24say").innerHTML=esc(c.coin)+' is likely to cover <span class="n24-big">'+num(c.lo,1)+" to "+pc(c.hi)+'</span> from its lowest to its highest price. The most typical move is '+pc(c.mid)+", about "+money(c.price*c.mid/100)+" USDT.";
  $("n24down").textContent=pc(c.long);$("n24downp").textContent=money(c.price*(1-c.long/100));
  $("n24up").textContent=pc(c.short);$("n24upp").textContent=money(c.price*(1+c.short/100));
  $("n24size").href="../tools/?coin="+encodeURIComponent(c.coin)+"&entry="+c.price+"&stop="+(+(c.price*(1-c.long/100)).toPrecision(6))+"&fee=0.05&slip=0.03";
  $("n24size").textContent="Open the calculator for "+c.coin;
  var n=c.past.length,ok=c.past.filter(inside).length,live=c.past.filter(function(p){return p.live;}).length;
  $("n24cap").textContent=c.coin+", last "+n+" days: "+ok+" of "+n+" inside the forecast";
  $("n24src").textContent=live===n?"Every forecast was published before its 24 hours began.":live?"The last "+live+" were published before their 24 hours began. Earlier days are recalculated from the data known at the time.":"Recalculated from the data known before each day. Published forecasts replace these days one by one.";
  $("n24days").innerHTML=c.past.slice().reverse().map(function(p){return "<tr><td>"+day(p.day)+'</td><td class="num">'+num(p.lo,1)+" to "+pc(p.hi)+'</td><td class="num">'+pc(p.range)+"</td><td>"+(inside(p)?"Inside":p.range>p.hi?"More":"Less")+"</td><td>"+(p.live?"Published":"Recalculated")+"</td></tr>";}).join("");
  draw();
}
fetch("data/next24h.json",{cache:"no-store"}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;}).then(function(d){
  if(!d||!d.coins||!d.coins.length)return;
  D=d;root.hidden=false;
  $("n24when").textContent="From "+when(d.start_utc)+" to "+when(d.end_utc)+" UTC";
  if(Date.now()-Date.parse(d.start_utc.replace(" ","T")+":00Z")>12*3600*1000){var w=$("n24late");w.hidden=false;w.textContent="This forecast started more than 12 hours ago and the next one is late. Treat it as out of date.";}
  $("n24coins").innerHTML=d.coins.map(function(c){return '<button type="button" data-c="'+esc(c.coin)+'" aria-pressed="false">'+esc(c.coin)+"</button>";}).join("");
  $("n24coins").addEventListener("click",function(e){var b=e.target.closest("button");if(b)show(b.dataset.c);});
  $("n24all").innerHTML=d.coins.map(function(c){var p=c.past[c.past.length-1];
    return "<tr><td>"+esc(c.coin)+'</td><td class="num">'+money(c.price)+'</td><td class="num">'+pc(c.mid)+'</td><td class="num">'+num(c.lo,1)+" to "+pc(c.hi)+'</td><td class="num">'+pc(c.long)+'</td><td class="num">'+pc(c.short)+'</td><td class="num">'+(p?pc(p.range)+(inside(p)?", inside":p.range>p.hi?", more":", less"):"")+"</td></tr>";}).join("");
  var k=d.check,r=d.record;
  $("n24check").textContent=num(k.in_band_pct,1)+" % inside";
  $("n24checkt").textContent="Checked on history: "+num(k.windows,0)+" forecasts for "+k.coins+" coins, 2024 to 2026, with settings fixed on earlier years. The aim was 80 %. For Bitcoin alone it was 75 %.";
  $("n24live").textContent=r.scored?r.in_band+" of "+num(r.scored,0)+" inside":"First results soon";
  $("n24livet").textContent="Live record"+(r.since?" since "+day(r.since)+" "+r.since.slice(0,4):"")+": one forecast a day per coin, saved before its 24 hours begin. Misses stay in.";
  var want=new URLSearchParams(location.search).get("coin");show((want||"").toUpperCase());
  var t;window.addEventListener("resize",function(){clearTimeout(t);t=setTimeout(draw,120);});
});
})();
