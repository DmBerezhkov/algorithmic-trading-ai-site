"""Builds the /guides/ pages of the site from the content below."""
import json, pathlib, html

SITE = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://dmberezhkov.github.io/algorithmic-trading-ai-site/"
UPDATED = "2026-12-19"

CSS = """
main.article{max-width:712px}
.article .lead{font-size:1.25rem;line-height:1.55;margin:16px 0 26px}
.article h1{margin-top:4px}
.article h2{margin:38px 0 12px}
.prose{font-size:1.125rem;line-height:1.7}
.prose p{margin:0 0 18px;text-wrap:pretty}
.prose .tw table{font-size:1rem}
.prose .cta{margin:14px 0 6px}
.crumb{display:flex;align-items:center;flex-wrap:wrap;justify-content:space-between;gap:4px 16px;color:var(--muted);font-size:.9375rem;font-weight:510}
.crumb a{display:inline-flex;align-items:center;gap:8px;font-weight:620;text-decoration:none;padding:6px 0}
.crumb a:hover{text-decoration:underline}
.further{display:flex;justify-content:space-between;gap:12px 24px;flex-wrap:wrap;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);padding:18px 0;font-size:1rem;font-weight:590}
.further a{text-decoration:none}.further a:hover{text-decoration:underline}
.further a:last-child{text-align:right;margin-left:auto;max-width:70%}
.g-hero{display:grid;grid-template-columns:minmax(0,1fr) 33%;align-items:center;gap:24px}
.g-hero svg{width:100%;height:auto;max-width:330px;justify-self:end;overflow:visible}
@media (max-width:760px){.g-hero{grid-template-columns:1fr}.g-hero svg{display:none}}
.tabs{display:flex;gap:6px 38px;flex-wrap:wrap;border-bottom:1px solid var(--rule);margin-top:34px}
.tabs a{display:flex;align-items:center;gap:9px;padding:12px 0 15px;position:relative;color:var(--sub);font-size:1.0625rem;font-weight:560;text-decoration:none;letter-spacing:-.012em}
.tabs a:hover{color:var(--blue)}
.tabs .tiny{display:none}
@media (max-width:520px){.tabs .tiny{display:inline}.tabs .full{display:none}}
.tabs a[aria-current]{color:var(--blue);font-weight:680}
.tabs a[aria-current]:after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:3px;background:var(--blue)}
.count{color:var(--sub);background:var(--shade);border-radius:6px;padding:1px 7px;font-size:.875rem;font-weight:620}
[aria-current] .count{color:var(--blue);background:var(--pale)}
.cat+.cat{margin-top:0}
.cat h2.cat-title{font-size:1.125rem;color:var(--sub);margin:28px 0 0}
.js .cat h2.cat-title{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.posts{list-style:none;margin:0;padding:0}
.posts li{border-bottom:1px solid var(--thin);margin:0}
.glink{display:grid;align-items:center;grid-template-columns:64px minmax(0,1fr) 28px;gap:24px;position:relative;text-decoration:none;padding:24px 4px}
.glink:before{content:"";position:absolute;inset:-1px -14px;z-index:-1;border-radius:10px}
.glink:hover:before{background:var(--hover)}
.glink h3{font-size:1.375rem;font-weight:660;line-height:1.3;letter-spacing:-.022em;margin:0 0 5px}
.glink:hover h3{color:var(--blue)}
.glink p{color:var(--sub);font-size:1.0625rem;line-height:1.5;margin:0}
.glink .pict{width:100%;height:auto;color:var(--blue)}
.glink .go{justify-self:end;color:var(--blue);transition:transform .15s}
.glink:hover .go{transform:translateX(3px)}
@media (max-width:560px){.glink{grid-template-columns:minmax(0,1fr) 22px;gap:12px;padding:20px 0}.glink .pict{display:none}.glink h3{font-size:1.1875rem}.glink p{font-size:1rem}.tabs{gap:6px 22px}.tabs a{font-size:.9375rem}}
.sim{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:flex-end}
.sim label{display:grid;gap:4px;font-size:.9375rem;color:var(--sub);margin-bottom:12px;flex:1 1 150px}
.sim #simOut{flex-basis:100%;margin:12px 0 0}
.sim #simOut:empty{display:none}
.sim input{font:inherit;font-size:16px;padding:9px 11px;border:1px solid var(--rule);border-radius:8px;background:var(--paper);color:var(--ink);width:100%}
.sim button{cursor:pointer;margin-bottom:12px}
"""

GUIDES = [
 dict(slug="position-size", cat="risk",
  title="How to size a crypto position when fees and slippage count",
  short="Position size from your risk budget and stop, and why the real loss at the stop is bigger than planned.",
  desc="Step-by-step position sizing for crypto futures: risk amount, stop distance, size and leverage, plus how fees and slippage change the real loss at the stop. Worked examples.",
  body="""
<p class="lead">Position size answers one question: how many coins can you buy so that, if the stop is hit, you lose only the amount you decided to risk?</p>

<h2>The formula</h2>
<div class="f">risk amount   = balance × risk %
stop distance = |entry − stop|
size          = risk amount ÷ stop distance
position value = size × entry
leverage needed = position value ÷ balance</div>
<p>Leverage appears only in the last line, as a result. It never feeds into the size: your risk is set by the size and the stop, not by the leverage you pick.</p>

<h2>A worked example</h2>
<p>Balance 1,000 USDT, risk 1 % per trade, a long entry at 100 with the stop at 95.</p>
<div class="tw"><table>
<tr><th>Step</th><th>Calculation</th><th>Result</th></tr>
<tr><td>Risk amount</td><td>1,000 × 1 %</td><td>10 USDT</td></tr>
<tr><td>Stop distance</td><td>100 − 95</td><td>5 (5 %)</td></tr>
<tr><td>Size</td><td>10 ÷ 5</td><td>2 coins</td></tr>
<tr><td>Position value</td><td>2 × 100</td><td>200 USDT</td></tr>
<tr><td>Leverage needed</td><td>200 ÷ 1,000</td><td>0.2× (no leverage needed)</td></tr>
</table></div>

<h2>Fees and slippage make the real loss bigger</h2>
<p>You pay a fee and lose some slippage twice: when you enter and when you exit. With a taker fee of 0.05 % and slippage of 0.03 % per side, every side costs 0.08 % of the position value.</p>
<div class="f">entry:        200 × 0.08 % = 0.160 USDT
exit at stop: 190 × 0.08 % = 0.152 USDT
real loss at the stop = 10 + 0.312 = 10.312 USDT (1.03 % of the account)</div>
<p>Three hundredths of a percent sounds like nothing. It stops being nothing when the stop is tight.</p>
<div class="note">The free calculator handles this by default: its risk limit includes fees and slippage. With the numbers above it sizes the trade at 1.94 coins instead of 2, so the whole loss at the stop, costs included, is exactly 10 USDT. Untick “Include fees and slippage in the risk limit” to size on the price move alone, as many exchange calculators do.</div>

<h2>Tight stops multiply the cost</h2>
<p>Same account and risk, but the stop is now at 99.5, only 0.5 % away. To lose 10 USDT over a 0.5-point move you need 20 coins, a 2,000 USDT position and 2× leverage.</p>
<div class="tw"><table>
<tr><th></th><th>Stop 5 % away</th><th>Stop 0.5 % away</th></tr>
<tr><td>Size</td><td>2 coins</td><td>20 coins</td></tr>
<tr><td>Position value</td><td>200 USDT</td><td>2,000 USDT</td></tr>
<tr><td>Costs if stopped out</td><td>0.31 USDT</td><td>3.19 USDT</td></tr>
<tr class="emph"><td>Real loss at the stop</td><td>10.31 USDT</td><td>13.19 USDT</td></tr>
<tr><td>Extra over the plan</td><td>+3 %</td><td>+32 %</td></tr>
</table></div>
<div class="note">A quick check: costs as a share of your planned risk ≈ 2 × cost per side ÷ stop distance. With 0.08 % per side and a 0.5 % stop, that is 2 × 0.08 ÷ 0.5 = 32 %.</div>

<h2>Leverage changes the margin, not the risk</h2>
<p>On a futures exchange, leverage only decides how much of your balance is locked as margin. The 2,000 USDT position above loses the same 13.19 USDT at the stop whether you open it at 2× or 20×. What higher leverage does change is the liquidation price: it moves closer to your entry. Keep the liquidation price well beyond your stop, so the stop, not the exchange, closes a losing trade.</p>

<h2>How much to risk per trade</h2>
<p>This is your decision, but the arithmetic of losing streaks is worth seeing. Ten losses in a row cost about 9.6 % of the account at 1 % risk per trade, and about 40 % at 5 %. Losing streaks of ten happen even to strategies that work. The calculator warns you when risk is above 2 %.</p>

<a class="cta" href="../../tools/">Calculate your own position</a>
"""),
 dict(slug="break-even-win-rate", cat="risk",
  title="Break-even win rate: how fees and tight stops move it",
  short="The win rate you need just to break even, before and after costs, with the formula and examples.",
  desc="What win rate does a 2:1 trade need to break even once fees and slippage are paid? Formula, worked examples, and why tight stops push the break-even win rate up.",
  body="""
<p class="lead">Every trading plan has a win rate below which it loses money. Knowing that number for your own trades is more useful than any indicator.</p>

<h2>Without costs</h2>
<div class="f">break-even win rate = 1 ÷ (1 + reward/risk)</div>
<p>A trade that aims for twice what it risks (2:1) breaks even at 1 ÷ 3 = 33.3 % wins. Win one in three and you are flat; win more and you make money.</p>

<h2>With costs</h2>
<p>Costs make every loss a little bigger and every win a little smaller, so the formula uses real amounts:</p>
<div class="f">break-even win rate = real loss ÷ (real loss + real profit)</div>
<p>Take the same 2:1 plan on a 1,000 USDT account risking 1 %: entry 100, stop 95, target 110, with 0.05 % fee and 0.03 % slippage per side.</p>
<div class="f">real loss at the stop     = 10 + 0.312 = 10.312 USDT
real profit at the target = 20 − 0.336 = 19.664 USDT
break-even win rate = 10.312 ÷ (10.312 + 19.664) = 34.4 %</div>

<h2>The same 2:1 plan with a tight stop</h2>
<p>Move the stop to 99.5 and the target to 101: still 2:1 on paper, but the position is ten times bigger, and so are the costs.</p>
<div class="tw"><table>
<tr><th>Plan (2:1 on paper)</th><th>Reward/risk after costs</th><th>Break-even win rate</th></tr>
<tr><td>No costs</td><td>2.00</td><td>33.3 %</td></tr>
<tr><td>Stop 5 % away</td><td>1.91</td><td>34.4 %</td></tr>
<tr class="emph"><td>Stop 0.5 % away</td><td>1.27</td><td>44.0 %</td></tr>
</table></div>
<div class="note">A trader who wins 40 % of tight-stop 2:1 trades believes the plan works. After costs it loses money, because 40 % is below the 44 % break-even.</div>

<h2>How to use the number</h2>
<p>Compare the break-even win rate with your actual win rate over enough trades to mean something (see <a href="../r-multiples/">why 30 trades is the minimum</a>). If the two are close, small changes decide the outcome: a lower fee tier, maker orders where your exchange offers them, fewer trades, or stops placed where the market gives them room so that the position can be smaller.</p>
<p>The calculator shows the break-even win rate for every trade once you enter a Take Profit.</p>

<a class="cta" href="../../tools/">Check your break-even win rate</a>
"""),
 dict(slug="r-multiples", cat="risk",
  title="R-multiples, and why 30 trades is the minimum",
  short="Measure every trade in units of risk, read the average R, and know when a result is still just noise.",
  desc="What an R-multiple is, how to calculate average R after costs, and why fewer than 30 trades cannot show whether a trading strategy has an edge. With a worked example.",
  body="""
<p class="lead">Profit in dollars hides the most important question: how much did you make for each unit of risk you took? R-multiples answer it.</p>

<h2>What R is</h2>
<div class="f">R = result of the trade ÷ amount risked on it</div>
<p>If you risked 10 USDT and made 19.66 after costs, the trade was +1.97R. If the stop was hit and you lost 10.31 including costs, it was −1.03R. A 1R loss is the normal, planned loss; a −2R trade means something went wrong, such as a gap or a stop you moved.</p>

<h2>Why measure in R</h2>
<p>R puts trades of different sizes, coins and account balances on one scale. The average R over many trades is your expectancy per unit of risk. After costs, +0.10R per trade means the average trade returned a tenth of what it risked. At 1 % risk per trade, a hundred such trades add roughly 10 % to the account before compounding.</p>
<p>R only exists if you write down the stop when you enter. A journal without stops can show profit, but it cannot show whether the profit came from skill or from risking more.</p>

<h2>Why 30 trades is the minimum</h2>
<p>Trade results are noisy. A handful of lucky trades can make a coin-flip strategy look brilliant, and a bad week can make a good one look broken. The statistics tab therefore calculates a 95 % interval around your average R: the range the true average is likely to be in.</p>
<div class="note">Example from the demo trades in the journal: 24 trades, average +0.28R. That looks good, but the 95 % interval runs from −0.34R to +0.89R. Zero is inside it, so the data cannot yet tell this strategy apart from no edge at all.</div>
<p>With fewer than 30 trades the statistics tab draws no conclusion at all. From 30 trades on, if the whole interval is above zero, it reports a possible edge: a first, preliminary reading, not proof. Results still drift with market conditions, and a strategy tried in many variants will show a lucky one. Our own research therefore asks for at least 180 trades on data the strategy was not tuned on, followed by months of forward tracking.</p>

<h2>What to do with this</h2>
<p>Log every trade with its stop, including the ones you would rather forget. Look at average R after costs, not at the best trade. And until you have enough trades, treat the result as a question, not an answer.</p>

<a class="cta" href="../../tools/#journal">Start your trade journal</a>
"""),
 dict(slug="reading-backtests", cat="risk",
  title="How to read a trading backtest without being fooled",
  short="Six questions to ask of any backtest, each with a real example from our own research log.",
  desc="Six questions to ask before trusting a trading backtest: costs, out-of-sample testing, trade count, dependence on a few coins, doubled costs and stability. Real examples, including failures.",
  body="""
<p class="lead">A backtest is a story about the past told by the person who wrote it. These six questions decide whether the story means anything. Each example comes from our own <a href="../../research/">research log</a>.</p>

<h2>1. Are all the costs included?</h2>
<p>Fees, slippage and, for futures held overnight, funding. Many strategies only work before costs. Our daily rotation strategy made +0.024R per trade over 354 trades after costs, a profit factor of 1.11. Costs had absorbed most of what looked like an edge.</p>

<h2>2. Was it judged on data it was not tuned on?</h2>
<p>Any set of rules can be fitted to past prices. The honest test is to choose the parameters on one period and report results on a later one. We tune on 2021–2023 and judge on 2024–2026. If a backtest does not say which period was used for tuning, assume the whole chart was.</p>

<h2>3. How many trades?</h2>
<p>Forty trades prove very little; see <a href="../r-multiples/">why 30 trades is the minimum</a>. Ask for the number of trades and for results split by year. A strategy that made all its money in one year has one good year, not an edge.</p>

<h2>4. Does it depend on one or two coins?</h2>
<p>Remove the best performers and run it again. Our 14-day rotation variant made +0.30R per trade on six coins. Without NEAR and SUI it fell to +0.03R. The result was two lucky coins, not a method.</p>

<h2>5. Does it survive doubled costs?</h2>
<p>Real fills are often worse than the test assumes. Our 1-hour breakout made +0.07R per trade over 2,166 trades; with costs doubled it was about zero. A strategy that only works with perfect fills will not work with yours.</p>

<h2>6. What did the bad stretches look like?</h2>
<p>Ask for the maximum drawdown and the longest losing streak, and ask yourself whether you would have kept following the rules through them. Our bar for calling anything a working strategy is at least 180 out-of-sample trades, six months of stable results and a maximum drawdown of 5 % or less. Nothing has passed it yet, and we say so.</p>

<div class="note">An equity curve screenshot answers none of these six questions. If someone sells signals or a bot with only a rising curve as proof, you have learned nothing about it.</div>

<a class="cta" href="../../research/">See every strategy we tested</a>
"""),

 dict(slug="losing-streaks", cat="psy", date="2026-12-21",
  title="Losing streaks: how long they get when nothing is wrong",
  short="Eight losses in a row feels like proof that something is broken. Usually it is just arithmetic.",
  desc="How long losing streaks get by chance at a given win rate, with a simulator. Why a 40% win-rate strategy hits 8 losses in a row about half the time over 100 trades, and how to size for it.",
  body="""
<p class="lead">A run of losses feels like proof that the strategy has stopped working. Most of the time it is simply what random sequences look like.</p>

<h2>How long streaks get by chance</h2>
<p>We simulated 50,000 independent traders for each line below. Every trade is a win or a loss with a fixed probability; nothing is broken, nothing changes.</p>
<div class="tw"><table>
<tr><th>Win rate</th><th>Trades</th><th>Typical longest losing streak</th><th>Chance of 8+ in a row</th></tr>
<tr><td>60 %</td><td>100</td><td>4</td><td>4 %</td></tr>
<tr><td>50 %</td><td>100</td><td>6</td><td>17 %</td></tr>
<tr><td>50 %</td><td>200</td><td>7</td><td>32 %</td></tr>
<tr><td>40 %</td><td>100</td><td>7</td><td>49 %</td></tr>
<tr><td>40 %</td><td>200</td><td>9</td><td>75 %</td></tr>
<tr><td>35 %</td><td>200</td><td>10</td><td>91 %</td></tr>
</table></div>
<div class="note">A strategy that wins 40 % of its trades will, over 100 trades, lose 8 or more in a row about half the time. Trend-following systems often have win rates in this range: long streaks are part of the design, not a sign of failure.</div>

<h2>Try your own numbers</h2>
<div class="sim card" id="sim">
<label>Win rate, % <input id="simP" type="number" inputmode="decimal" value="40" min="5" max="95"></label>
<label>Number of trades <input id="simN" type="number" inputmode="numeric" value="100" min="10" max="2000"></label>
<label>Streak to worry about <input id="simK" type="number" inputmode="numeric" value="8" min="2" max="50"></label>
<button class="cta" id="simGo" type="button">Simulate 5,000 traders</button>
<p id="simOut" aria-live="polite"></p>
</div>

<h2>What a streak costs at different risk levels</h2>
<p>Ten losses in a row cost about 9.6 % of the account at 1 % risk per trade, about 18 % at 2 % and about 40 % at 5 %. The streak is the same; the size decides whether you can continue. That is why the <a href="../position-size/">position size</a> matters more than the entry.</p>

<h2>What to do with this</h2>
<p>Decide before you start how long a losing streak your plan expects, using the table or the simulator, and size so that you can live through it. Judge the strategy on many trades, not on the last ten (<a href="../r-multiples/">why 30 trades is the minimum</a>). A streak inside the expected range is not information; a streak far outside it, or losses much bigger than 1R, is worth investigating.</p>
<script>
(function(){
var b=document.getElementById("simGo");if(!b)return;
b.addEventListener("click",function(){
  var p=Math.min(0.95,Math.max(0.05,(+document.getElementById("simP").value||40)/100));
  var n=Math.min(2000,Math.max(10,Math.round(+document.getElementById("simN").value||100)));
  var k=Math.min(50,Math.max(2,Math.round(+document.getElementById("simK").value||8)));
  var R=5000,longest=[],hit=0;
  for(var s=0;s<R;s++){var cur=0,best=0;for(var i=0;i<n;i++){if(Math.random()<p)cur=0;else{cur++;if(cur>best)best=cur;}}longest.push(best);if(best>=k)hit++;}
  longest.sort(function(a,b){return a-b;});
  document.getElementById("simOut").innerHTML="Typical longest losing streak: <b>"+longest[Math.floor(R/2)]+"</b>. One trader in ten sees <b>"+longest[Math.floor(R*0.9)]+"</b> or more. Chance of "+k+"+ losses in a row: <b>"+Math.round(hit/R*100)+" %</b>.";
});
})();
</script>
"""),
 dict(slug="revenge-trading", cat="psy", date="2026-12-21",
  title="Doubling up after losses: why winning it back usually loses more",
  short="Most runs that double the stake after a loss look fine for a long time. Then one does not.",
  desc="Revenge trading and martingale sizing explained with a simulation: doubling after each loss turns small, frequent wins into a 44% chance of losing the whole account over 200 trades.",
  body="""
<p class="lead">After a painful loss the urge is to make it back on the next trade, usually with a bigger position. It feels like correcting a mistake. In numbers, it changes the shape of the risk, not the odds.</p>

<h2>The doubling experiment</h2>
<p>Take a game with no edge: each trade wins or loses the amount at risk with a 50 % chance. Start by risking 1 % of the account and double the stake after every loss, back to 1 % after every win. We simulated 50,000 traders for 200 trades each.</p>
<div class="tw"><table>
<tr><th>Outcome over 200 trades</th><th>Doubling after losses</th></tr>
<tr><td>Typical (median) account at the end</td><td class="pos">+12 %</td></tr>
<tr><td>Average account at the end</td><td>about 0 %</td></tr>
<tr><td>Chance of losing the whole account</td><td class="neg">44 %</td></tr>
</table></div>
<div class="note">Doubling cannot create an edge. It turns a fair game into many small wins and a rare, total loss. Because the wins are frequent, the method looks like it works right up to the streak that ends it. After seven losses in a row the next stake would be 128 % of the starting account, more than is left.</div>

<h2>Why it feels right anyway</h2>
<p>Psychologists call the pull towards evening up after a loss the break-even effect: people take more risk when a bet offers the chance to get back to where they started. A losing trade feels like an open account that must be closed at zero, even though the market does not know or care what you lost yesterday.</p>

<h2>What traders do instead</h2>
<p>A common approach is to keep the risk per trade fixed as a share of the current account, so a losing streak makes positions smaller, not bigger. Many traders also set a stop for the day, for example no new trades after three losses, so the next decision is made calm. Neither makes a strategy profitable; both keep a bad day from becoming the last one. <a href="../losing-streaks/">How long losing streaks get by chance</a>.</p>
"""),
 dict(slug="moving-the-stop", cat="psy", date="2026-12-21",
  title="Moving your stop: why it feels right and what it costs",
  short="Loss aversion makes a stop feel like a choice to lose. Moving it turns planned losses into large ones.",
  desc="Why traders move stop losses (loss aversion, the disposition effect) and what it does to results in R: a profitable plan turns negative when a quarter of losers are allowed to reach 3R.",
  body="""
<p class="lead">The price is near your stop. Giving it a little more room feels sensible. This is one of the most studied mistakes in finance, and it is easy to measure in your own trades.</p>

<h2>Why it happens</h2>
<p>In prospect theory, Kahneman and Tversky described how losses weigh more heavily than gains of the same size; later estimates put the weight at roughly twice as much. Closing at the stop turns a paper loss into a real one, and that feels worse than hoping. Researchers call the resulting habit of holding losers and selling winners the disposition effect: Shefrin and Statman named it in 1985, and Odean's 1998 study of brokerage accounts found individual investors far more willing to realise gains than losses.</p>

<h2>What it does to a plan</h2>
<p>A plan that wins 40 % of trades at an average of +2R and loses exactly 1R on the rest earns +0.20R per trade. Now suppose that on one losing trade in four the stop is moved and the loss grows to 3R.</p>
<div class="tw"><table>
<tr><th></th><th>Stops respected</th><th>One loser in four reaches 3R</th></tr>
<tr><td>Average win</td><td>+2R</td><td>+2R</td></tr>
<tr><td>Average loss</td><td>−1R</td><td>−1.5R</td></tr>
<tr><td>Result per trade</td><td class="pos">+0.20R</td><td class="neg">−0.10R</td></tr>
</table></div>
<p>The win rate did not change. The entries did not change. A small number of enlarged losses turned a working plan into a losing one.</p>

<h2>How to check yourself</h2>
<p>Log the stop with every trade and look at your average loss in R in the <a href="../../tools/#journal">free journal</a>. If it is much worse than −1R (say −1.2R or beyond), stops are being moved or skipped. Placing the stop as an order on the exchange when you enter, instead of watching a level, removes the decision from the moment when it is hardest to make. <a href="../r-multiples/">What R is and how to read it</a>.</p>
"""),
 dict(slug="winning-streaks", cat="psy", date="2026-12-21",
  title="After a winning streak: confidence is not an edge",
  short="Streaks of wins appear in random sequences too. Raising size because you feel hot only adds risk.",
  desc="Winning streaks occur by chance as often as losing streaks. Why increasing position size after wins raises risk without improving results, and what to review instead.",
  body="""
<p class="lead">Five winners in a row and the market suddenly feels readable. This is the moment many accounts take their largest risk.</p>

<h2>Streaks are what randomness looks like</h2>
<p>In 100 flips of a fair coin the longest run of heads is typically about six. A trader with no edge at all, winning half the time, sees a streak of six or more wins in a row in a little over half of all stretches of 100 trades. The streak does not show that a skill has appeared, just as a <a href="../losing-streaks/">losing streak</a> does not show that it has disappeared.</p>

<h2>What raising size after wins does</h2>
<p>Increasing the risk per trade after a run of wins does not change the probability of the next trade. It makes the next loss larger, and the next loss arrives on average just as soon as before. If the account grows, a fixed percentage risk already grows the position with it; adding extra size on top is a bet on the streak, not on the setup.</p>

<h2>A better review after a good run</h2>
<ul>
<li>Were the trades taken by the rules, or did the rules loosen as confidence grew?</li>
<li>Was the risk per trade the same as planned?</li>
<li>How many trades is the result based on? Under 30, it is <a href="../r-multiples/">not yet information</a>.</li>
</ul>
<p>Judging the process rather than the outcome keeps a lucky week from rewriting the plan.</p>
"""),
 dict(slug="chasing-pumps", cat="psy", date="2026-12-21",
  title="Buying after a big green day: what happened next on 63 coins",
  short="After a +20 % day the typical coin was lower a week later. The few that kept running are the ones people remember.",
  desc="Fear of missing out, measured: 132,918 coin-days of 63 OKX perpetuals, 2021–2026. After a +20% day the median next-week return was −3.7% and 59% of cases were lower, though a few kept running.",
  body="""
<p class="lead">A coin is up 20 % today and everyone is talking about it. Fear of missing out says buy now. We looked at what actually happened next.</p>

<h2>The data</h2>
<p>Daily closes of the 63 OKX USDT perpetuals that were trading before 2022, from January 2021 to December 2026: 132,918 coin-days. For every day we measured the move over the next day and over the next seven days. No costs are included, which only flatters buying.</p>
<div class="tw"><table>
<tr><th>After a day that closed…</th><th>Cases</th><th>Next 7 days, typical (median)</th><th>Lower a week later</th><th>Next 7 days, average</th></tr>
<tr><td>Any day</td><td>132,918</td><td>−1.1 %</td><td>54 %</td><td>+0.3 %</td></tr>
<tr><td>Up 10 % or more</td><td>4,849</td><td class="neg">−2.9 %</td><td>57 %</td><td>+1.3 %</td></tr>
<tr><td>Up 20 % or more</td><td>996</td><td class="neg">−3.7 %</td><td>59 %</td><td>+3.2 %</td></tr>
<tr><td>Down 10 % or more</td><td>3,924</td><td>−0.1 %</td><td>50 %</td><td>+1.8 %</td></tr>
</table></div>

<h2>Lottery-shaped outcomes</h2>
<p>After a +20 % day the typical buyer was down a week later, and this held in every year from 2021 to 2026. Yet the average was positive, because a small number of coins kept running and gained a lot. That is the shape of a lottery ticket: most holders lose a little, a few win big, and the big winners are the ones posted and remembered. FOMO is the feeling of hearing only from the winners.</p>
<div class="note">This is not a signal to sell short after a big day. The same runners that pull the average up are the ones that squeeze short sellers. The point is about expectations: an entry after a large move has a worse typical outcome and a wider spread than it feels like at the time.</div>

<h2>If you still want in</h2>
<p>Size it as the long shot it is: a defined stop, a small risk, and an honest note in your journal of why you entered. Wide daily ranges after big moves mean the stop often has to be far away, so the position has to be small. <a href="../../market/">Today's typical ranges per coin</a> and the <a href="../../tools/">position size calculator</a> help with both.</p>
<p class="mut">Data: OKX public daily candles (UTC). Median and share are per coin-day; overlapping weeks are not independent, so the percentages describe the history, not a tested trading rule.</p>
"""),
]

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from layout import head_assets, header, footer, support_line

CATS = {"risk": ("Risk, costs and testing", "Risk &amp; costs"), "psy": ("Trading psychology", "Psychology")}
TAB = {"risk": "risk", "psy": "psychology"}

# Short names and one-line descriptions for the catalog; the article keeps its full title.
LIST = {
 "position-size": ("Position sizing after fees", "See how a tighter stop can turn a planned 10 USDT loss into 13.19 USDT."),
 "break-even-win-rate": ("Your break-even win rate", "Compare the win rate you need before and after trading costs."),
 "r-multiples": ("How to read results in R", "Compare trades of different sizes and see what 30 trades can tell you."),
 "reading-backtests": ("Six questions to ask about a backtest", "Check the sample, costs and drawdowns before you trust a rising curve."),
 "losing-streaks": ("How long can a losing streak last?", "Try a simulator to see how often a long run of losses happens by chance."),
 "revenge-trading": ("The cost of doubling up", "See what happens when you raise your stake after every loss."),
 "moving-the-stop": ("What moving a stop costs", "Compare a fixed stop with one that moves when the price gets close."),
 "winning-streaks": ("After a winning streak", "Review a good run before you change your position size."),
 "chasing-pumps": ("What follows a 20 % jump?", "What happened to 63 coins in the week after a sharp rise."),
}

_P = '<svg aria-hidden="true" class="pict" viewBox="0 0 68 68" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><rect width="68" height="68" rx="16" fill="var(--pale)" stroke="none"/><g transform="translate(15 15) scale(1.1875)">{}</g></svg>'
ICONS = {
 "position-size": '<rect x="6" y="3" width="20" height="26" rx="3"/><rect x="10" y="7" width="12" height="5" rx="1"/><path d="M10 17h1m4.5 0h1m4.5 0h1M10 21h1m4.5 0h1m5 0v4M10 25h1m4.5 0h1"/>',
 "break-even-win-rate": '<path d="M4 24a13 13 0 1 1 24 0M16 5v3M5 11l3 2m16 0 3-2M4 20h3m18 0h3M16 20l5-8"/><circle cx="16" cy="20" r="2.5" fill="var(--paper)"/>',
 "r-multiples": '<path d="M3 17h26M6 17v-7h4v7m4 0V4h4v13m4 0v-5h4v5M9 17v8h4v-8m5 0v11h4V17"/>',
 "reading-backtests": '<rect x="6" y="5" width="20" height="24" rx="3"/><rect x="12" y="3" width="8" height="5" rx="1.5" fill="var(--paper)"/><path d="m10 14 2 2 3-4m-5 10 2 2 3-4m3-6h4m-4 8h4"/>',
 "losing-streaks": '<path d="M4 4v24h24M8 9l6 6 4-4 9 10m-6 0h6v-6"/>',
 "revenge-trading": '<circle cx="11" cy="13" r="8"/><circle cx="20" cy="20" r="9" fill="var(--pale)"/><path d="m17 17 6 6m-6 0 6-6"/>',
 "moving-the-stop": '<path d="M4 10h24M4 24h24" stroke-dasharray="4 4"/><path d="M16 5v22m-5-5 5 5 5-5"/>',
 "winning-streaks": '<path d="M4 4v24h24M8 22l6-6 4 4 9-12m-6 0h6v6"/>',
 "chasing-pumps": '<path d="M2 17h7l5-13 5 24 4-11h7"/>',
}
ARROW = '<svg class="go" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M3 12h17M13 5l7 7-7 7"/></svg>'
BACK = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="M21 12H4M11 5l-7 7 7 7"/></svg>'
BOOK = """<svg viewBox="0 0 336 187" fill="none" aria-hidden="true"><defs><pattern id="gdots" width="12" height="12" patternUnits="userSpaceOnUse"><circle fill="var(--sky)" cx="2" cy="2" r="1.05"/></pattern><linearGradient id="gwrap" x1="0" x2="1" y1="1" y2="0"><stop stop-color="#1342ae"/><stop offset="1" stop-color="#457bfb"/></linearGradient><linearGradient id="gli"><stop stop-color="#f9fbff"/><stop offset="1" stop-color="#d6e5ff"/></linearGradient><linearGradient id="gri"><stop stop-color="#dce8ff"/><stop offset=".15" stop-color="#f8faff"/><stop offset="1" stop-color="#eaf2ff"/></linearGradient></defs>
<path fill="url(#gdots)" d="M18 16h300v146H18z"/><g stroke="var(--sky)" stroke-width="1.35"><path d="M17 99h12m-6-6v12M96 11h10m-5-5v10M303 55h12m-6-6v12M287 147h10m-5-5v10"/></g>
<g stroke-linecap="round" stroke-linejoin="round"><path d="M44 106L144 59l150 65-115 51-132-41z" fill="var(--pale)"/>
<path d="M39 64l108-29 34 10 100-8 14 85-106 45-18 2-127-42Z" fill="url(#gwrap)" stroke="#1b50c5" stroke-width="1.6"/>
<path d="M45 61l96-27 32 7 101-9 13 86-103 42-13 2-121-39Z" fill="#c3d7ff" stroke="#416fd5" stroke-width="1.4"/>
<path d="M46 55l94-26 31 10 101-11 13 85-102 43-12 2-119-39Z" fill="#f7faff" stroke="#628ce1" stroke-width="1.4"/>
<path d="M53 48Q110 43 161 75l16 78q-14-15-44-21l-79-18Z" fill="url(#gli)" stroke="#789ae3" stroke-width="1.4"/>
<path d="M161 75q6-28 53-39l57-16 11 89-65 21q-28 8-40 23Z" fill="url(#gri)" stroke="#5f88db" stroke-width="1.45"/>
<path d="M161 75l16 78" stroke="#6593ed" stroke-width="2"/><path d="M71 65q28 1 52 10" stroke="#1d54c3" stroke-width="4"/>
<path d="M71 76q36 2 70 17M72 84q36 2 71 17M73 92q37 4 71 17M74 100q21 2 43 10" stroke="#89a8ed" stroke-width="2.7"/>
<path d="M95 125l21 5 3 25-12-9-9 5Z" fill="#1a52c4" stroke="#1648b5"/><path d="M187 109l80-27m-77 41 79-27m-86-1 82-28" stroke="#c4d6fa" stroke-width="1"/>
<g transform="matrix(1 -.35 .12 1 181 83)" stroke="#346be7" stroke-width="2"><path d="M8 20v22M25 9v27M42 16v22M59 -5v29M76 -13v27"/><path d="M4 24h8v12H4zM21 14h8v15h-8zM55 0h8v19h-8zM72 -7h8V8h-8z" fill="#376fec"/><path d="M38 20h8v12h-8z" fill="#f9fbff"/></g>
<path d="M125 38l14-8 12 7 28-22m-11 1 11-1-2 11" stroke="var(--hi)" stroke-width="2.7"/></g></svg>"""

PROGRESS_JS = ('<script>(function(){var b=document.getElementById("progress");if(!b)return;function u(){var h=document.documentElement,'
               'm=h.scrollHeight-h.clientHeight;b.style.width=(m>0?Math.min(100,h.scrollTop/m*100):0)+"%";}'
               'addEventListener("scroll",u,{passive:true});u();})();</script>')
TABS_JS = """<script>(function(){
document.documentElement.classList.add("js");
var tabs={risk:document.getElementById("tab-risk"),psychology:document.getElementById("tab-psychology")};
var lists={risk:document.getElementById("risk"),psychology:document.getElementById("psychology")};
function show(k){if(!lists[k])k="risk";for(var t in lists){lists[t].hidden=t!==k;if(t===k)tabs[t].setAttribute("aria-current","page");else tabs[t].removeAttribute("aria-current");}}
for(var t in tabs)tabs[t].addEventListener("click",function(e){e.preventDefault();var k=this.id.slice(4);show(k);history.replaceState(null,"","#"+k);});
show(location.hash.slice(1));addEventListener("hashchange",function(){show(location.hash.slice(1));});
})();</script>"""


def page(path, title, desc, body, pre, json_ld, kind):
    url = BASE + path
    main_cls = "article" if kind == "article" else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} — Algorithmic Trading AI</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="{pre}assets/favicon.svg" type="image/svg+xml">
<meta property="og:type" content="{'article' if kind == 'article' else 'website'}">
<meta property="og:site_name" content="Algorithmic Trading AI">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{head_assets(pre)}
<style>{CSS}</style>
<script defer src="{pre}assets/count.js"></script>
</head>
<body>
{'<div id="progress" aria-hidden="true"></div>' if kind == 'article' else ''}
{header(pre, "guides")}
<main id="content" tabindex="-1"{f' class="{main_cls}"' if main_cls else ''}>
{body}
{support_line(pre)}
</main>
{footer(pre)}
<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>
{PROGRESS_JS if kind == 'article' else TABS_JS}
</body>
</html>
"""


def build():
    order = {c: [g for g in GUIDES if g["cat"] == c] for c in CATS}
    for i, g in enumerate(GUIDES):
        nxt = GUIDES[(i + 1) % len(GUIDES)]
        upd = {"2026-12-21": "21 Dec 2026"}.get(g.get("date"), "19 Dec 2026")
        sib = order[g["cat"]]
        crumb = (f'<div class="crumb"><a href="../#{TAB[g["cat"]]}">{BACK}All guides</a>'
                 f'<span>{CATS[g["cat"]][0]} · {sib.index(g) + 1} of {len(sib)} · Updated {upd}</span></div>')
        body = (f'<article class="prose">\n{crumb}\n<h1>{html.escape(g["title"])}</h1>\n{g["body"].strip()}\n</article>\n'
                f'<nav class="further" aria-label="More guides"><a href="../#{TAB[g["cat"]]}">All guides</a>'
                f'<a href="../{nxt["slug"]}/">Next: {html.escape(LIST[nxt["slug"]][0])} →</a></nav>')
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["desc"],
              "dateModified": g.get("date", UPDATED), "datePublished": g.get("date", UPDATED), "inLanguage": "en",
              "mainEntityOfPage": BASE + f"guides/{g['slug']}/", "image": BASE + f"assets/cards/guides-{g['slug']}.png",
              "author": {"@type": "Organization", "name": "Algorithmic Trading AI"},
              "publisher": {"@type": "Organization", "name": "Algorithmic Trading AI"}}
        d = SITE / "guides" / g["slug"]; d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page(f"guides/{g['slug']}/", g["title"], g["desc"], body, "../../", ld, "article"), encoding="utf-8")

    def items(cat):
        return "\n".join(f'<li><a class="glink" href="{g["slug"]}/">{_P.format(ICONS[g["slug"]])}<div><h3>{html.escape(LIST[g["slug"]][0])}</h3>'
                         f'<p>{html.escape(LIST[g["slug"]][1])}</p></div>{ARROW}</a></li>' for g in order[cat])
    tabs = "".join(f'<a id="tab-{TAB[c]}" href="#{TAB[c]}"' + (' aria-current="page"' if c == "risk" else '') +
                   f'><span class="full">{CATS[c][0]}</span><span class="tiny">{CATS[c][1]}</span><span class="count" aria-label="{len(order[c])} guides">{len(order[c])}</span></a>' for c in CATS)
    lists = "\n".join(f'<section class="cat" id="{TAB[c]}" aria-labelledby="tab-{TAB[c]}"><h2 class="cat-title">{CATS[c][0]}</h2>'
                      f'<ul class="posts">\n{items(c)}\n</ul></section>' for c in CATS)
    body = (f'<header class="g-hero display"><div><h1>Guides for traders</h1>\n<p class="lead">Work through the numbers behind a trade '
            f'and learn to spot the mistakes in your own decisions. Every number is worked out in full, and each guide links to the '
            f'free tool that does the same calculation for your trades.</p></div>{BOOK}</header>\n'
            f'<nav class="tabs" aria-label="Guide topics">{tabs}</nav>\n{lists}')
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Guides for traders", "url": BASE + "guides/"}
    (SITE / "guides" / "index.html").write_text(page("guides/", "Guides for traders: risk, costs, testing and psychology",
        "Practical guides for crypto traders: position sizing with fees, break-even win rate, R-multiples, reading backtests, losing streaks, revenge trading, moving stops and FOMO. Worked examples, no signals.",
        body, "../", ld, "catalog"), encoding="utf-8")

if __name__ == "__main__":
    build()
