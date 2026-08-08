// landing.js — hero stats, scroll-reveal animations, and example chips.

// 1) Live hero stats pulled from the real API
(async function heroStats() {
    try {
        const res = await fetch("/api/stats");
        const { stats } = await res.json();
        animateCount(document.getElementById("hsTotal"), stats.total || 0);
        const resolved = document.getElementById("hsResolved");
        if (resolved) resolved.textContent = (stats.resolution_rate || 0) + "%";
    } catch (e) {
        const t = document.getElementById("hsTotal");
        if (t) t.textContent = "0";
        const r = document.getElementById("hsResolved");
        if (r) r.textContent = "0%";
    }
})();

function animateCount(el, target) {
    if (!el) return;
    const duration = 900, start = performance.now();
    function tick(now) {
        const p = Math.min((now - start) / duration, 1);
        el.textContent = Math.round(p * target).toLocaleString();
        if (p < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
}

// (Scroll-reveal animation now lives in the shared reveal.js)

// 2) Example chips fill the complaint box
document.querySelectorAll(".ex-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
        const box = document.getElementById("description");
        box.value = chip.textContent;
        box.focus();
        box.scrollIntoView({ behavior: "smooth", block: "center" });
    });
});
