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
.cmp{margin:6px 0 24px;font-size:1rem;line-height:1.35}
.cmp .key{display:flex;flex-wrap:wrap;gap:4px 20px;margin:0 0 12px;font-size:.9375rem;color:var(--sub)}.cmp .key span{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.cmp .key i{width:12px;height:12px;border-radius:3px;background:var(--muted)}.cmp .key .b{background:var(--blue)}.cmp .key .t{width:0;height:14px;border-radius:0;background:none;border-left:2px dashed var(--ink)}
.cmp .r{display:grid;grid-template-columns:112px minmax(0,1fr) 52px;gap:12px;align-items:center;padding:7px 0}
.cmp .r>div{display:grid;gap:3px;position:relative}.cmp .r>div::after{content:"";position:absolute;left:62.5%;top:-7px;bottom:-7px;border-left:2px dashed var(--ink);opacity:.55}
.cmp .r b{display:block;height:13px;border-radius:0 4px 4px 0;background:var(--muted)}.cmp .r .b{background:var(--blue)}
.article .langs{margin:2px 0 16px;font-size:1rem}.langs a{font-weight:600}
html[lang^=zh] body{font-family:Inter,"PingFang SC","Microsoft YaHei","Noto Sans SC","Noto Sans CJK SC",sans-serif}html[lang^=zh] h1{letter-spacing:-.01em;line-height:1.25}html[lang^=zh] .prose p{text-wrap:wrap}
.cmp em{font-style:normal;font-size:.875rem;line-height:16px;text-align:right;font-variant-numeric:tabular-nums;color:var(--ink)}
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

 dict(slug="particle-filter", cat="risk", date="2026-12-26",
  title="We tested a viral quant model on 63 coins. A simple one matched it",
  short="A particle filter beat ATR, EWMA and GARCH at forecasting volatility. A plain regression did just as well.",
  desc="A particle filter forecast next-day crypto volatility better than ATR, EWMA and GARCH on 63 coins, 2024 to 2026. Then a four-number regression matched it.",
  body="""
<p class="lead">A list of "10 mathematical models" for a trading engine went around social media. We took the one that looked most useful, the particle filter, wrote the rules of the test first, and ran it on 63 coins.</p>

<h2>The short answer</h2>
<p>The model worked. It forecast the next day's volatility better than the three usual methods, in every year we tested. Then a plain regression on hourly candles, with four numbers in it, did just as well.</p>
<p>One thing it does not do is tell you where the price will go. It forecasts how far, not which way, so it is not a trading signal.</p>

<h2>What we tested</h2>
<p>A particle filter keeps thousands of guesses about how volatile the market is right now. After each daily candle it drops the guesses that fit badly, copies the ones that fit well, and averages what is left into a forecast for tomorrow.</p>
<p>We compared it with ATR over 14 days, EWMA and GARCH. All four were set up on 2021 to 2023 and then judged once on 2024 to 2026: 68,229 coin-days that played no part in the setup. Our <a href="../../research/protocol-2026-12-particle-filter.md">test protocol</a> was saved before the first run, with four conditions the filter had to meet. It met all four.</p>

<h2>The result</h2>
<div class="tw"><table>
<tr><th>Method</th><th>Typical miss</th><th>Error score (QLIKE)</th><th>Coins where the filter did better</th></tr>
<tr><td>ATR, 14 days</td><td>28 %</td><td>0.520</td><td>63 of 63</td></tr>
<tr><td>GARCH</td><td>28 %</td><td>0.482</td><td>58 of 63</td></tr>
<tr><td>EWMA</td><td>27 %</td><td>0.471</td><td>62 of 63</td></tr>
<tr><td><b>Particle filter</b></td><td><b>24 %</b></td><td><b>0.391</b></td><td></td></tr>
</table></div>
<p>A lower error score is better. It punishes large misses, and by that measure the filter beat the best of the other three by 17 %. The typical miss is easier to picture: how far the real size of the day was from the forecast, on a middling day. It fell from about 27 % to 24 %. That is a real improvement and a modest one.</p>

<h2>Then we tried to break it</h2>
<p>A result this clean deserves suspicion. We rebuilt the filter in a second program and got the same forecasts. We cut off the future data and nothing changed. We removed the ten days that helped it most, and it still led.</p>
<p>The last check was the interesting one. The usual methods see one candle a day, so we gave a simple method more to look at: the hourly candles of the last day, the last five days and the last 22 days, combined in an ordinary regression known as HAR. Its error score was 0.379, slightly better than the filter, and the gap is small enough to be luck. The extra data seems to matter more than the clever model.</p>
<div class="note">This last comparison was not in the protocol. We ran it after seeing the result, so it shows where to look next and does not settle which of the two is better.</div>

<h2>What it means for a stop</h2>
<p>We set each stop so that the price should touch it on about 10 % of days, whatever the market is doing. Then we counted how often it was touched on calm and on wild days.</p>
<div class="cmp" role="img" aria-label="Share of days on which the stop was touched, from the calmest to the wildest fifth of days. ATR: 15.1, 13.4, 11.1, 8.7 and 4.9 percent. Particle filter: 13.3, 12.8, 10.5, 9.2 and 7.8 percent. Target: 10 percent.">
<p class="key"><span><i class="a"></i>ATR stop</span><span><i class="b"></i>Particle filter stop</span><span><i class="t"></i>10 % target</span></p>
<div class="r"><span>Calmest fifth</span><div><b class="a" style="width:94%"></b><b class="b" style="width:83%"></b></div><em>15.1 %<br>13.3 %</em></div>
<div class="r"><span>Calm</span><div><b class="a" style="width:84%"></b><b class="b" style="width:80%"></b></div><em>13.4 %<br>12.8 %</em></div>
<div class="r"><span>Middle</span><div><b class="a" style="width:69%"></b><b class="b" style="width:66%"></b></div><em>11.1 %<br>10.5 %</em></div>
<div class="r"><span>Lively</span><div><b class="a" style="width:54%"></b><b class="b" style="width:57%"></b></div><em>8.7 %<br>9.2 %</em></div>
<div class="r"><span>Wildest fifth</span><div><b class="a" style="width:31%"></b><b class="b" style="width:49%"></b></div><em>4.9 %<br>7.8 %</em></div>
</div>
<p>An ATR stop is too tight when the market is calm and too loose after it has been wild. The filter's stop keeps the risk more even, and it was a little closer on average: 7.6 % from the price instead of 8.1 %.</p>

<h2>What to take from it</h2>
<ul>
<li>Volatility can be forecast to a useful degree. Direction is another matter: <a href="../../research/">none of the strategies we have tested</a> has passed so far.</li>
<li>ATR lags. After a quiet spell, give the stop more room than ATR suggests and cut the position to match.</li>
<li>Before you adopt a complex model, hand the same data to a simple one.</li>
</ul>
<p>To turn a stop distance into a position, use the <a href="../../tools/">position size calculator</a>. Typical ranges for today are on the <a href="../../market/">market page</a>.</p>
<p class="mut">Data: OKX USDT perpetual swaps listed before 2022, hourly candles from January 2021 to 19 December 2026. Only coins that still trade are included, and there are no costs in a volatility forecast. The stop figures were also computed after the main test. Code and all numbers: <a href="../../research/results-2026-12-particle-filter.md">results file</a>.</p>
""",
  zh=dict(title="我们用 63 个币种测试了一个爆火的量化模型，简单模型与它打成平手",
   desc="粒子滤波预测加密货币次日波动率，2024 至 2026 年优于 ATR、EWMA 和 GARCH，但一个只有四个参数的普通回归与它不相上下。",
   body="""
<p class="lead">社交媒体上流传着一份“量化交易引擎的 10 个数学模型”清单。我们挑出看起来最有用的一个：粒子滤波。先写好测试规则，再用 63 个币种来检验它。</p>

<h2>先说结论</h2>
<p>这个模型确实有效。预测次日波动率时，它在每一个测试年份都优于三种常用方法。但随后我们发现，一个基于小时 K 线、只有四个参数的普通回归，表现并不比它差。</p>
<p>有一件事它做不到：告诉你价格往哪边走。它预测的是波动有多大，而不是方向，所以它不是交易信号。</p>

<h2>我们测试了什么</h2>
<p>粒子滤波会同时保留几千个关于“当前市场波动有多大”的猜测。每出一根日 K 线，它就淘汰与行情不符的猜测，复制吻合的猜测，再把剩下的取平均，作为对明天的预测。</p>
<p>我们把它与 14 日 ATR、EWMA 和 GARCH 做比较。四种方法都只用 2021 至 2023 年的数据来设定，然后在 2024 至 2026 年的数据上只评判一次：共 68,229 个“币种×交易日”样本，它们没有参与任何设定。<a href="../../../research/protocol-2026-12-particle-filter.md">测试方案（英文）</a>在第一次运行之前就已存档，其中写明了粒子滤波必须满足的四个条件。它全部满足了。</p>

<h2>结果</h2>
<div class="tw"><table>
<tr><th>方法</th><th>典型偏差</th><th>误差得分（QLIKE）</th><th>粒子滤波更优的币种</th></tr>
<tr><td>ATR（14 日）</td><td>28 %</td><td>0.520</td><td>63 / 63</td></tr>
<tr><td>GARCH</td><td>28 %</td><td>0.482</td><td>58 / 63</td></tr>
<tr><td>EWMA</td><td>27 %</td><td>0.471</td><td>62 / 63</td></tr>
<tr><td><b>粒子滤波</b></td><td><b>24 %</b></td><td><b>0.391</b></td><td></td></tr>
</table></div>
<p>误差得分越低越好，它对大的失误惩罚更重。按这个指标，粒子滤波比其余三种方法中最好的一个低 17 %。“典型偏差”更直观：在一个普通的交易日，实际波动与预测相差多少。它从大约 27 % 降到了 24 %。进步是真实的，但幅度不大。</p>

<h2>然后我们试着推翻它</h2>
<p>结果太漂亮，就值得怀疑。我们用另一个程序重写了一遍，得到的预测一致。我们截掉未来的数据，预测没有任何变化。我们去掉对它最有利的 10 天，它依然领先。</p>
<p>最有意思的是最后一项检查。常用方法每天只看一根 K 线，于是我们给一个简单方法更多信息：最近 1 天、5 天和 22 天的小时 K 线，放进一个普通回归，也就是 HAR 模型。它的误差得分是 0.379，比粒子滤波还略好一点，而这个差距小到可能只是运气。看来，更丰富的数据比更复杂的模型更重要。</p>
<div class="note">最后这项比较不在事先写好的方案里，是我们看到结果之后才做的。它只能说明下一步该研究什么，不能判定两者谁更好。</div>

<h2>对止损意味着什么</h2>
<p>我们这样设定止损：无论行情如何，价格都应该在大约 10 % 的交易日里触及它。然后分别统计在平静和剧烈的日子里，止损实际被触及的比例。</p>
<div class="cmp" role="img" aria-label="止损被触及的交易日比例，从最平静到最剧烈的五组。ATR：15.1、13.4、11.1、8.7、4.9。粒子滤波：13.3、12.8、10.5、9.2、7.8。目标：10。单位均为百分比。">
<p class="key"><span><i class="a"></i>ATR 止损</span><span><i class="b"></i>粒子滤波止损</span><span><i class="t"></i>10 % 目标</span></p>
<div class="r"><span>最平静</span><div><b class="a" style="width:94%"></b><b class="b" style="width:83%"></b></div><em>15.1 %<br>13.3 %</em></div>
<div class="r"><span>较平静</span><div><b class="a" style="width:84%"></b><b class="b" style="width:80%"></b></div><em>13.4 %<br>12.8 %</em></div>
<div class="r"><span>中等</span><div><b class="a" style="width:69%"></b><b class="b" style="width:66%"></b></div><em>11.1 %<br>10.5 %</em></div>
<div class="r"><span>较活跃</span><div><b class="a" style="width:54%"></b><b class="b" style="width:57%"></b></div><em>8.7 %<br>9.2 %</em></div>
<div class="r"><span>最剧烈</span><div><b class="a" style="width:31%"></b><b class="b" style="width:49%"></b></div><em>4.9 %<br>7.8 %</em></div>
</div>
<p>市场平静时，ATR 止损偏紧；剧烈波动之后，又偏宽。粒子滤波的止损让风险更均匀，平均距离也略近一些：距价格 7.6 %，而 ATR 为 8.1 %。</p>

<h2>可以带走的三点</h2>
<ul>
<li>波动率在一定程度上可以预测，方向则是另一回事：到目前为止，<a href="../../../research/">我们测试过的策略</a>没有一个通过检验。</li>
<li>ATR 反应滞后。平静了一段时间之后，止损应比 ATR 建议的更宽，同时相应减小仓位。</li>
<li>采用复杂模型之前，先把同样的数据交给一个简单模型试试。</li>
</ul>
<p>要把止损距离换算成仓位，可以使用<a href="../../../tools/">仓位计算器</a>。各币种当前的典型波幅见<a href="../../../market/">市场页面（英文）</a>。</p>
<p class="mut">数据：2022 年之前上线的 OKX USDT 永续合约，小时 K 线，2021 年 1 月至 2026 年 12 月 19 日。样本只包含目前仍在交易的币种；波动率预测不涉及交易成本。止损数据同样是在主要测试之后计算的。代码与全部数字见<a href="../../../research/results-2026-12-particle-filter.md">结果文件（英文）</a>。本文仅供学习研究，不构成投资建议，也不邀请任何人进行交易；请遵守所在地的法律法规。</p>
""")),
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
 "particle-filter": ("We tested a viral quant model", "A particle filter against ATR, EWMA and GARCH on 63 coins, and the simple rival that kept up."),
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
 "particle-filter": '<path d="M4 4v24h24"/><path d="M8 22c5-1 6-8 10-9s6 2 9-5"/><circle cx="10" cy="12" r="1.2"/><circle cx="15" cy="20" r="1.2"/><circle cx="21" cy="19" r="1.2"/><circle cx="17" cy="7" r="1.2"/>',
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


def page(path, title, desc, body, pre, json_ld, kind, lang="en", alts=""):
    url = BASE + path
    main_cls = "article" if kind == "article" else ""
    return f"""<!DOCTYPE html>
<html lang="{lang}">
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
{alts}{head_assets(pre)}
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
        upd = {"2026-12-21": "21 Dec 2026", "2026-12-26": "26 Dec 2026"}.get(g.get("date"), "19 Dec 2026")
        sib = order[g["cat"]]
        crumb = (f'<div class="crumb"><a href="../#{TAB[g["cat"]]}">{BACK}All guides</a>'
                 f'<span>{CATS[g["cat"]][0]} · {sib.index(g) + 1} of {len(sib)} · Updated {upd}</span></div>')
        zh, alts, langs = g.get("zh"), "", ""
        if zh:
            here = BASE + f"guides/{g['slug']}/"
            alts = "".join(f'<link rel="alternate" hreflang="{h}" href="{u}">\n' for h, u in (("en", here), ("zh-Hans", here + "zh/"), ("x-default", here)))
            langs = '<p class="langs"><a href="zh/" lang="zh-Hans" hreflang="zh-Hans">中文版</a></p>\n'
        body = (f'<article class="prose">\n{crumb}\n<h1>{html.escape(g["title"])}</h1>\n{langs}{g["body"].strip()}\n</article>\n'
                f'<nav class="further" aria-label="More guides"><a href="../#{TAB[g["cat"]]}">All guides</a>'
                f'<a href="../{nxt["slug"]}/">Next: {html.escape(LIST[nxt["slug"]][0])} →</a></nav>')
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"], "description": g["desc"],
              "dateModified": g.get("date", UPDATED), "datePublished": g.get("date", UPDATED), "inLanguage": "en",
              "mainEntityOfPage": BASE + f"guides/{g['slug']}/", "image": BASE + f"assets/cards/guides-{g['slug']}.png",
              "author": {"@type": "Organization", "name": "Algorithmic Trading AI"},
              "publisher": {"@type": "Organization", "name": "Algorithmic Trading AI"}}
        d = SITE / "guides" / g["slug"]; d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page(f"guides/{g['slug']}/", g["title"], g["desc"], body, "../../", ld, "article", alts=alts), encoding="utf-8")
        if zh:
            crumb = f'<div class="crumb"><a href="../../">{BACK}All guides</a><span>更新于 2026 年 12 月 26 日</span></div>'
            body = (f'<article class="prose">\n{crumb}\n<h1>{html.escape(zh["title"])}</h1>\n<p class="langs"><a href="../" lang="en" hreflang="en">English</a></p>\n{zh["body"].strip()}\n</article>')
            ld = dict(ld, headline=zh["title"], description=zh["desc"], inLanguage="zh-Hans", mainEntityOfPage=here + "zh/", image=BASE + f"assets/cards/guides-{g['slug']}-zh.png")
            (d / "zh").mkdir(exist_ok=True)
            (d / "zh" / "index.html").write_text(page(f"guides/{g['slug']}/zh/", zh["title"], zh["desc"], body, "../../../", ld, "article", "zh-Hans", alts), encoding="utf-8")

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
