/* Anonymous page and event counts via GoatCounter: no cookies, no personal data.
 * Inactive until CODE is set. When CODE is empty nothing is loaded from any third party.
 * Pages call window.ataiEvent("name") for game and share events. */
(function () {
  "use strict";
  var CODE = "algotradingai"; // GoatCounter site code, e.g. "algotradingai" -> https://algotradingai.goatcounter.com
  var queue = [];
  window.ataiEvent = function (name) {
    if (!CODE) return;
    if (window.goatcounter && window.goatcounter.count) {
      window.goatcounter.count({ path: "event/" + name, title: name, event: true });
    } else {
      queue.push(name);
    }
  };
  if (!CODE || ["risksail.com", "dmberezhkov.github.io"].indexOf(location.hostname) < 0) return;
  var s = document.createElement("script");
  s.async = true;
  s.src = "https://gc.zgo.at/count.js";
  s.setAttribute("data-goatcounter", "https://" + CODE + ".goatcounter.com/count");
  s.onload = function () {
    var t = setInterval(function () {
      if (window.goatcounter && window.goatcounter.count) {
        clearInterval(t);
        queue.splice(0).forEach(window.ataiEvent);
      }
    }, 300);
    setTimeout(function () { clearInterval(t); }, 10000);
  };
  document.head.appendChild(s);
})();
