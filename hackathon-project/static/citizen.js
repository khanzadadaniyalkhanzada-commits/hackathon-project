// citizen.js — handles complaint submission and shows the AI result.

const form = document.getElementById("complaintForm");
const submitBtn = document.getElementById("submitBtn");
const formError = document.getElementById("formError");

form.addEventListener("submit", async (e) => {
    e.preventDefault();
    formError.textContent = "";

    // FormData so we can include an optional image file.
    // (Don't set Content-Type manually — the browser adds the multipart boundary.)
    // Identity (name/email) comes from the logged-in account, set server-side.
    const fd = new FormData();
    fd.append("description", document.getElementById("description").value);
    fd.append("location", document.getElementById("location").value);
    const imageFile = document.getElementById("image").files[0];
    if (imageFile) fd.append("image", imageFile);

    submitBtn.disabled = true;
    submitBtn.querySelector(".btn-text").textContent = "🤖 Analyzing…";

    try {
        const res = await fetch("/api/complaints", {
            method: "POST",
            body: fd,
        });
        const data = await res.json();

        if (!data.ok) {
            formError.textContent = data.error || "Submission failed.";
        } else {
            showResult(data.complaint);
        }
    } catch (err) {
        formError.textContent = "Network error. Please try again.";
    } finally {
        submitBtn.disabled = false;
        submitBtn.querySelector(".btn-text").textContent = "🤖 Analyze & Submit";
    }
});

function showResult(c) {
    document.getElementById("resultEmpty").classList.add("hidden");
    document.getElementById("resultContent").classList.remove("hidden");

    document.getElementById("rId").textContent = c.id;
    document.getElementById("rCategory").textContent = c.category;

    const pri = document.getElementById("rPriority");
    pri.textContent = c.priority;
    pri.className = "badge-value priority p-" + c.priority;

    const imgWrap = document.getElementById("rImageWrap");
    if (c.image) {
        document.getElementById("rImage").src = "/static/" + c.image;
        imgWrap.classList.remove("hidden");
    } else {
        imgWrap.classList.add("hidden");
    }

    document.getElementById("rDept").textContent = c.assigned_department;
    document.getElementById("rSummary").textContent = c.summary;

    const pct = Math.round((c.confidence || 0) * 100);
    document.getElementById("rConfFill").style.width = pct + "%";
    document.getElementById("rConf").textContent = pct + "% confident";

    document.getElementById("resultCard").scrollIntoView({ behavior: "smooth" });
}

function resetForm() {
    form.reset();
    document.getElementById("resultContent").classList.add("hidden");
    document.getElementById("resultEmpty").classList.remove("hidden");
    document.getElementById("description").focus();
}
