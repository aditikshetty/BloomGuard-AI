(() => {
  const api = window.BloomGuardAPI;
  const SUGGEST = [
    "How do I identify black spot on roses?",
    "What is the weather disease risk today?",
    "Summarize my latest scan and alerts",
  ];

  const chipsEl = document.getElementById("chips");
  const chatEl = document.getElementById("chat");
  const txtEl = document.getElementById("txt");
  const sendBtn = document.getElementById("send");
  const micBtn = document.getElementById("mic");
  const langEl = document.getElementById("lang");
  const errEl = document.getElementById("v-err");

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;

  function bubble(text, who) {
    const d = document.createElement("div");
    d.className = `msg ${who}`;
    d.textContent = text;
    chatEl.appendChild(d);
    chatEl.scrollTop = chatEl.scrollHeight;
  }

  async function ask(q) {
    if (!q.trim()) return;
    bubble(q, "me");
    errEl.innerHTML = "";
    try {
      const data = await api.request(api.endpoints.chat, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transcript: q, language: langEl.value }),
      });
      bubble(data.response_text, "bot");
      if ("speechSynthesis" in window) {
        const u = new SpeechSynthesisUtterance(data.response_text);
        u.lang = data.speech_locale || langEl.value;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(u);
      }
    } catch (e) {
      errEl.innerHTML = api.errBox(e.message);
    }
  }

  chipsEl.innerHTML = SUGGEST.map((s) => `<button type="button" class="chip">${api.esc(s)}</button>`).join("");
  chipsEl.addEventListener("click", (e) => {
    if (e.target.classList.contains("chip")) {
      ask(e.target.textContent);
    }
  });

  sendBtn.addEventListener("click", () => {
    const val = txtEl.value;
    txtEl.value = "";
    ask(val);
  });
  txtEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      sendBtn.click();
    }
  });

  micBtn.addEventListener("click", () => {
    if (!SR) {
      errEl.innerHTML = `<div class="err">Speech recognition is not supported in this browser. Use Chrome or Edge, or type your question.</div>`;
      return;
    }
    errEl.innerHTML = "";
    const rec = new SR();
    rec.lang = langEl.value;
    micBtn.classList.add("live");
    rec.onresult = (e) => ask(e.results[0][0].transcript);
    rec.onerror = (e) => {
      errEl.innerHTML = `<div class="err">Microphone problem: ${api.esc(e.error)}. Allow microphone access and try again.</div>`;
    };
    rec.onend = () => micBtn.classList.remove("live");
    rec.start();
  });
})();
