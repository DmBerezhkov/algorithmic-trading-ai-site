"""Builds the /guides/ pages of the site from the content below."""
import json, pathlib, html

SITE = pathlib.Path(__file__).resolve().parents[1]
BASE = "https://dmberezhkov.github.io/algorithmic-trading-ai-site/"
UPDATED = "2026-12-19"

CSS = """:root{--bg:#f6f7f9;--card:#fff;--tx:#141a22;--mut:#556070;--bd:#dce1e8;--ac:#0b62c4;--heart:#c2410c;--pos:#0f7a3d;--neg:#b42318;box-sizing:border-box}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--card:#161c24;--tx:#e6ebf2;--mut:#9aa6b4;--bd:#2a3340;--ac:#5aa2ff;--heart:#ff8f6b;--pos:#3fbf75;--neg:#ff7b72;color-scheme:dark}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font:17px/1.65 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
main{max-width:760px;margin:0 auto;padding:20px 18px 40px;display:grid;grid-template-columns:minmax(0,1fr);gap:18px}
nav{display:flex;gap:16px;flex-wrap:wrap;font-size:15px}nav a{color:var(--ac);text-decoration:none}nav a[aria-current]{color:var(--tx);font-weight:600}
nav a.nav-sup{margin-inline-start:auto;font-weight:600;color:var(--heart)}
@media (max-width:560px){nav a.nav-sup{margin-inline-start:0}}
h1{font-size:32px;line-height:1.2;margin:0 0 10px;letter-spacing:-.015em}h2{font-size:22px;line-height:1.3;margin:6px 0 8px}p{margin:0 0 12px}
.lead{font-size:19px;color:var(--mut)}
.meta{font-size:14px;color:var(--mut);margin-bottom:6px}
article{display:grid;gap:6px}
article a{color:var(--ac)}
.f{font:16px/1.5 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:12px 14px;overflow-x:auto;white-space:pre;margin:4px 0 14px}
@media (max-width:560px){.f{white-space:pre-wrap;font-size:14px;padding:10px 12px}}
.tw{overflow-x:auto;margin:4px 0 14px}
table{border-collapse:collapse;width:100%;font-size:15px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--bd);vertical-align:top}
th{color:var(--mut);font-weight:600}
.note{border-inline-start:4px solid var(--ac);background:var(--card);padding:12px 14px;border-radius:0 10px 10px 0;margin:4px 0 14px}
.card{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:16px 18px}
.list{display:grid;gap:12px}
.list a.card{display:block;text-decoration:none;color:var(--tx)}
.list a.card:hover,.list a.card:focus-visible{border-color:var(--ac)}
.list h2{font-size:19px;margin:0 0 4px;color:var(--ac)}.list p{margin:0;color:var(--mut);font-size:16px}
.cta{display:inline-block;margin:6px 0 4px;padding:11px 18px;border-radius:10px;background:var(--ac);color:#fff!important;text-decoration:none;font-weight:600}
.support{border:2px solid var(--heart)}.support a{color:var(--heart);font-weight:600}
.next{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:15px}.next a{color:var(--ac)}
footer{color:var(--mut);font-size:13px}
#progress{position:fixed;top:0;left:0;height:3px;width:0;background:var(--ac);z-index:10}
.sim label{display:grid;gap:4px;font-size:15px;color:var(--mut);margin-bottom:10px}.sim input{font:inherit;font-size:16px;padding:8px 10px;border:1px solid var(--bd);border-radius:8px;background:var(--bg);color:var(--tx)}
.sim button{border:0;cursor:pointer;font:inherit}
.list h3{font-size:15px;text-transform:none;color:var(--mut);margin:14px 0 2px;font-weight:600}
.mut{color:var(--mut);font-size:15px}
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
<tr><td>Real loss at the stop</td><td>10.31 USDT</td><td>13.19 USDT</td></tr>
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
<tr><td>Stop 0.5 % away</td><td>1.27</td><td>44.0 %</td></tr>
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

NAV = lambda pre, cur: (
  f'<nav><a href="{pre}">Overview</a><a href="{pre}tools/">Free tools</a><a href="{pre}play/">Play</a>'
  f'<a href="{pre}guides/"' + (' aria-current="page"' if cur == "guides" else '') + '>Guides</a>'
  f'<a href="{pre}market/">Market</a><a href="{pre}research/">Research log</a><a class="nav-sup" href="{pre}#support">Support the project</a></nav>')

def page(path, title, desc, body, pre, json_ld):
    url = BASE + path
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} — Algorithmic Trading AI</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="{pre}assets/favicon.svg" type="image/svg+xml">
<meta name="theme-color" content="#0d1117">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Algorithmic Trading AI">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<style>
{CSS}</style>
<script defer src="{pre}assets/count.js"></script>
</head>
<body>
<div id="progress" aria-hidden="true"></div>
<main>
{NAV(pre, "guides")}
{body}
<section class="card support">
<h2>Free guides, kept free by donations</h2>
<p>No ads, no sign-up, no tracking. If a guide saved you from a costly mistake, you can <a href="{pre}#support">support the project</a>.</p>
</section>
<p class="mut">Education only, not investment advice. Trading crypto derivatives involves a high risk of loss.</p>
<footer>© Algorithmic Trading AI. · <a href="{pre}contact/">Contact and feedback</a></footer>
</main>
<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>
<script>(function(){{var b=document.getElementById("progress");if(!b||!document.querySelector("article"))return;function u(){{var h=document.documentElement,m=h.scrollHeight-h.clientHeight;b.style.width=(m>0?Math.min(100,h.scrollTop/m*100):0)+"%";}}addEventListener("scroll",u,{{passive:true}});u();}})();</script>
</body>
</html>
"""

def build():
    for i, g in enumerate(GUIDES):
        nxt = GUIDES[(i + 1) % len(GUIDES)]
        upd = {"2026-12-21": "21 Dec 2026"}.get(g.get("date"), "19 Dec 2026")
        body = (f'<article>\n<p class="meta"><a href="../">Guides</a> · {"Trading psychology" if g.get("cat") == "psy" else "Risk and testing"} · Updated {upd}</p>\n'
                f'<h1>{html.escape(g["title"])}</h1>\n{g["body"].strip()}\n</article>\n'
                f'<div class="next"><a href="../">All guides</a><a href="../{nxt["slug"]}/">Next: {html.escape(nxt["title"])}</a></div>')
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["desc"],
              "dateModified": g.get("date", UPDATED), "datePublished": g.get("date", UPDATED), "inLanguage": "en",
              "mainEntityOfPage": BASE + f"guides/{g['slug']}/", "image": BASE + "assets/og-image.png",
              "author": {"@type": "Organization", "name": "Algorithmic Trading AI"},
              "publisher": {"@type": "Organization", "name": "Algorithmic Trading AI"}}
        d = SITE / "guides" / g["slug"]; d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page(f"guides/{g['slug']}/", g["title"], g["desc"], body, "../../", ld), encoding="utf-8")
    def items(cat):
        return "\n".join(f'<a class="card" href="{g["slug"]}/"><h2>{html.escape(g["title"])}</h2><p>{html.escape(g["short"])}</p></a>' for g in GUIDES if g.get("cat") == cat)
    body = ('<header>\n<h1>Guides for traders</h1>\n<p class="lead">Short, practical guides on risk, costs, testing and the psychology of trading. '
            'Every number is worked out in full, and the guides link to the free tools that do the same calculations for your own trades.</p>\n</header>\n'
            f'<h2>Trading psychology</h2>\n<div class="list">\n{items("psy")}\n</div>\n'
            f'<h2>Risk, costs and testing</h2>\n<div class="list">\n{items("risk")}\n</div>')
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Guides for traders", "url": BASE + "guides/"}
    (SITE / "guides" / "index.html").write_text(page("guides/", "Guides for traders: risk, costs, testing and psychology",
        "Practical guides for crypto traders: position sizing with fees, break-even win rate, R-multiples, reading backtests, losing streaks, revenge trading, moving stops and FOMO. Worked examples, no signals.",
        body, "../", ld), encoding="utf-8")

if __name__ == "__main__":
    build()
