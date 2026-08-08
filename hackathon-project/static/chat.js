// chat.js — floating Civic Assistant chat widget (shared by both pages).

(function () {
    const fab = document.getElementById("chatFab");
    const panel = document.getElementById("chatPanel");
    const closeBtn = document.getElementById("chatClose");
    const body = document.getElementById("chatBody");
    const input = document.getElementById("chatText");
    const sendBtn = document.getElementById("chatSend");
    if (!fab) return;

    const SUGGESTIONS = [
        "How many complaints in total?",
        "Show me all critical complaints",
        "What is the most common problem?",
        "How many are still unresolved?",
    ];

    let greeted = false;

    function togglePanel(open) {
        panel.classList.toggle("hidden", !open);
        fab.classList.toggle("hidden", open);
        if (open && !greeted) {
            greeted = true;
            addBot("Hi! 🤖 I'm the Civic Assistant. Ask me anything about the complaints.");
            renderSuggestions();
            input.focus();
        }
    }

    fab.addEventListener("click", () => togglePanel(true));
    closeBtn.addEventListener("click", () => togglePanel(false));

    function addMsg(text, cls) {
        const div = document.createElement("div");
        div.className = "chat-msg " + cls;
        div.textContent = text;            // textContent = safe (no HTML injection)
        body.appendChild(div);
        body.scrollTop = body.scrollHeight;
        return div;
    }
    const addUser = (t) => addMsg(t, "user");
    const addBot = (t) => addMsg(t, "bot");

    function renderSuggestions() {
        const wrap = document.createElement("div");
        wrap.className = "chat-suggestions";
        SUGGESTIONS.forEach((s) => {
            const chip = document.createElement("button");
            chip.className = "chat-chip";
            chip.textContent = s;
            chip.onclick = () => send(s);
            wrap.appendChild(chip);
        });
        body.appendChild(wrap);
        body.scrollTop = body.scrollHeight;
    }

    async function send(text) {
        text = (text || input.value).trim();
        if (!text) return;
        input.value = "";
        addUser(text);

        const typing = addBot("…");
        try {
            const res = await fetch("/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text }),
            });
            const data = await res.json();
            typing.textContent = data.reply || "Sorry, no response.";
        } catch (e) {
            typing.textContent = "Network error. Please try again.";
        }
        body.scrollTop = body.scrollHeight;
    }

    sendBtn.addEventListener("click", () => send());
    input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") send();
    });
})();
