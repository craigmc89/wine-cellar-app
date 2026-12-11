/* ---------- professional redesign: tabs + floating scan ----------
   Bottom tab bar (Cellar / Scan / Tonight / Wishlist / More) over the
   same sections, a floating scan button opening the scan options, and
   the wishlist grid moved into the Wishlist tab while that tab is
   active. Nothing about the data or the features changes: the grid is
   one node, moved between its home in the Cellar panel and the slot
   in the Wishlist panel, and the filter is forced to "wishlist" while
   it lives there, then restored. */
var proTab = "cellar";
var proPrevFilter = "all";
var proGridHome = null;

function proSyncChips(){
  var chips = document.querySelectorAll("#chips .chip");
  for (var i = 0; i < chips.length; i++)
    chips[i].setAttribute("aria-pressed",
      chips[i].getAttribute("data-filter") === filter ? "true" : "false");
}

function proSetTab(name){
  if (name !== "cellar" && name !== "scan" && name !== "tonight" &&
      name !== "wishlist" && name !== "more") return;
  proTab = name;
  var tabs = document.querySelectorAll(".tabbar-btn");
  for (var i = 0; i < tabs.length; i++){
    var on = tabs[i].getAttribute("data-tab") === name;
    tabs[i].setAttribute("aria-pressed", on ? "true" : "false");
    tabs[i].classList.toggle("active", on);
  }
  var panels = document.querySelectorAll(".tab-panel");
  for (var j = 0; j < panels.length; j++)
    panels[j].classList.toggle("active",
      panels[j].getAttribute("data-tab") === name);
  var grid = document.getElementById("wine-grid");
  var slot = document.getElementById("wish-slot");
  if (name === "wishlist"){
    if (filter !== "wishlist"){ proPrevFilter = filter; filter = "wishlist"; }
    proSyncChips();
    if (grid && slot && grid.parentNode !== slot) slot.appendChild(grid);
  } else {
    if (grid && proGridHome && grid.parentNode !== proGridHome.parent)
      proGridHome.parent.insertBefore(grid, proGridHome.next);
    if (filter === "wishlist"){ filter = proPrevFilter || "all"; proSyncChips(); }
  }
  render();
  window.scrollTo(0, 0);
}

(function proInit(){
  var grid = document.getElementById("wine-grid");
  if (grid) proGridHome = { parent: grid.parentNode, next: grid.nextSibling };
  document.body.classList.add("pro-tabs");

  var tabs = document.querySelectorAll(".tabbar-btn");
  for (var i = 0; i < tabs.length; i++){
    tabs[i].addEventListener("click", function(){
      proSetTab(this.getAttribute("data-tab"));
    });
  }

  /* Floating scan button: opens the scan options sheet. Each option
     just taps the existing button, so every scan flow is unchanged. */
  var fab = document.getElementById("fab-scan");
  if (fab) fab.addEventListener("click", function(){ openOv("ov-scan"); });
  var opts = document.querySelectorAll("#ov-scan .scan-opt");
  for (var k = 0; k < opts.length; k++){
    opts[k].addEventListener("click", function(){
      var target = this.getAttribute("data-target");
      closeOv("ov-scan");
      var btn = document.getElementById(target);
      if (btn) btn.click();
    });
  }

  /* Hide the tab bar + FAB while the search keyboard is open, so the
     bar never rides up over the keyboard on iPhone. */
  var searchInput = document.getElementById("search");
  if (searchInput){
    searchInput.addEventListener("focus", function(){
      document.body.classList.add("pro-kb");
    });
    searchInput.addEventListener("blur", function(){
      document.body.classList.remove("pro-kb");
    });
  }

  /* Launch splash: CSS fades it on its own; remove it too, so a
     stalled animation can never leave it on screen. */
  setTimeout(function(){
    var sp = document.querySelector(".splash");
    if (sp && sp.parentNode) sp.parentNode.removeChild(sp);
  }, 1600);

  /* While scores are being checked, shimmer the score values on the
     detail sheet instead of leaving them static. */
  var detailOv = document.getElementById("ov-detail");
  if (detailOv && window.MutationObserver){
    var proScoreObs = new MutationObserver(function(){
      var b = document.getElementById("btn-refresh-scores");
      if (!b) return;
      detailOv.classList.toggle("pro-checking", b.disabled === true);
    });
    proScoreObs.observe(detailOv, { attributes: true, subtree: true, childList: true });
  }
})();
