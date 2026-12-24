(function () {
  "use strict";
  function pad(n) { return (n < 10 ? "0" : "") + n; }

  var reviewBy = document.body.getAttribute("data-review-by");
  var now = new Date();
  var today = now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate());
  if (reviewBy && today > reviewBy) {
    document.getElementById("stale").hidden = false;
  }

  var articles = Array.prototype.slice.call(document.querySelectorAll("article[lang]"));
  if (articles.length < 2) { return; }
  var nav = document.getElementById("language");
  var buttons = [];

  function show(lang) {
    articles.forEach(function (a) { a.hidden = a.lang !== lang; });
    buttons.forEach(function (b) { b.setAttribute("aria-pressed", String(b.value === lang)); });
    document.documentElement.lang = lang;
  }

  articles.forEach(function (a) {
    var b = document.createElement("button");
    b.type = "button";
    b.value = a.lang;
    b.lang = a.lang;
    b.textContent = a.getAttribute("data-language-name");
    b.addEventListener("click", function () { show(a.lang); });
    nav.appendChild(b);
    buttons.push(b);
  });

  var preferred = (navigator.language || "").slice(0, 2).toLowerCase();
  var match = articles.filter(function (a) { return a.lang === preferred; });
  show(match.length ? preferred : articles[0].lang);
})();
