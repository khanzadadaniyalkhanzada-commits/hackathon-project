// auth.js — citizen account sign-up / log-in / log-out and UI state.

(function () {
    const modal = document.getElementById("authModal");
    const openLogin = document.getElementById("openLogin");
    const openSignup = document.getElementById("openSignup");
    const gateLogin = document.getElementById("gateLogin");
    const gateSignup = document.getElementById("gateSignup");
    const closeBtn = document.getElementById("authClose");
    const tabs = document.querySelectorAll(".auth-tab");
    const loginForm = document.getElementById("loginForm");
    const signupForm = document.getElementById("signupForm");

    // ---------- modal open/close + tabs ----------
    function showModal(tab) {
        modal.classList.remove("hidden");
        switchTab(tab || "login");
    }
    function hideModal() {
        modal.classList.add("hidden");
        document.getElementById("loginError").textContent = "";
        document.getElementById("signupError").textContent = "";
    }
    function switchTab(tab) {
        tabs.forEach((t) => t.classList.toggle("active", t.dataset.tab === tab));
        loginForm.classList.toggle("hidden", tab !== "login");
        signupForm.classList.toggle("hidden", tab !== "signup");
    }

    openLogin && openLogin.addEventListener("click", (e) => { e.preventDefault(); showModal("login"); });
    openSignup && openSignup.addEventListener("click", (e) => { e.preventDefault(); showModal("signup"); });
    gateLogin && gateLogin.addEventListener("click", () => showModal("login"));
    gateSignup && gateSignup.addEventListener("click", () => showModal("signup"));
    closeBtn.addEventListener("click", hideModal);
    modal.addEventListener("click", (e) => { if (e.target === modal) hideModal(); });
    tabs.forEach((t) => t.addEventListener("click", () => switchTab(t.dataset.tab)));

    // ---------- API helpers ----------
    async function post(url, body) {
        const res = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        return { status: res.status, data: await res.json() };
    }

    // ---------- login ----------
    loginForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const err = document.getElementById("loginError");
        err.textContent = "";
        const { data } = await post("/api/login", {
            email: document.getElementById("loginEmail").value,
            password: document.getElementById("loginPassword").value,
        });
        if (data.ok) { applyUser(data.user); hideModal(); }
        else err.textContent = data.error || "Login failed.";
    });

    // ---------- signup ----------
    signupForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const err = document.getElementById("signupError");
        err.textContent = "";
        const { data } = await post("/api/signup", {
            name: document.getElementById("signupName").value,
            email: document.getElementById("signupEmail").value,
            password: document.getElementById("signupPassword").value,
        });
        if (data.ok) { applyUser(data.user); hideModal(); }
        else err.textContent = data.error || "Sign up failed.";
    });

    // ---------- logout ----------
    const logoutBtn = document.getElementById("logoutBtn");
    logoutBtn && logoutBtn.addEventListener("click", async (e) => {
        e.preventDefault();
        await post("/api/logout", {});
        applyUser(null);
    });

    // ---------- reflect auth state in the UI ----------
    function applyUser(user) {
        const navAuth = document.getElementById("navAuth");
        const navUser = document.getElementById("navUser");
        const gate = document.getElementById("loginGate");
        const welcome = document.getElementById("authWelcome");
        const form = document.getElementById("complaintForm");

        if (user) {
            // logged in -> hide the gate, show the form
            navAuth.classList.add("hidden");
            navUser.classList.remove("hidden");
            document.getElementById("userName").textContent = user.name;
            gate.classList.add("hidden");
            welcome.classList.remove("hidden");
            document.getElementById("welcomeName").textContent = user.name;
            form.classList.remove("hidden");
        } else {
            // logged out -> show the gate, hide the form (login required)
            navAuth.classList.remove("hidden");
            navUser.classList.add("hidden");
            gate.classList.remove("hidden");
            welcome.classList.add("hidden");
            form.classList.add("hidden");
        }
    }

    // ---------- on load: are we already logged in? ----------
    (async function init() {
        try {
            const res = await fetch("/api/me");
            const data = await res.json();
            applyUser(data.user);
        } catch (e) { /* stay logged out */ }
    })();
})();
