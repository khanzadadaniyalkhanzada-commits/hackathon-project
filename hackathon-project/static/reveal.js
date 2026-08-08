// reveal.js — shared scroll-reveal animation for .reveal elements.
// Reliable (scroll-position based) with a safety net so nothing stays hidden.

(function () {
    function revealOnScroll() {
        document.querySelectorAll(".reveal:not(.visible)").forEach((el) => {
            if (el.getBoundingClientRect().top < window.innerHeight - 60) {
                el.classList.add("visible");
            }
        });
    }
    window.addEventListener("scroll", revealOnScroll, { passive: true });
    window.addEventListener("resize", revealOnScroll);
    window.addEventListener("load", revealOnScroll);
    revealOnScroll();  // reveal anything already in view at start

    // safety net: never leave a section permanently hidden
    setTimeout(() => {
        document.querySelectorAll(".reveal:not(.visible)")
            .forEach((el) => el.classList.add("visible"));
    }, 2500);
})();
