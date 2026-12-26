(function(){
var root=document.getElementById("next24h");if(!root)return;
var $=function(id){return document.getElementById(id);};
function num(v,d){return v.toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});}
function digits(v){return v>=1000?0:v>=100?1:v>=1?2:4;}
function money(v){return num(v,digits(v));}
function pc(v){return num(v,1)+"\u00a0%";}
var MON="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
function day(s){return +s.slice(8,10)+" "+MON[+s.slice(5,7)-1];}
function when(s){return day(s)+", "+s.slice(11,16)+" UTC";}
function ms(s){return Date.parse(s.replace(" ","T")+":00Z");}
function esc(s){return String(s).replace(/[&<>"']/g,function(c){return "&#"+c.charCodeAt(0)+";";});}
function el(t,a,txt){var e=document.createElementNS("http://www.w3.org/2000/svg",t);for(var k in a)e.setAttribute(k,a[k]);if(txt!=null)e.textContent=txt;return e;}
function inside(p){return p.range>=p.lo&&p.range<=p.hi;}
function of(list){return list.filter(inside).length+" of "+list.length;}
var D,cur;

// circle: inside the forecast, diamond: outside; filled: published in advance, hollow: recalculated afterwards
function mark(x,y,p){
  var ok=inside(p),c=ok?(p.live?"var(--blue)":"var(--sub)"):"var(--s2)";
  var a=p.live?{fill:c,stroke:"var(--paper)","stroke-width":2}:{fill:"var(--paper)",stroke:c,"stroke-width":2};
  if(ok){a.cx=x;a.cy=y;a.r=p.live?4.5:3.5;return el("circle",a);}
  var s=p.live?6.5:5;a.d="M"+x+" "+(y-s)+"l"+s+" "+s+"l-"+s+" "+s+"l-"+s+" -"+s+"z";return el("path",a);
}
function draw(){
  var c=cur,plot=$("n24plot"),old=plot.querySelector("svg");if(old)old.remove();
  var pts=c.past.concat([{day:D.start_utc.slice(0,10),lo:c.lo,hi:c.hi,now:true}]);
  var W=Math.max(280,plot.clientWidth||600),H=W<500?230:270,ml=42,mr=4,mt=12,mb=26,top=0;
  pts.forEach(function(p){top=Math.max(top,p.hi,p.range||0);});
  var step=[1,2,5,10,20,50].filter(function(s){return top/s<=5.2;})[0]||100;top=Math.ceil(top*1.02/step)*step;
  var slot=(W-ml-mr)/pts.length,x=function(i){return ml+slot*(i+.5);},y=function(v){return mt+(1-v/top)*(H-mt-mb);};
  var n=c.past.length;
  var svg=el("svg",{viewBox:"0 0 "+W+" "+H,role:"img","aria-label":c.coin+": forecast and actual range for the last "+n+" days. "+of(c.past)+" inside the forecast. The same days are in the table below."});
  for(var v=0;v<=top+1e-9;v+=step){svg.appendChild(el("line",{x1:ml,x2:W-mr,y1:y(v),y2:y(v),stroke:v?"var(--thin)":"var(--rule)"}));
    svg.appendChild(el("text",{x:ml-8,y:y(v)+4,"text-anchor":"end"},v+" %"));}
  var hover=el("rect",{y:mt,height:H-mt-mb,width:slot,fill:"var(--shade)",visibility:"hidden"});svg.appendChild(hover);
  var bw=Math.min(16,slot-3);
  pts.forEach(function(p,i){
    svg.appendChild(el("rect",{x:x(i)-bw/2,width:bw,y:y(p.hi),height:Math.max(2,y(p.lo)-y(p.hi)),rx:Math.min(4,bw/2),fill:p.now?"var(--blue)":p.live?"var(--sky)":"var(--rule)"}));
    if((n-i)%7===0&&(i||n<28))svg.appendChild(el("text",{x:x(i)+(p.now?slot/2:0),y:H-7,"text-anchor":p.now?"end":"middle"},p.now?"now":day(p.day)));
  });
  pts.forEach(function(p,i){if(!p.now)svg.appendChild(mark(x(i),y(p.range),p));});
  plot.insertBefore(svg,plot.firstChild);
  var tip=$("n24tip");
  function move(e){var r=svg.getBoundingClientRect(),i=Math.max(0,Math.min(pts.length-1,Math.floor(((e.clientX-r.left)*W/r.width-ml)/slot))),p=pts[i];
    hover.setAttribute("x",ml+slot*i);hover.setAttribute("visibility","visible");
    tip.innerHTML="<b>"+(p.now?"Next 24 hours":"From "+day(p.day))+"</b><br>Forecast "+num(p.lo,1)+" to "+pc(p.hi)+(p.now?"":"<br>Moved "+pc(p.range)+(inside(p)?"":p.range>p.hi?", more than forecast":", less than forecast")+"<br>"+(p.live?"Published in advance":"Recalculated afterwards"));
    tip.style.display="block";var px=x(i)*r.width/W,l=px+14;if(l+tip.offsetWidth>r.width)l=px-tip.offsetWidth-14;tip.style.left=Math.max(0,l)+"px";}
  function out(){hover.setAttribute("visibility","hidden");tip.style.display="none";}
  svg.addEventListener("pointermove",move);svg.addEventListener("pointerdown",move);svg.addEventListener("pointerleave",out);
}

// the edge counted from the visitor's own entry price
function plan(){
  var side=document.querySelector('input[name="n24side"]:checked').value,raw=$("n24entry").value.replace(/\s/g,"");
  if(raw.indexOf(".")>=0||/^[1-9]\d{0,2}(,\d{3})+$/.test(raw))raw=raw.replace(/,/g,"");else raw=raw.replace(",",".");
  var entry=/^\d+(\.\d+)?$/.test(raw)?+raw:NaN,ok=entry>0&&isFinite(entry),dist=side==="long"?cur.long:cur.short;
  var edge=+(entry*(1+(side==="long"?-1:1)*dist/100)).toPrecision(6);
  $("n24entry").setAttribute("aria-invalid",String(!ok));
  $("n24edge").textContent=ok?pc(dist)+(side==="long"?" below":" above")+" your entry is "+edge.toLocaleString("en-US",{maximumFractionDigits:edge>=1000?1:edge>=1?3:5})+" USDT.":"Enter a price, for example "+cur.price+".";
  var go=$("n24go");go.setAttribute("aria-disabled",String(!ok));
  if(ok)go.href="../tools/#coin="+encodeURIComponent(cur.coin)+"&entry="+entry+"&stop="+edge+"&fee=0.05&slip=0.03&from=edge";else go.removeAttribute("href");
}
function show(name){
  cur=D.coins.filter(function(c){return c.coin===name;})[0]||D.coins[0];var c=cur,h=c.history,r=c.record;
  [].forEach.call($("n24coins").children,function(b){b.setAttribute("aria-pressed",String(b.dataset.c===c.coin));});
  $("n24range").textContent=num(c.lo,1)+" to "+pc(c.hi);
  $("n24mid").textContent=pc(c.mid)+", about "+money(c.price*c.mid/100)+" USDT";
  $("n24down").textContent="\u2212"+pc(c.long);$("n24downp").textContent=money(c.price*(1-c.long/100));
  $("n24up").textContent="+"+pc(c.short);$("n24upp").textContent=money(c.price*(1+c.short/100));
  [].forEach.call(root.querySelectorAll(".n24-start"),function(e){e.textContent=money(c.price);});
  $("n24downh").textContent=h?c.coin+" reached it on "+pc(h.long_pct)+" of days in 2024 to 2026.":"";
  $("n24uph").textContent=h?c.coin+" reached it on "+pc(h.short_pct)+" of days in 2024 to 2026.":"";
  $("n24entry").value=c.price;plan();
  $("n24cap").textContent="How the forecast has worked for "+c.coin;
  $("n24score").innerHTML=(h?"<div><b>"+pc(h.in_band_pct)+"</b>inside, 2024 to 2026<br>aim: 80 %</div>":"")+
    "<div><b>"+of(c.past)+"</b>inside, last "+c.past.length+" days<br>shown in the chart</div>"+
    "<div><b>"+(r.scored?r.in_band+" of "+r.scored:"None yet")+"</b>"+(r.scored?"inside, published in advance<br>and finished":"published in advance<br>and finished")+"</div>";
  $("n24days").innerHTML=c.past.slice().reverse().map(function(p){return "<tr><td>"+day(p.day)+'</td><td class="num">'+num(p.lo,1)+" to "+pc(p.hi)+'</td><td class="num">'+pc(p.range)+"</td><td>"+(inside(p)?"Inside":p.range>p.hi?"More":"Less")+"</td><td>"+(p.live?"Published":"Recalculated")+"</td></tr>";}).join("");
  draw();
}
function clock(){
  var left=ms(D.end_utc)-Date.now(),w=$("n24late"),hours=Math.floor(left/3600000);
  $("n24when").textContent=(left>0?"Valid until ":"Ended ")+when(D.end_utc)+(left>0?hours>=1&&hours<24?", "+hours+(hours===1?" hour":" hours")+" left.":".":".");
  w.hidden=left>0;
  if(left<=0)w.textContent="This forecast has ended and the next one has not arrived yet. Do not plan with these numbers.";
}
fetch("data/next24h.json",{cache:"no-store"}).then(function(r){return r.ok?r.json():null;}).catch(function(){return null;}).then(function(d){
  if(!d||!d.coins||!d.coins.length)return;
  D=d;root.hidden=false;clock();setInterval(clock,60000);
  $("n24coins").innerHTML=d.coins.map(function(c){return '<button type="button" data-c="'+esc(c.coin)+'" aria-pressed="false">'+esc(c.coin)+"</button>";}).join("");
  $("n24coins").addEventListener("click",function(e){var b=e.target.closest("button");if(b)show(b.dataset.c);});
  $("n24compare").querySelector("summary").textContent="Compare all "+d.coins.length+" coins";
  $("n24all").innerHTML=d.coins.map(function(c){
    return "<tr><td>"+esc(c.coin)+'</td><td class="num">'+money(c.price)+'</td><td class="num">'+num(c.lo,1)+" to "+pc(c.hi)+'</td><td class="num">\u2212'+pc(c.long)+'</td><td class="num">+'+pc(c.short)+'</td><td class="num">'+(c.history?pc(c.history.in_band_pct):"")+'</td><td class="num">'+of(c.past)+"</td></tr>";}).join("");
  var k=d.check,r=d.record;
  $("n24checkt").textContent="Checked on "+num(k.windows,0)+" past forecasts for "+k.coins+" coins, 2024 to 2026: "+pc(k.in_band_pct)+" landed inside the range, with an aim of 80 %. The result differs from coin to coin.";
  $("n24livet").textContent=r.scored?"Published in advance and finished so far, all coins: "+num(r.scored,0)+". Inside: "+num(r.in_band,0)+".":"No forecast published in advance has finished yet.";
  $("n24form").addEventListener("input",plan);
  $("n24form").addEventListener("submit",function(e){e.preventDefault();plan();$("n24go").click();});
  show((new URLSearchParams(location.search).get("coin")||"").toUpperCase());
  var t;window.addEventListener("resize",function(){clearTimeout(t);t=setTimeout(draw,120);});
});
})();
