/*
 * Algorithmic Trading AI — Tools core logic (no DOM, no network).
 * Risk calculator, trade journal normalisation, CSV import/export and
 * honest statistics. Works in the browser (window.TPCore) and in Node
 * (require('./core.js')) so the same formulas are covered by tests.
 *
 * Position sizing mirrors services/risk_manager.py of the Telegram bot,
 * so the site and the bot give the same numbers for the same inputs.
 */
(function (root) {
  "use strict";

  function num(v) {
    if (v === null || v === undefined) return NaN;
    if (typeof v === "number") return isFinite(v) ? v : NaN;
    var s = String(v).trim().replace(/\s/g, "").replace(",", ".");
    if (s === "") return NaN;
    var n = Number(s);
    return isFinite(n) ? n : NaN;
  }

  /**
   * A number typed into the calculator, strictly: NaN for anything unclear. "50,000" is refused, because it is fifty
   * thousand for some people and fifty for others. "50 000", "50,000.5", "1,000,000" and "0,05" are clear.
   */
  function field(v) {
    if (typeof v === "number") return isFinite(v) ? v : NaN;
    var s = String(v).replace(/\s/g, "");
    if (/^\d{1,3}(,\d{3})+\.\d+$/.test(s) || /^[1-9]\d{0,2}(,\d{3}){2,}$/.test(s)) s = s.replace(/,/g, "");
    else if (/^[1-9]\d{0,2},\d{3}$/.test(s)) return NaN;
    if (!/^[+-]?(\d+([.,]\d*)?|[.,]\d+)$/.test(s)) return NaN;
    var n = Number(s.replace(",", "."));
    return isFinite(n) ? n : NaN;
  }

  /** Down to a whole number of steps: a size is never rounded up past the risk limit. */
  function floorTo(v, step) {
    var n = Math.floor(v / step + 1e-9), d = Math.max(0, Math.ceil(-Math.log(step) / Math.LN10 - 1e-9));
    return round(n * step, Math.min(12, d + (round(step, d) === step ? 0 : 6)));
  }

  function round(v, digits) {
    var p = Math.pow(10, digits);
    return Math.round(v * p) / p;
  }

  /** A message for the UI to translate: code from i18n.js plus parameters. */
  function msg(code, params) { return { code: code, params: params || {} }; }

  // ---------------------------------------------------------------- risk

  /**
   * Build a position plan. Inputs:
   *  balance, riskPct, entry, stop, take (optional),
   *  side (optional, "long" or "short"): the stop must then be on the right side of the entry,
   *  step, minSize (optional): size step and smallest size of the contract in coins. The size is always rounded down.
   *  feePct (per side, e.g. 0.05), slippagePct (per side, e.g. 0.03)
   * Perpetual contracts (perp: true), all optional:
   *  fundingPct (per payment, signed: a positive rate is paid by longs), fundingH (hours between payments), hours (holding time),
   *  gapPct (the stop fills this much worse than its price), leverage and mmrPct (maintenance margin) for the isolated
   *  liquidation price, tiers [[largest size in coins, mmr %, highest leverage], ...] instead of mmrPct.
   * Returns { ok, errors[], warnings[], ...numbers }; errors and warnings are
   * { code, params } messages translated by i18n.js.
   */
  function buildPositionPlan(input) {
    var errors = [];
    var warnings = [];
    var given = function (k) { return !isBlank(input[k]); };
    var read = function (k, label) {                     // a filled field that is not a clear number stops the calculation
      if (!given(k)) return NaN;
      var v = field(input[k]);
      if (isNaN(v)) errors.push(msg("err.number", { k: label }));
      return v;
    };
    var balance = read("balance", "risk.balance");
    var riskPct = read("riskPct", "risk.riskPct");
    var entry = read("entry", "risk.entry");
    var stop = read("stop", "risk.stop");
    var take = read("take", "risk.take");
    // Costs left out by a caller are zero; an emptied field on the page is a question, not a zero.
    var cost = function (k, label) {
      if (input[k] === undefined || input[k] === null) return 0;
      if (!given(k)) { errors.push(msg("err.number", { k: label })); return 0; }
      return read(k, label);
    };
    var feePct = cost("feePct", "risk.fee");
    var slipPct = cost("slippagePct", "risk.slip");
    if (errors.length) return { ok: false, errors: errors, warnings: warnings };

    if (!(balance > 0)) errors.push(msg("err.balance"));
    if (!(riskPct > 0)) errors.push(msg("err.riskPct"));
    else if (riskPct > 100) errors.push(msg("err.riskMax"));
    if (!(entry > 0)) errors.push(msg("err.entry"));
    if (!(stop > 0)) errors.push(msg("err.stop"));
    if (entry > 0 && stop > 0 && entry === stop) errors.push(msg("err.stopEqEntry"));
    else if (entry > 0 && stop > 0 && input.side === "long" && stop > entry) errors.push(msg("err.stopLong"));
    else if (entry > 0 && stop > 0 && input.side === "short" && stop < entry) errors.push(msg("err.stopShort"));
    if (given("take") && !(take > 0)) errors.push(msg("err.take"));
    if (feePct < 0 || slipPct < 0) errors.push(msg("err.costsNeg"));
    else if (feePct > 10 || slipPct > 10) errors.push(msg("err.costsMax"));
    var perp = input.perp === true, f = {};
    if (perp) {
      ["fundingPct", "fundingH", "hours", "gapPct", "leverage", "mmrPct"].forEach(function (k) {
        f[k] = isBlank(input[k]) ? null : field(input[k]);
        if (f[k] !== null && (isNaN(f[k]) || (k !== "fundingPct" && f[k] < 0))) f.bad = true;
      });
      if (f.bad || f.fundingH === 0 || f.leverage === 0 || f.gapPct >= 100 || f.mmrPct >= 100) errors.push(msg("err.perp"));
    }
    if (errors.length) return { ok: false, errors: errors, warnings: warnings };

    var side = stop < entry ? "long" : "short";
    var hasTake = take > 0;
    if (hasTake) {
      if (side === "long" && take <= entry) errors.push(msg("err.takeLong"));
      if (side === "short" && take >= entry) errors.push(msg("err.takeShort"));
      if (errors.length) return { ok: false, errors: errors, warnings: warnings };
    }

    if (riskPct > 2) warnings.push(msg("warn.riskHigh", { loss: round(100 * (1 - Math.pow(1 - riskPct / 100, 10)), 1) }));

    var riskAmount = balance * riskPct / 100;
    var stopDistance = Math.abs(entry - stop);
    // Costs: fee + slippage on entry and on exit (round trip)
    var costRate = (feePct + slipPct) / 100;
    // costsInRisk: the risk limit covers the whole loss at the Stop Loss, costs included.
    // Otherwise (same as risk_manager.py) the limit covers only the price move to the stop.
    var costsIn = input.costsInRisk === true || input.costsInRisk === "1" || input.costsInRisk === "on";
    // Funding as a share of the position value: above zero the trader pays, below zero the trader receives.
    // Only funding that is paid goes into the risk limit: a rate can turn, so expected income never makes the size larger.
    var funding = perp && f.fundingPct && f.fundingH && f.hours ? (side === "long" ? 1 : -1) * f.fundingPct / 100 * f.hours / f.fundingH : 0;
    var fundingPaid = Math.max(0, funding);
    var size = costsIn ? riskAmount / (stopDistance + costRate * (entry + stop) + fundingPaid * entry) : riskAmount / stopDistance;
    var step = input.step > 0 ? input.step : 0.000001;
    size = floorTo(size, step);
    if (!(size > 0) || size < (input.minSize || 0)) return { ok: false, errors: [msg("err.tooSmall", { x: Math.max(step, input.minSize || 0) })], warnings: warnings };
    var notional = size * entry;
    var leverageExact = notional / balance;
    var leverage = Math.max(1, Math.round(leverageExact));

    var exitAtStopNotional = size * stop;
    var costsAtStop = notional * costRate + exitAtStopNotional * costRate;
    var lossAtStop = size * stopDistance + costsAtStop + notional * fundingPaid;

    var result = {
      ok: true,
      errors: errors,
      warnings: warnings,
      side: side,
      balance: balance,
      riskPct: riskPct,
      riskAmount: round(riskAmount, 4),
      costsInRisk: costsIn,
      stopDistance: stopDistance,
      stopDistancePct: round(stopDistance / entry * 100, 4),
      size: size,
      step: input.step > 0 ? step : null,
      notional: round(notional, 2),
      leverageExact: round(leverageExact, 2),
      leverage: leverage,
      costsAtStop: round(costsAtStop, 4),
      lossAtStop: round(lossAtStop, 4),
      lossAtStopPct: round(lossAtStop / balance * 100, 3),
      notionalPct: round(notional / balance * 100, 1),
      // same size, fee and slippage twice as high
      lossDoubleCosts: round(lossAtStop + costsAtStop, 4),
      lossDoubleCostsPct: round((lossAtStop + costsAtStop) / balance * 100, 3)
    };

    if (perp) result.perp = perpPart();

    if (costsAtStop + notional * fundingPaid > riskAmount * 0.2) {
      warnings.push(msg("warn.costsEat"));
    }

    if (hasTake) {
      var rewardDistance = Math.abs(take - entry);
      var grossProfit = size * rewardDistance;
      var costsAtTake = notional * costRate + size * take * costRate;
      var netProfit = grossProfit - costsAtTake - notional * fundingPaid;
      result.rr = round(rewardDistance / stopDistance, 2);
      result.grossProfit = round(grossProfit, 4);
      result.costsAtTake = round(costsAtTake, 4);
      result.netProfit = round(netProfit, 4);
      result.netRR = round(netProfit / lossAtStop, 2);
      // win rate at which this trade breaks even after costs
      result.breakevenWinRate = netProfit > 0 ? round(lossAtStop / (lossAtStop + netProfit) * 100, 1) : null;    // null: no win rate is enough
      if (netProfit <= 0) warnings.push(msg("warn.noProfit"));
    }

    if (leverageExact > 10 && !(result.perp && result.perp.liq)) warnings.push(msg("warn.leverage"));

    return result;

    function perpPart() {
      var long = side === "long", x = { funding: round(notional * funding, 4), hours: f.hours || 0 };
      var L = f.leverage, mmr = f.mmrPct, exit = null;
      if (f.gapPct) {
        exit = stop * (1 + (long ? -1 : 1) * f.gapPct / 100);
        x.gapPct = f.gapPct;
        x.gapLoss = size * Math.abs(entry - exit) + (notional + size * exit) * costRate + notional * fundingPaid;
      }
      if (Array.isArray(input.tiers) && input.tiers.length) {
        var tier = input.tiers.filter(function (q) { return size <= q[0]; })[0] || input.tiers[input.tiers.length - 1];
        mmr = tier[1];
        if (L > tier[2]) warnings.push(msg("warn.maxLever", { x: tier[2] }));
      }
      x.mmrPct = mmr;
      if (L && mmr !== null) {
        // Isolated margin, USDT-margined. Liquidation when margin + profit or loss = value at that price x (maintenance margin + fee).
        var k = (mmr + feePct) / 100;
        var at = function (inv) { return long ? entry * (1 - inv) / (1 - k) : entry * (1 + inv) / (1 + k); };
        var inv = long ? 1 - stop * (1 - k) / entry : stop * (1 + k) / entry - 1;      // 1/leverage at which liquidation meets the stop
        x.leverage = L;
        x.margin = round(notional / L, 2);
        x.liq = Math.max(0, at(1 / L));
        x.liqDistPct = round(Math.abs(entry - x.liq) / entry * 100, 2);
        var top = 1 / inv;
        x.leverageBelow = top >= 10 ? Math.floor(top) : Math.floor(top * 10) / 10;
        x.liqFirst = long ? x.liq >= stop : x.liq <= stop;
        if (x.liqFirst) warnings.push(msg("warn.liqFirst", { l: L, m: x.leverageBelow }));
        else if (exit !== null && (long ? x.liq >= exit : x.liq <= exit)) {
          x.gapLiq = true;
          x.gapLoss = notional / L + notional * costRate + notional * fundingPaid;       // isolated: the margin, plus what was already paid
          warnings.push(msg("warn.gapLiq"));
        }
        if (notional / L > balance) warnings.push(msg("warn.margin"));
      }
      if (x.liqFirst) delete x.gapLoss;
      if (x.gapLoss !== undefined) { x.gapLossPct = round(x.gapLoss / balance * 100, 2); x.gapLoss = round(x.gapLoss, 4); }
      return x;
    }
  }

  // ------------------------------------------------------------- journal

  var FIELD_ALIASES = {
    date: ["date", "time", "close time", "closed", "exit time", "close date"],
    symbol: ["symbol", "pair", "instrument", "ticker"],
    side: ["side", "direction", "type"],
    entry: ["entry", "entry price", "open price", "avg entry"],
    stop: ["stop", "stop loss", "sl", "stop price"],
    exit: ["exit", "exit price", "close price", "avg exit"],
    size: ["size", "qty", "quantity", "amount"],
    fees: ["fees", "fee", "commission"],
    feesEstimated: ["fees estimated"],
    setup: ["setup", "strategy", "tag"],
    note: ["note", "notes", "comment"]
  };

  function normaliseHeader(h) {
    return String(h || "").trim().toLowerCase().replace(/^\ufeff/, "").replace(/[_]+/g, " ");
  }

  function mapHeaders(headers) {
    var map = {};
    headers.forEach(function (h, i) {
      var n = normaliseHeader(h);
      Object.keys(FIELD_ALIASES).forEach(function (field) {
        if (map[field] === undefined && FIELD_ALIASES[field].indexOf(n) !== -1) map[field] = i;
      });
    });
    return map;
  }

  function parseSide(v) {
    var s = String(v || "").trim().toLowerCase();
    if (["long", "buy", "l", "b"].indexOf(s) !== -1) return "long";
    if (["short", "sell", "s"].indexOf(s) !== -1) return "short";
    return "";
  }

  function pad2(n) { return String(n).padStart(2, "0"); }

  /**
   * Normalise a date to ISO: "YYYY-MM-DD" or "YYYY-MM-DDTHH:MM[:SS]".
   * Accepts ISO dates and the Russian/European dd.mm.yyyy form, with an
   * optional time. Slash dates are rejected: 03/04/2026 is ambiguous.
   * Returns "" when the date is invalid.
   */
  function parseDate(v) {
    var s = String(v || "").trim();
    if (!s) return "";
    var m = s.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{1,2}):(\d{2})(?::(\d{2}))?)?/);
    var y, mo, d, h, mi, se;
    if (m) { y = +m[1]; mo = +m[2]; d = +m[3]; h = m[4]; mi = m[5]; se = m[6]; }
    else {
      m = s.match(/^(\d{1,2})\.(\d{1,2})\.(\d{4})(?:[ T,]+(\d{1,2}):(\d{2})(?::(\d{2}))?)?$/);
      if (!m) return "";
      d = +m[1]; mo = +m[2]; y = +m[3]; h = m[4]; mi = m[5]; se = m[6];
    }
    if (mo < 1 || mo > 12 || d < 1) return "";
    var dim = new Date(Date.UTC(y, mo, 0)).getUTCDate();
    if (d > dim) return "";
    var out = y + "-" + pad2(mo) + "-" + pad2(d);
    if (h !== undefined) {
      if (+h > 23 || +mi > 59 || (se !== undefined && +se > 59)) return "";
      out += "T" + pad2(h) + ":" + mi + (se !== undefined ? ":" + se : "");
    }
    return out;
  }

  var DEFAULT_COSTS = { feePct: 0.05, slippagePct: 0.03 };

  /** Round-trip costs (fee + slippage on entry and exit) for a trade. */
  function estimateCosts(entry, exit, size, costs) {
    var c = costs || DEFAULT_COSTS;
    var fee = isNaN(num(c.feePct)) ? DEFAULT_COSTS.feePct : num(c.feePct);
    var slip = isNaN(num(c.slippagePct)) ? DEFAULT_COSTS.slippagePct : num(c.slippagePct);
    return round((entry * size + exit * size) * (fee + slip) / 100, 8);
  }

  function isBlank(v) { return v === null || v === undefined || String(v).trim() === ""; }

  /**
   * Validate and compute derived fields of one trade.
   * When fees are blank they are estimated from `costs` (calculator
   * settings, default 0.05 % fee + 0.03 % slippage per side) and the trade
   * is flagged feesEstimated, so statistics are never shown without costs.
   */
  function normaliseTrade(raw, costs) {
    var feesBlank = isBlank(raw.fees) || isNaN(num(raw.fees));
    var t = {
      id: raw.id || ("t" + Date.now().toString(36) + Math.random().toString(36).slice(2, 7)),
      date: parseDate(raw.date),
      symbol: String(raw.symbol || "").trim().toUpperCase(),
      side: parseSide(raw.side),
      entry: num(raw.entry),
      stop: num(raw.stop),
      exit: num(raw.exit),
      size: num(raw.size),
      fees: feesBlank ? 0 : Math.abs(num(raw.fees)),
      feesEstimated: !feesBlank && (raw.feesEstimated === true || String(raw.feesEstimated).trim().toLowerCase() === "true"),
      setup: String(raw.setup || "").trim(),
      note: String(raw.note || "").trim(),
      demo: !!raw.demo
    };
    var errors = [];
    if (!t.date) errors.push("date");
    if (!t.symbol) errors.push("symbol");
    if (!t.side) errors.push("side");
    if (!(t.entry > 0)) errors.push("entry");
    if (!(t.exit > 0)) errors.push("exit");
    if (!(t.size > 0)) errors.push("size");
    if (!isNaN(t.stop) && t.stop > 0 && t.entry > 0) {
      if (t.side === "long" && t.stop >= t.entry) errors.push("stopLong");
      if (t.side === "short" && t.stop <= t.entry) errors.push("stopShort");
    }
    if (errors.length) return { ok: false, errors: errors, trade: t };

    if (feesBlank) {
      t.fees = estimateCosts(t.entry, t.exit, t.size, costs);
      t.feesEstimated = true;
    }
    var dir = t.side === "long" ? 1 : -1;
    t.grossPnl = round(dir * (t.exit - t.entry) * t.size, 8);
    t.netPnl = round(t.grossPnl - t.fees, 8);
    if (t.stop > 0) {
      var initialRisk = Math.abs(t.entry - t.stop) * t.size;
      t.r = initialRisk > 0 ? round(t.netPnl / initialRisk, 4) : null;
    } else {
      t.stop = null;
      t.r = null;
    }
    return { ok: true, errors: [], trade: t };
  }

  // ------------------------------------------------------------------ CSV

  function detectDelimiter(firstLine) {
    var counts = { ",": 0, ";": 0, "\t": 0 };
    var inQ = false;
    for (var i = 0; i < firstLine.length; i++) {
      var c = firstLine[i];
      if (c === '"') inQ = !inQ;
      else if (!inQ && counts[c] !== undefined) counts[c]++;
    }
    var best = ",";
    Object.keys(counts).forEach(function (d) { if (counts[d] > counts[best]) best = d; });
    return best;
  }

  function parseCSV(text) {
    text = String(text || "").replace(/\r\n?/g, "\n");
    var firstLine = text.split("\n")[0] || "";
    var d = detectDelimiter(firstLine);
    var rows = [];
    var row = [];
    var field = "";
    var inQ = false;
    for (var i = 0; i < text.length; i++) {
      var c = text[i];
      if (inQ) {
        if (c === '"') {
          if (text[i + 1] === '"') { field += '"'; i++; } else inQ = false;
        } else field += c;
      } else if (c === '"') inQ = true;
      else if (c === d) { row.push(field); field = ""; }
      else if (c === "\n") { row.push(field); rows.push(row); row = []; field = ""; }
      else field += c;
    }
    if (field !== "" || row.length) { row.push(field); rows.push(row); }
    return rows.filter(function (r) { return r.some(function (x) { return String(x).trim() !== ""; }); });
  }

  /** Import trades from CSV text. Returns { trades, rejected[{line, errors}], missingColumns }. */
  function importTradesCSV(text, costs) {
    var rows = parseCSV(text);
    if (!rows.length) return { trades: [], rejected: [], missingColumns: ["empty"] };
    var map = mapHeaders(rows[0]);
    var required = ["date", "symbol", "side", "entry", "exit", "size"];
    var missing = required.filter(function (f) { return map[f] === undefined; });
    if (missing.length) return { trades: [], rejected: [], missingColumns: missing };
    var trades = [];
    var rejected = [];
    for (var i = 1; i < rows.length; i++) {
      var r = rows[i];
      var raw = {};
      Object.keys(map).forEach(function (f) { raw[f] = unguardCell(r[map[f]]); });
      var res = normaliseTrade(raw, costs);
      if (res.ok) trades.push(res.trade); else rejected.push({ line: i + 1, errors: res.errors });
    }
    var estimated = trades.filter(function (t) { return t.feesEstimated; }).length;
    return { trades: trades, rejected: rejected, missingColumns: [], feesColumn: map.fees !== undefined, feesEstimated: estimated };
  }

  var EXPORT_FIELDS = ["date", "symbol", "side", "entry", "stop", "exit", "size", "fees", "fees_estimated", "setup", "note"];
  var EXPORT_KEYS = { fees_estimated: "feesEstimated" };

  // Spreadsheet apps run cells starting with these as formulas (CSV injection).
  var FORMULA_START = /^[=+\-@\t\r]/;

  function csvCell(v) {
    var s = v === null || v === undefined ? "" : String(v);
    // Numbers are safe; any text that a spreadsheet would treat as a formula
    // gets a leading apostrophe so it stays plain text.
    if (typeof v !== "number" && FORMULA_START.test(s)) s = "'" + s;
    if (/[",;\n]/.test(s)) s = '"' + s.replace(/"/g, '""') + '"';
    return s;
  }

  /** Undo the export guard on import: "'=x" -> "=x". */
  function unguardCell(v) {
    var s = v === undefined ? v : String(v);
    if (s && s[0] === "'" && FORMULA_START.test(s.slice(1))) return s.slice(1);
    return s;
  }

  function exportTradesCSV(trades) {
    var lines = [EXPORT_FIELDS.join(",")];
    trades.forEach(function (t) {
      lines.push(EXPORT_FIELDS.map(function (f) { return csvCell(t[EXPORT_KEYS[f] || f]); }).join(","));
    });
    return lines.join("\n") + "\n";
  }

  // ---------------------------------------------------------------- stats

  function mean(a) { return a.reduce(function (s, x) { return s + x; }, 0) / a.length; }

  function stdev(a) {
    if (a.length < 2) return NaN;
    var m = mean(a);
    return Math.sqrt(a.reduce(function (s, x) { return s + (x - m) * (x - m); }, 0) / (a.length - 1));
  }

  // two-sided 97.5 % Student t quantiles for small samples, 1.96 beyond
  var T975 = [0, 12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
    2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
    2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042];
  function tCrit(df) { return df < T975.length ? T975[df] : (df < 60 ? 2.0 : 1.96); }

  function sortByDate(trades) {
    return trades.slice().sort(function (a, b) { return Date.parse(a.date) - Date.parse(b.date); });
  }

  function summarise(trades) {
    var n = trades.length;
    var out = { n: n };
    if (!n) return out;
    var pnl = trades.map(function (t) { return t.netPnl; });
    var wins = trades.filter(function (t) { return t.netPnl > 0; });
    var losses = trades.filter(function (t) { return t.netPnl < 0; });
    var grossWin = wins.reduce(function (s, t) { return s + t.netPnl; }, 0);
    var grossLoss = -losses.reduce(function (s, t) { return s + t.netPnl; }, 0);
    out.netPnl = round(pnl.reduce(function (s, x) { return s + x; }, 0), 4);
    out.fees = round(trades.reduce(function (s, t) { return s + t.fees; }, 0), 4);
    out.feesEstimatedCount = trades.filter(function (t) { return t.feesEstimated; }).length;
    out.wins = wins.length;
    out.losses = losses.length;
    out.winRate = round(wins.length / n * 100, 1);
    out.avgWin = wins.length ? round(grossWin / wins.length, 4) : null;
    out.avgLoss = losses.length ? round(-grossLoss / losses.length, 4) : null;
    out.profitFactor = grossLoss > 0 ? round(grossWin / grossLoss, 2) : (grossWin > 0 ? Infinity : null);
    out.expectancy = round(out.netPnl / n, 4);

    var rs = trades.filter(function (t) { return typeof t.r === "number" && isFinite(t.r); }).map(function (t) { return t.r; });
    out.rCount = rs.length;
    if (rs.length) {
      out.avgR = round(mean(rs), 3);
      out.totalR = round(rs.reduce(function (s, x) { return s + x; }, 0), 2);
      if (rs.length >= 2) {
        var half = tCrit(rs.length - 1) * stdev(rs) / Math.sqrt(rs.length);
        out.avgRLow = round(mean(rs) - half, 3);
        out.avgRHigh = round(mean(rs) + half, 3);
      }
    }

    // drawdown and streaks in date order
    var sorted = sortByDate(trades);
    var eq = 0, peak = 0, maxDD = 0, streak = 0, maxStreak = 0;
    out.equity = [];
    sorted.forEach(function (t) {
      eq += t.netPnl;
      if (eq > peak) peak = eq;
      if (peak - eq > maxDD) maxDD = peak - eq;
      if (t.netPnl < 0) { streak++; if (streak > maxStreak) maxStreak = streak; } else streak = 0;
      out.equity.push({ date: t.date, equity: round(eq, 4) });
    });
    out.maxDrawdown = round(maxDD, 4);
    out.maxLosingStreak = maxStreak;
    return out;
  }

  /**
   * Verdict level (translated by i18n.js as "v.<level>"). Never calls a strategy profitable unless the
   * 95 % interval of average R is above zero with at least 30 trades.
   */
  function verdict(s) {
    if (!s.n) return { level: "none", params: {} };
    if (s.n < 30) {
      return { level: "few", params: { n: s.n } };
    }
    if (s.rCount >= 30 && s.avgRLow !== undefined) {
      if (s.avgRLow > 0) return { level: "edge", params: {} };
      if (s.avgRHigh < 0) return { level: "negative", params: {} };
      return { level: "unclear", params: {} };
    }
    return { level: "needStops", params: {} };
  }

  function groupBy(trades, keyFn) {
    var groups = {};
    trades.forEach(function (t) {
      var k = keyFn(t) || "—";
      (groups[k] = groups[k] || []).push(t);
    });
    return Object.keys(groups).sort().map(function (k) {
      var s = summarise(groups[k]);
      delete s.equity;
      s.key = k;
      return s;
    });
  }

  function byYear(trades) { return groupBy(trades, function (t) { return String(new Date(Date.parse(t.date)).getUTCFullYear()); }); }
  function byMonth(trades) { return groupBy(trades, function (t) { var d = new Date(Date.parse(t.date)); return d.getUTCFullYear() + "-" + String(d.getUTCMonth() + 1).padStart(2, "0"); }); }
  function bySetup(trades) { return groupBy(trades, function (t) { return t.setup; }); }
  function bySymbol(trades) { return groupBy(trades, function (t) { return t.symbol; }); }

  // ----------------------------------------------------------------- demo

  /** Deterministic demo trades. Always flagged demo:true. */
  function demoTrades() {
    var seed = 7;
    function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    var symbols = ["BTC-USDT", "ETH-USDT", "SOL-USDT"];
    var setups = ["breakout", "pullback"];
    var out = [];
    var start = Date.UTC(2026, 8, 1);
    for (var i = 0; i < 24; i++) {
      var side = rnd() < 0.5 ? "long" : "short";
      var entry = 100;
      var risk = 2;
      var stop = side === "long" ? entry - risk : entry + risk;
      var rMult = rnd() < 0.45 ? 1 + rnd() * 2 : -(0.6 + rnd() * 0.4);
      var exit = side === "long" ? entry + rMult * risk : entry - rMult * risk;
      var size = 5;
      out.push(normaliseTrade({
        id: "demo" + i,
        date: new Date(start + i * 3 * 86400000).toISOString().slice(0, 10),
        symbol: symbols[i % 3], side: side, entry: entry, stop: stop,
        exit: round(exit, 2), size: size, fees: round(entry * size * 0.0005 * 2, 4),
        setup: setups[i % 2], note: "demo", demo: true
      }).trade);
    }
    return out;
  }

  // ------------------------------------------------------- Market prefill

  // Plain decimals, plus the "4.5e-7" form JavaScript prints for very small
  // prices; a positive exponent (1e400) is never a price.
  var PRICE_RE = /^\d{1,12}(\.\d{1,15})?(e-\d{1,2})?$/;
  var COIN_RE = /^[A-Za-z0-9]{1,12}(-[A-Za-z0-9]{1,12}){0,2}$/;

  /**
   * Read the example the Market page hands over in the address:
   * ?coin=BTC&entry=47345&stop=46517&fee=0.05&slip=0.03
   * Returns null unless every given value is clean: entry and stop are plain
   * positive decimals and differ, fee and slippage (optional) are decimals
   * from 0 to below 1, coin (optional) is letters, digits and dashes. One bad
   * value rejects the whole hand-over, so no field is filled from it.
   */
  function parsePrefill(search) {
    var q;
    try { q = new URLSearchParams(search || ""); } catch (e) { return null; }
    var rawEntry = q.get("entry"), rawStop = q.get("stop");
    if (rawEntry === null || rawStop === null) return null;
    if (!PRICE_RE.test(rawEntry) || !PRICE_RE.test(rawStop)) return null;
    var entry = Number(rawEntry), stop = Number(rawStop);
    if (!(isFinite(entry) && isFinite(stop) && entry > 0 && stop > 0) || entry === stop) return null;
    var out = { coin: "", entry: entry, stop: stop, fee: null, slip: null, edge: q.get("from") === "edge" };
    var coin = q.get("coin");
    if (coin !== null && coin !== "") {
      if (!COIN_RE.test(coin)) return null;
      out.coin = coin.toUpperCase();
    }
    var keys = { fee: "fee", slip: "slip" };
    for (var k in keys) {
      var raw = q.get(k);
      if (raw === null || raw === "") continue;
      if (!PRICE_RE.test(raw)) return null;
      var v = Number(raw);
      if (!(v >= 0 && v < 1)) return null;
      out[k] = v;
    }
    return out;
  }

  var api = {
    parsePrefill: parsePrefill,
    num: num,
    parseDate: parseDate,
    estimateCosts: estimateCosts,
    DEFAULT_COSTS: DEFAULT_COSTS,
    buildPositionPlan: buildPositionPlan,
    normaliseTrade: normaliseTrade,
    parseCSV: parseCSV,
    importTradesCSV: importTradesCSV,
    exportTradesCSV: exportTradesCSV,
    summarise: summarise,
    verdict: verdict,
    byYear: byYear,
    byMonth: byMonth,
    bySetup: bySetup,
    bySymbol: bySymbol,
    demoTrades: demoTrades
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.TPCore = api;
})(typeof self !== "undefined" ? self : this);
