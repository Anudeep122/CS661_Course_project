(function () {
  function getGlobeCard() {
    return document.getElementById("home-card-4-1");
  }

  // Double-click anywhere on the globe card opens the full tab.
  // Skips the slider area so double-clicking to scrub years quickly
  // doesn't accidentally trigger navigation.
  // Capture phase so this runs before Plotly's own dblclick handler.
  document.addEventListener(
    "dblclick",
    function (e) {
      var card = getGlobeCard();
      if (!card) return;
      if (!card.contains(e.target)) return;
      if (e.target.closest(".home-globe-slider-wrap")) return;

      var trigger = document.getElementById("globe-dblclick-trigger");
      if (trigger) trigger.click();
    },
    true
  );
})();