/* Algorithmic Trading AI — Tools UI. Depends on i18n.js (TPI18n) and core.js (TPCore). */
(function () {
  "use strict";
  var C = window.TPCore;
  var I = window.TPI18n;
  var STORE_KEY = "tpv2.journal.v1";
  var RISK_KEY = "tpv2.risk.v1";
  var LANG_KEY = "tpv2.lang";

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) {
    return String(s === null || s === undefined ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  // ------------------------------------------------------------ language
  var lang = (function () {
    var saved = null;
    try { saved = localStorage.getItem(LANG_KEY); } catch (e) { /* ignore */ }
    if (saved && I.CODES.indexOf(saved) !== -1) return saved;
    return I.normalise(navigator.language || "en");
  })();

  function t(key, params) { return I.translate(lang, key, params); }
  function tm(m) { return t(m.code, m.params.k ? { f: t(m.params.k) } : m.params); }

  function fmt(v, d) {
    if (v === null || v === undefined || (typeof v === "number" && isNaN(v))) return "—";
    if (v === Infinity) return "∞";
    return Number(v).toLocaleString(I.info(lang).locale, { maximumFractionDigits: d === undefined ? 2 : d });
  }
  function signCls(v) { return v > 0 ? "pos" : v < 0 ? "neg" : ""; }

  function applyStaticText() {
    var info = I.info(lang);
    document.documentElement.lang = lang;
    document.documentElement.dir = info.dir || "ltr";
    $all("[data-i18n]").forEach(function (el) { el.textContent = t(el.dataset.i18n); });
    $all("[data-i18n-ph]").forEach(function (el) { el.placeholder = t(el.dataset.i18nPh); });
    $all("[data-i18n-aria]").forEach(function (el) { el.setAttribute("aria-label", t(el.dataset.i18nAria)); });
    $("#about").hidden = lang !== "en";          // the text below the calculator exists in English only
    $("#saveTrade").textContent = tradeForm.elements.id.value ? t("btn.save") : t("btn.add");
    if (typeof renderPrefillNote === "function") renderPrefillNote();
  }

  var langSelect = $("#langSelect");
  I.LANGUAGES.forEach(function (l) {
    var o = document.createElement("option");
    o.value = l.code;
    o.textContent = l.name;
    langSelect.appendChild(o);
  });
  langSelect.value = lang;
  langSelect.addEventListener("change", function () {
    lang = langSelect.value;
    try { localStorage.setItem(LANG_KEY, lang); } catch (e) { /* ignore */ }
    applyStaticText();
    renderRisk();
    renderAll();
    if ($("#tab-stats").classList.contains("active")) renderStats();
  });

  // ------------------------------------------------------------ storage
  // Costs used to estimate fees when a trade has none: the calculator's
  // fee and slippage settings (defaults 0.05 % + 0.03 % per side).
  function currentCosts() {
    var f = $("#riskForm").elements;
    return { feePct: f.feePct.value, slippagePct: f.slippagePct.value };
  }
  function costsLabel() {
    var c = currentCosts();
    return t("costs.label", { fee: c.feePct, slip: c.slippagePct });
  }

  function loadTrades() {
    try {
      var raw = JSON.parse(localStorage.getItem(STORE_KEY) || "[]");
      return raw.map(function (x) { return C.normaliseTrade(x); }).filter(function (r) { return r.ok; }).map(function (r) { return r.trade; });
    } catch (e) { return []; }
  }
  function saveTrades(list) { localStorage.setItem(STORE_KEY, JSON.stringify(list)); }
  var trades = loadTrades();

  // --------------------------------------------------------------- tabs
  $all(".tab").forEach(function (b) {
    b.addEventListener("click", function () { showTab(b.dataset.tab); });
  });
  // Back link: use the browser history when the visitor came from this site,
  // so they land where they were (e.g. the Research page), otherwise go home.
  $("#backLink").addEventListener("click", function (e) {
    var ref = document.referrer;
    if (ref && ref.indexOf(location.origin) === 0 && ref !== location.href && history.length > 1) {
      e.preventDefault(); history.back();
    }
  });

  function showTab(name) {
    $all(".tab").forEach(function (b) {
      var on = b.dataset.tab === name;
      b.classList.toggle("active", on); b.setAttribute("aria-selected", on ? "true" : "false");
    });
    $all(".panel").forEach(function (p) { p.classList.toggle("active", p.id === "tab-" + name); });
    if (name === "stats") renderStats();
    if (location.hash !== "#" + name) history.replaceState(null, "", "#" + name);
  }

  // --------------------------------------------------------------- risk
  var riskForm = $("#riskForm");
  try {
    var saved = JSON.parse(localStorage.getItem(RISK_KEY) || "{}");
    Object.keys(saved).forEach(function (k) {
      var el = riskForm.elements[k];
      if (!el) return;
      if (el.type === "checkbox") el.checked = saved[k] !== false; else el.value = saved[k];
    });
  } catch (e) { /* ignore */ }

  // Example handed over from the Market page: #coin=BTC&entry=47345&stop=46517&fee=0.05&slip=0.03
  // from=edge: the stop is the lower or upper edge of the "next 24 hours" forecast, not 2x hourly ATR.
  // Fills the prices and costs and says plainly that it is an example, not a signal.
  // Any bad value (see C.parsePrefill) rejects the whole hand-over: no field is filled.
  (function () {
    // Prices travel after the # sign: browsers do not send that part to any server. Older links with ? still work.
    var x = C.parsePrefill(location.search) || C.parsePrefill(location.hash.slice(1));
    if (location.search || /=/.test(location.hash)) history.replaceState(null, "", location.pathname);
    if (!x) return;
    riskForm.elements.side.value = x.stop < x.entry ? "long" : "short";
    riskForm.elements.entry.value = String(x.entry);
    riskForm.elements.stop.value = String(x.stop);
    if (x.fee !== null) riskForm.elements.feePct.value = String(x.fee);
    if (x.slip !== null) riskForm.elements.slippagePct.value = String(x.slip);
    var note = $("#prefillNote");
    note.dataset.coin = x.coin; note.dataset.price = String(x.entry);
    note.dataset.dist = (Math.abs(x.entry - x.stop) / x.entry * 100).toFixed(2);
    note.dataset.key = (x.edge ? "ex.edge" : "ex.market") + (x.stop < x.entry ? "" : "Up");
    note.hidden = false;
  })();
  function renderPrefillNote() {
    var note = $("#prefillNote");
    if (note.hidden) return;
    note.textContent = t(note.dataset.key, { coin: note.dataset.coin, price: note.dataset.price, dist: note.dataset.dist });
  }

  function riskInput() {
    var o = {};
    ["balance", "riskPct", "side", "entry", "stop", "take", "feePct", "slippagePct"].forEach(function (k) { o[k] = riskForm.elements[k].value; });
    o.costsInRisk = riskForm.elements.costsInRisk.checked;
    o.perp = riskForm.elements.perp.checked;
    if (o.perp) {
      PERP_FIELDS.forEach(function (k) { o[k] = riskForm.elements[k].value; });
      var r = perpRates[riskForm.elements.perpCoin.value];
      if (r && r.tiers) o.tiers = r.tiers;
      if (r && r.step) { o.step = r.step; o.minSize = r.min; }
    }
    return o;
  }

  // Perpetual contracts: funding rates and margin steps come from the files behind the Market page.
  // Without them (page opened elsewhere, no connection) the visitor simply types the rates.
  var PERP_FIELDS = ["leverage", "mmrPct", "fundingPct", "fundingH", "hours", "gapPct"];
  var perpRates = {}, perpTime = "";
  function showPerp() {
    $("#perpFields").hidden = !riskForm.elements.perp.checked;
    $("#perpAsof").textContent = riskForm.elements.perpCoin.value && perpTime ? t("perp.asof", { time: perpTime }) : "";
  }
  function useCoin() {
    var r = perpRates[riskForm.elements.perpCoin.value];
    if (r) {
      riskForm.elements.fundingPct.value = String(r.funding);
      riskForm.elements.fundingH.value = String(r.hours);
    }
    showPerp();
  }
  function getJson(u) { return fetch(u).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }
  if (window.fetch) Promise.all([getJson("../market/data/summary.json"), getJson("../market/data/margin.json")]).then(function (d) {
    if (!d[0] || !Array.isArray(d[0].coins)) return;
    var sel = riskForm.elements.perpCoin;
    d[0].coins.forEach(function (c) {
      if (!isFinite(c.funding_pct) || !(c.funding_interval_h > 0)) return;
      var m = d[1] && d[1].coins && d[1].coins[c.coin];
      perpRates[c.coin] = { funding: c.funding_pct, hours: c.funding_interval_h };
      if (m && Array.isArray(m.tiers) && m.tiers.length) { perpRates[c.coin].tiers = m.tiers; perpRates[c.coin].step = m.step; perpRates[c.coin].min = m.min; }
      var o = document.createElement("option");
      o.value = o.textContent = c.coin;
      sel.appendChild(o);
    });
    perpTime = String(d[0].updated_utc || "");
    $("#perpCoinRow").hidden = sel.options.length < 2;
    var want = $("#prefillNote").dataset.coin;
    if (want && perpRates[want]) { sel.value = want; useCoin(); renderRisk(); }
  });

  function usdt(v) { return fmt(v, Math.abs(v) >= 1 ? 2 : 4) + " USDT"; }
  function showSide() {
    var short = riskForm.elements.side.value === "short";
    riskForm.elements.stop.placeholder = t(short ? "risk.stopPhShort" : "risk.stopPh");
    $all(".quick button").forEach(function (b) { b.setAttribute("aria-pressed", String(C.num(b.dataset.risk) === C.num(riskForm.elements.riskPct.value))); });
  }
  $all(".quick button").forEach(function (b) {
    b.addEventListener("click", function () { riskForm.elements.riskPct.value = b.dataset.risk; renderRisk(); });
  });

  function renderRisk() {
    var input = riskInput();
    localStorage.setItem(RISK_KEY, JSON.stringify({ balance: input.balance, riskPct: input.riskPct, feePct: input.feePct, slippagePct: input.slippagePct, costsInRisk: input.costsInRisk,
      leverage: riskForm.elements.leverage.value, hours: riskForm.elements.hours.value, gapPct: riskForm.elements.gapPct.value }));
    showPerp();
    showSide();
    var box = $("#riskResult"), peek = $("#riskPeek");
    peek.hidden = true;
    // No prices yet: show a worked example with the visitor's own balance, risk and
    // costs, clearly labelled, instead of an empty card.
    var example = !input.entry || !input.stop;
    if (example) input = Object.assign({}, input, { side: "long", entry: "100", stop: "95", take: "110" });
    var p = C.buildPositionPlan(input);
    if (!p.ok) { box.innerHTML = '<ul class="error">' + p.errors.map(function (e) { return "<li>" + esc(tm(e)) + "</li>"; }).join("") + "</ul>"; return; }
    var rows = [
      [t("res.side"), esc(t(p.side === "long" ? "side.long" : "side.short"))],
      [t(p.costsInRisk ? "res.riskBudget" : "res.riskAmount"), usdt(p.riskAmount) + " (" + fmt(p.riskPct) + "%)"],
      [t("res.leverage"), esc(p.leverageExact <= 1 ? t("res.levNo", { x: fmt(p.notionalPct, 1) }) : t("res.levYes", { l: fmt(p.leverageExact), x: fmt(p.notionalPct, 1) }))],
      [t("res.stopDist"), fmt(p.stopDistancePct, 3) + "%"],
      [t("res.costsStop"), usdt(p.costsAtStop)],
      [t("res.lossStop"), '<span class="neg">' + usdt(p.lossAtStop) + " (" + fmt(p.lossAtStopPct) + "%)</span>"],
      [t("res.lossDouble"), usdt(p.lossDoubleCosts) + " (" + fmt(p.lossDoubleCostsPct) + "%)"]
    ];
    if (p.rr !== undefined) {
      rows.push([t("res.rr"), fmt(p.rr) + " (" + esc(t("res.rrNet", { x: fmt(p.netRR) })) + ")"]);
      rows.push([t("res.netProfit"), '<span class="' + signCls(p.netProfit) + '">' + usdt(p.netProfit) + "</span>"]);
      rows.push([t("res.beWin"), p.breakevenWinRate === null ? '<span class="neg">' + esc(t("res.beNone")) + "</span>" : fmt(p.breakevenWinRate, 1) + "%"]);
    }
    var x = p.perp, more = [];
    if (x) {
      if (x.hours && x.funding) more.push([t("perp.fund", { h: fmt(x.hours) }), esc(t(x.funding > 0 ? "perp.fundPay" : "perp.fundGet", { x: fmt(Math.abs(x.funding), 2) }))]);
      if (x.gapLoss !== undefined) more.push([t("perp.gapLoss", { g: fmt(x.gapPct) }), '<span class="neg">' + fmt(x.gapLoss, 2) + " USDT (" + fmt(x.gapLossPct) + "%)</span>"]);
      if (x.liq !== undefined) {
        more.push([t("perp.liq", { l: fmt(x.leverage) }), (x.liqFirst ? '<span class="neg">' : "<span>") + esc(t("perp.liqVal", { p: fmt(x.liq, x.liq >= 1000 ? 0 : x.liq >= 1 ? 3 : 6), d: fmt(x.liqDistPct) })) + "</span>"]);
        more.push([t("perp.below"), esc(t("perp.belowVal", { x: fmt(x.leverageBelow, 1) }))]);
        more.push([t("perp.margin"), fmt(x.margin) + " USDT"]);
      }
      // margin step of the chosen coin and size: shown in its field, where the visitor can replace it
      if (input.tiers && document.activeElement !== riskForm.elements.mmrPct) riskForm.elements.mmrPct.value = String(x.mmrPct);
    }
    rows = rows.concat(more);
    var head = '<div class="ticket-head">' +
      '<div class="ticket-k">' + esc(t("res.size")) + '</div>' +
      '<div class="ticket-v">' + fmt(p.size, 6) + ' <span>' + esc(t("res.coins")) + '</span></div>' +
      '<div class="ticket-sub">' + esc(t("res.notional")) + ': ' + fmt(p.notional) + ' USDT</div>' + (p.step ? '<div class="ticket-sub">' + esc(t("res.step", { s: fmt(p.step, 8) })) + '</div>' : "") + '</div>';
    if (example) head = '<p class="example-note">' + esc(t("risk.example")) + '</p>' + head;
    peek.innerHTML = '<span>' + esc(t("res.size")) + '</span><b>' + fmt(p.size, 6) + ' ' + esc(t("res.coins")) + '</b>';
    peek.hidden = example;
    box.innerHTML = head + '<table class="kv">' + rows.map(function (r) { return "<tr><th>" + esc(r[0]) + "</th><td>" + r[1] + "</td></tr>"; }).join("") + "</table>" +
      (p.warnings.length ? '<ul class="warn">' + p.warnings.map(function (w) { return "<li>" + esc(tm(w)) + "</li>"; }).join("") + "</ul>" : "");
  }
  // Typing a rate by hand means it is no longer the coin's rate.
  ["mmrPct", "fundingPct", "fundingH"].forEach(function (k) {
    riskForm.elements[k].addEventListener("input", function () { riskForm.elements.perpCoin.value = ""; });
  });
  riskForm.elements.perpCoin.addEventListener("change", function () { useCoin(); renderRisk(); });
  riskForm.addEventListener("input", function () { $("#copyHint").hidden = true; renderRisk(); });
  // Hide the phone bar while the full result card is on screen.
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (en) {
      document.body.classList.toggle("result-visible", en[0].isIntersecting);
    }, { threshold: 0.15 }).observe($("#riskResult"));
  }

  $("#riskToJournal").addEventListener("click", function () {
    var input = riskInput();
    // The result card may be showing the worked example: there is nothing of the
    // visitor's own to copy yet, so say what is missing and go to that field.
    if (!input.entry || !input.stop) {
      $("#copyHint").hidden = false;
      riskForm.elements[!input.entry ? "entry" : "stop"].focus();
      return;
    }
    var p = C.buildPositionPlan(input);
    if (!p.ok) { renderRisk(); return; }
    resetTradeForm();
    var f = tradeForm.elements;
    f.date.value = new Date().toISOString().slice(0, 10);
    f.side.value = p.side;
    f.entry.value = input.entry;
    f.stop.value = input.stop;
    f.size.value = p.size;
    showTab("journal");
    f.exit.focus();
  });

  // ------------------------------------------------------------ journal
  var tradeForm = $("#tradeForm");
  var FORM_FIELDS = ["id", "date", "symbol", "side", "entry", "stop", "exit", "size", "fees", "setup", "note"];

  function resetTradeForm() {
    tradeForm.reset();
    tradeForm.elements.id.value = "";
    tradeForm.elements.fees.value = "";
    $("#saveTrade").textContent = t("btn.add");
    $("#cancelEdit").hidden = true;
    $("#tradeErrors").textContent = "";
  }

  function tradeErrorList(codes) {
    return codes.map(function (c) { return t("tf." + c); }).join(", ");
  }

  tradeForm.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var f = tradeForm.elements;
    var raw = {};
    FORM_FIELDS.forEach(function (k) { raw[k] = f[k].value; });
    if (!raw.id) delete raw.id;
    var res = C.normaliseTrade(raw, currentCosts());
    if (!res.ok) { $("#tradeErrors").textContent = t("form.check", { list: tradeErrorList(res.errors) }); return; }
    var i = trades.findIndex(function (x) { return x.id === res.trade.id; });
    if (i >= 0) trades[i] = res.trade; else trades.push(res.trade);
    saveTrades(trades);
    resetTradeForm();
    renderAll();
  });
  $("#cancelEdit").addEventListener("click", resetTradeForm);

  function renderJournal() {
    var tbody = $("#tradesTable tbody");
    var sorted = trades.slice().sort(function (a, b) { return Date.parse(b.date) - Date.parse(a.date); });
    tbody.innerHTML = sorted.map(function (x) {
      return '<tr class="' + (x.demo ? "is-demo" : "") + '">' +
        "<td>" + esc(x.date.replace("T", " ")) + (x.demo ? ' <span class="tag demo">' + esc(t("tag.demo")) + "</span>" : "") + "</td>" +
        "<td>" + esc(x.symbol) + "</td>" +
        "<td>" + esc(t(x.side === "long" ? "side.long" : "side.short")) + "</td>" +
        "<td>" + fmt(x.entry, 8) + "</td>" +
        "<td>" + fmt(x.stop, 8) + "</td>" +
        "<td>" + fmt(x.exit, 8) + "</td>" +
        "<td>" + fmt(x.size, 8) + "</td>" +
        "<td>" + fmt(x.fees, 4) + (x.feesEstimated ? ' <span class="tag est" title="' + esc(t("tag.estTitle")) + '">' + esc(t("tag.est")) + "</span>" : "") + "</td>" +
        '<td class="' + signCls(x.netPnl) + '">' + fmt(x.netPnl, 4) + "</td>" +
        '<td class="' + signCls(x.r) + '">' + fmt(x.r, 2) + "</td>" +
        "<td>" + esc(x.setup) + (x.note ? ' <span class="muted" title="' + esc(x.note) + '">✎</span>' : "") + "</td>" +
        '<td class="rowact"><button class="link" data-edit="' + esc(x.id) + '">' + esc(t("row.edit")) + "</button> " +
        '<button class="link danger" data-del="' + esc(x.id) + '">' + esc(t("row.delete")) + "</button></td></tr>";
    }).join("");
    $("#emptyJournal").hidden = trades.length > 0;
    $("#tradesTable").hidden = !trades.length;
  }

  $("#tradesTable").addEventListener("click", function (ev) {
    var el = ev.target;
    if (el.dataset.del) {
      trades = trades.filter(function (x) { return x.id !== el.dataset.del; });
      saveTrades(trades);
      renderAll();
    } else if (el.dataset.edit) {
      var tr = trades.find(function (x) { return x.id === el.dataset.edit; });
      if (!tr) return;
      var f = tradeForm.elements;
      FORM_FIELDS.forEach(function (k) { f[k].value = tr[k] === null || tr[k] === undefined ? "" : tr[k]; });
      // the date input takes YYYY-MM-DD only; an estimated fee is left blank so it is re-estimated
      f.date.value = String(tr.date).slice(0, 10);
      if (tr.feesEstimated) f.fees.value = "";
      $("#saveTrade").textContent = t("btn.save");
      $("#cancelEdit").hidden = false;
      if (tradeForm.scrollIntoView) tradeForm.scrollIntoView({ behavior: "smooth" });
    }
  });

  function columnName(c) { return c === "empty" ? t("col.empty") : c; }

  $("#importFile").addEventListener("change", function (ev) {
    var file = ev.target.files[0];
    if (!file) return;
    var reader = new FileReader();
    reader.onload = function () {
      var res = C.importTradesCSV(reader.result, currentCosts());
      var box = $("#importReport");
      box.hidden = false;
      if (res.missingColumns.length) {
        box.innerHTML = '<p class="error">' + esc(t("imp.missing", { cols: res.missingColumns.map(columnName).join(", ") })) + "</p>";
      } else {
        // skip exact duplicates already in the journal
        var keyOf = function (x) { return [x.date, x.symbol, x.side, x.entry, x.exit, x.size].join("|"); };
        var have = {};
        trades.forEach(function (x) { have[keyOf(x)] = true; });
        var added = res.trades.filter(function (x) { return !have[keyOf(x)]; });
        trades = trades.concat(added);
        saveTrades(trades);
        box.innerHTML = "<p>" + esc(t("imp.summary", { added: added.length, dup: res.trades.length - added.length, bad: res.rejected.length })) + "</p>" +
          (res.feesEstimated ? '<p class="warn-text">' +
            esc((res.feesColumn ? t("imp.someFees", { n: res.feesEstimated }) : t("imp.noFeeCol")) + t("imp.feesTail", { costs: costsLabel() })) + "</p>" : "") +
          (res.rejected.length ? '<ul class="error">' + res.rejected.slice(0, 10).map(function (r) {
            return "<li>" + esc(t("imp.row", { line: r.line, errors: tradeErrorList(r.errors) })) + "</li>";
          }).join("") + "</ul>" : "");
        renderAll();
      }
      ev.target.value = "";
    };
    reader.readAsText(file);
  });

  $("#exportCsv").addEventListener("click", function () {
    var real = trades.filter(function (x) { return !x.demo; });
    var blob = new Blob(["\ufeff" + C.exportTradesCSV(real)], { type: "text/csv;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "journal_" + new Date().toISOString().slice(0, 10) + ".csv";
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  });

  function loadDemo() {
    trades = trades.filter(function (x) { return !x.demo; }).concat(C.demoTrades());
    saveTrades(trades);
    renderAll();
  }
  $("#loadDemo").addEventListener("click", loadDemo);
  // Buttons in the empty journal / empty statistics blocks.
  $all(".js-demo").forEach(function (b) { b.addEventListener("click", loadDemo); });
  $all(".js-import").forEach(function (b) { b.addEventListener("click", function () { $("#importFile").click(); }); });
  $all(".js-tojournal").forEach(function (b) { b.addEventListener("click", function () { showTab("journal"); window.scrollTo(0, 0); }); });
  $("#clearDemo").addEventListener("click", function () {
    trades = trades.filter(function (x) { return !x.demo; });
    saveTrades(trades);
    renderAll();
  });
  $("#clearAll").addEventListener("click", function () {
    if (!trades.length) return;
    if (!confirm(t("confirm.clear"))) return;
    trades = [];
    saveTrades(trades);
    renderAll();
  });

  // -------------------------------------------------------------- stats
  function groupTable(groups) {
    if (!groups.length) return '<p class="muted">' + esc(t("stats.noData")) + "</p>";
    return '<table class="small"><thead><tr><th></th><th>' + esc(t("g.trades")) + "</th><th>" + esc(t("g.wins")) + "</th><th>" +
      esc(t("g.net")) + "</th><th>" + esc(t("g.avgR")) + "</th><th>" + esc(t("g.pf")) + "</th></tr></thead><tbody>" +
      groups.map(function (g) {
        return "<tr><td>" + esc(g.key) + "</td><td>" + g.n + "</td><td>" + fmt(g.winRate, 1) + "%</td>" +
          '<td class="' + signCls(g.netPnl) + '">' + fmt(g.netPnl) + "</td>" +
          '<td class="' + signCls(g.avgR) + '">' + fmt(g.avgR, 2) + "</td><td>" + fmt(g.profitFactor) + "</td></tr>";
      }).join("") + "</tbody></table>";
  }

  function equitySvg(points) {
    if (points.length < 2) return '<p class="muted">' + esc(t("stats.needTwo")) + "</p>";
    var W = 640, H = 180, P = 8;
    var ys = points.map(function (p) { return p.equity; }).concat([0]);
    var min = Math.min.apply(null, ys), max = Math.max.apply(null, ys);
    if (max === min) max = min + 1;
    var x = function (i) { return P + i * (W - 2 * P) / (points.length - 1); };
    var y = function (v) { return H - P - (v - min) * (H - 2 * P) / (max - min); };
    var d = points.map(function (p, i) { return (i ? "L" : "M") + x(i).toFixed(1) + " " + y(p.equity).toFixed(1); }).join(" ");
    var last = points[points.length - 1].equity;
    return '<svg viewBox="0 0 ' + W + " " + H + '" class="equity" role="img" aria-label="' + esc(t("stats.equity")) + '">' +
      '<line x1="' + P + '" x2="' + (W - P) + '" y1="' + y(0).toFixed(1) + '" y2="' + y(0).toFixed(1) + '" class="zero"/>' +
      '<path d="' + d + '" class="' + (last >= 0 ? "up" : "down") + '"/></svg>' +
      '<p class="muted small"><bdi>' + esc(points[0].date.slice(0, 10)) + " — " + esc(points[points.length - 1].date.slice(0, 10)) + "</bdi>, " +
      esc(t("stats.total", { x: fmt(last) })) + "</p>";
  }

  function renderStats() {
    var s = C.summarise(trades);
    var v = C.verdict(s);
    $("#statsDemoNote").hidden = !trades.some(function (x) { return x.demo; });
    var est = $("#statsFeesNote");
    est.hidden = !s.feesEstimatedCount;
    est.textContent = s.feesEstimatedCount ? t("stats.feesNote", { n: s.feesEstimatedCount, total: s.n, costs: costsLabel() }) : "";
    $("#verdict").className = "card verdict " + v.level;
    $("#verdict").textContent = t("v." + v.level, v.params);
    $("#statsEmpty").hidden = s.n > 0;
    $("#statsBody").hidden = !s.n;
    if (!s.n) {
      $("#kpis").innerHTML = "";
      ["#equity", "#byYear", "#byMonth", "#bySetup", "#bySymbol"].forEach(function (id) { $(id).innerHTML = '<p class="muted">' + esc(t("stats.noData")) + "</p>"; });
      return;
    }
    var k = [
      [t("k.trades"), s.n],
      [t("k.net"), '<span class="' + signCls(s.netPnl) + '">' + fmt(s.netPnl) + " USDT</span>"],
      [t("k.fees"), fmt(s.fees) + " USDT" + (s.feesEstimatedCount ? '<br><span class="muted small">' + esc(t("k.feesPart")) + "</span>" : "")],
      [t("k.winRate"), fmt(s.winRate, 1) + "%"],
      [t("k.avgWL"), fmt(s.avgWin) + " / " + fmt(s.avgLoss)],
      [t("k.pf"), fmt(s.profitFactor)],
      [t("k.exp"), '<span class="' + signCls(s.expectancy) + '">' + fmt(s.expectancy, 4) + " USDT</span>"],
      [t("k.avgR"), s.rCount ? fmt(s.avgR, 3) + (s.avgRLow !== undefined ? '<br><span class="muted small">' + esc(t("k.ci", { lo: fmt(s.avgRLow, 2), hi: fmt(s.avgRHigh, 2) })) + "</span>" : "") : '<span class="muted small">' + esc(t("k.noStops")) + "</span>"],
      [t("k.dd"), '<span class="neg">' + fmt(s.maxDrawdown) + " USDT</span>"],
      [t("k.streak"), s.maxLosingStreak]
    ];
    $("#kpis").innerHTML = k.map(function (x) { return '<div class="kpi"><div class="k">' + esc(x[0]) + '</div><div class="v">' + x[1] + "</div></div>"; }).join("");
    $("#equity").innerHTML = equitySvg(s.equity);
    $("#byYear").innerHTML = groupTable(C.byYear(trades));
    $("#byMonth").innerHTML = groupTable(C.byMonth(trades));
    $("#bySetup").innerHTML = groupTable(C.bySetup(trades));
    $("#bySymbol").innerHTML = groupTable(C.bySymbol(trades));
  }

  function renderAll() {
    $("#demoBanner").hidden = !trades.some(function (x) { return x.demo; });
    renderJournal();
    if ($("#tab-stats").classList.contains("active")) renderStats();
  }

  applyStaticText();
  renderRisk();
  renderAll();
  var start = (location.hash || "").slice(1);
  if (["risk", "journal", "stats"].indexOf(start) !== -1) showTab(start);
})();
