// Toggles a "collapsed" class on the sticky header once the page has
// scrolled past a small threshold. The header lives at the top level of
// app.layout (outside dcc.Loading/tab-content), so Dash never re-renders
// or removes it when switching tabs -- a single listener attached once
// on load is enough, no MutationObserver / clientside callback needed.

(function () {
    function setup() {
        var header = document.querySelector(".app-header");
        if (!header) {
            return;
        }

        var COLLAPSE_THRESHOLD = 60; // px scrolled before collapsing
        var ticking = false;

        function onScroll() {
            if (ticking) {
                return;
            }
            ticking = true;
            window.requestAnimationFrame(function () {
                if (window.scrollY > COLLAPSE_THRESHOLD) {
                    header.classList.add("collapsed");
                } else {
                    header.classList.remove("collapsed");
                }
                ticking = false;
            });
        }

        window.addEventListener("scroll", onScroll, { passive: true });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", setup);
    } else {
        setup();
    }
})();