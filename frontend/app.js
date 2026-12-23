const chatWindow = document.getElementById("chatWindow");
const chatToggle = document.getElementById("chatToggle");
const closeChat = document.getElementById("closeChat");
const openChatHero = document.getElementById("openChatHero");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const chatMessages = document.getElementById("chatMessages");
const chatSend = document.getElementById("chatSend");

function toggleChat(forceOpen = null) {
    const isHidden = chatWindow.classList.contains("hidden");
    const shouldOpen = forceOpen !== null ? forceOpen : isHidden;
    chatWindow.classList.toggle("hidden", !shouldOpen);
    chatWindow.setAttribute("aria-hidden", String(!shouldOpen));
    if (shouldOpen) chatInput.focus();
}

chatToggle.addEventListener("click", () => toggleChat());
closeChat.addEventListener("click", () => toggleChat(false));
if (openChatHero) {
    openChatHero.addEventListener("click", () => toggleChat(true));
}

/* Renderer Markdown ringan: **bold**, `kode`, daftar - / 1., dan baris baru */
function escapeHtml(text) {
    return text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
}

function renderInline(text) {
    return text
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
}

function renderMarkdown(text) {
    const lines = escapeHtml(text).split(/\r?\n/);
    let html = "";
    let openList = null;
    const closeList = () => {
        if (openList) {
            html += `</${openList}>`;
            openList = null;
        }
    };

    for (const line of lines) {
        const item = line.match(/^\s*(?:[-*]\s+|(\d+)[.)]\s+)(.*)$/);
        if (item) {
            const tag = item[1] ? "ol" : "ul";
            if (openList !== tag) {
                closeList();
                html += `<${tag}>`;
                openList = tag;
            }
            html += `<li>${renderInline(item[2])}</li>`;
        } else {
            closeList();
            if (line.trim()) html += `<p>${renderInline(line.trim())}</p>`;
        }
    }
    closeList();
    return html;
}

function appendMessage(text, sender) {
    const div = document.createElement("div");
    div.className = `msg ${sender}`;
    div.textContent = text;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return div;
}

async function sendQuestion(question) {
    const trimmed = question.trim();
    if (!trimmed) return;

    appendMessage(trimmed, "user");
    chatInput.value = "";
    chatSend.disabled = true;

    const loadingMsg = appendMessage("", "bot");
    loadingMsg.innerHTML = `<span class="typing-dots"><span></span><span></span><span></span></span>`;

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: trimmed }),
        });

        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        loadingMsg.innerHTML = renderMarkdown(data.answer || "Maaf, tidak ada jawaban yang diterima.");
    } catch (err) {
        loadingMsg.textContent =
            "Gagal terhubung ke server AI. Pastikan backend FastAPI sedang berjalan atau coba lagi.";
    } finally {
        chatSend.disabled = false;
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
}

chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendQuestion(chatInput.value);
});

document.querySelectorAll(".chip").forEach((btn) => {
    btn.addEventListener("click", () => {
        const q = btn.getAttribute("data-q");
        sendQuestion(q);
    });
});

/* =========================================================
   Scroll experience: count-up, reveal, sticky story, arch flow
   ========================================================= */
(function initLandingMotion() {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const hasIO = "IntersectionObserver" in window;

    /* --- 1. Hero: count-up + staged reveal --- */
    const heroSim = document.getElementById("heroSim");
    if (heroSim) {
        heroSim.classList.add("is-in");
        heroSim.querySelectorAll(".count").forEach((el) => {
            const target = parseFloat(el.dataset.count);
            const decimals = parseInt(el.dataset.decimals || "0", 10);
            if (reduceMotion || Number.isNaN(target)) return;
            const duration = 1400;
            const start = performance.now() + 250;
            const format = (v) => v.toFixed(decimals);
            el.textContent = format(0);
            const tick = (now) => {
                const p = Math.min(1, Math.max(0, (now - start) / duration));
                const eased = p === 1 ? 1 : 1 - Math.pow(2, -10 * p);
                el.textContent = format(target * eased);
                if (p < 1) requestAnimationFrame(tick);
                else el.textContent = format(target);
            };
            requestAnimationFrame(tick);
        });
    }

    /* --- 2. Stagger reveal + scene visibility + arch flow --- */
    document.querySelectorAll(".section-head").forEach((el) => el.classList.add("reveal"));
    const revealEls = document.querySelectorAll(".reveal");
    const scenes = document.querySelectorAll(".step-scene");
    const archFlow = document.getElementById("archFlow");

    if (!hasIO || reduceMotion) {
        revealEls.forEach((el) => el.classList.add("in"));
        scenes.forEach((el) => el.classList.add("is-visible", "is-active"));
        document.querySelectorAll(".step-copy").forEach((el) => el.classList.add("is-active"));
        if (archFlow) archFlow.classList.add("is-in");
        return;
    }

    const revealIO = new IntersectionObserver(
        (entries, obs) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("in");
                    obs.unobserve(entry.target);
                }
            });
        },
        { threshold: 0.15, rootMargin: "0px 0px -8% 0px" }
    );
    revealEls.forEach((el) => revealIO.observe(el));

    const sceneIO = new IntersectionObserver(
        (entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) entry.target.classList.add("is-visible");
            });
        },
        { threshold: 0.25 }
    );
    scenes.forEach((el) => sceneIO.observe(el));

    if (archFlow) {
        const archIO = new IntersectionObserver(
            (entries, obs) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("is-in");
                        obs.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.25 }
        );
        archIO.observe(archFlow);
    }

    /* --- 3. Sticky scroll storytelling: active step follows viewport center --- */
    const steps = Array.from(document.querySelectorAll(".story-step")).map((step) => ({
        copy: step.querySelector(".step-copy"),
        scene: step.querySelector(".step-scene"),
    }));
    let currentStep = -1;
    let ticking = false;

    function updateActiveStep() {
        ticking = false;
        if (!steps.length) return;
        const mid = window.innerHeight * 0.5;
        let bestIndex = 0;
        let bestDist = Infinity;
        steps.forEach((step, i) => {
            if (!step.scene) return;
            const rect = step.scene.getBoundingClientRect();
            const dist = Math.abs(rect.top + rect.height / 2 - mid);
            if (dist < bestDist) {
                bestDist = dist;
                bestIndex = i;
            }
        });
        if (bestIndex === currentStep) return;
        currentStep = bestIndex;
        steps.forEach((step, i) => {
            const active = i === bestIndex;
            if (step.copy) step.copy.classList.toggle("is-active", active);
            if (step.scene) step.scene.classList.toggle("is-active", active);
        });
    }

    function onScroll() {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(updateActiveStep);
    }

    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll, { passive: true });
    updateActiveStep();
})();
