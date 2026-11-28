(() => {
  "use strict";

  let state = {
    studySetId: null,
    quiz: [],
    flashcards: [],
    answers: {},
    graded: false,
    cardIndex: 0
  };

  const el = {
    netDot: document.getElementById("netDot"),
    netText: document.getElementById("netText"),
    notesInput: document.getElementById("notesInput"),
    charCounter: document.getElementById("charCounter"),
    loadSampleBtn: document.getElementById("loadSampleBtn"),
    clearInputBtn: document.getElementById("clearInputBtn"),
    dropzone: document.getElementById("dropzone"),
    fileInput: document.getElementById("fileInput"),
    importedFileBadge: document.getElementById("importedFileBadge"),
    minItemsSelect: document.getElementById("minItemsSelect"),
    generateBtn: document.getElementById("generateBtn"),
    statusMsg: document.getElementById("statusMsg"),
    tabQuizBtn: document.getElementById("tabQuizBtn"),
    tabCardsBtn: document.getElementById("tabCardsBtn"),
    quizTabCount: document.getElementById("quizTabCount"),
    cardsTabCount: document.getElementById("cardsTabCount"),
    downloadPackBtn: document.getElementById("downloadPackBtn"),
    emptyStateBox: document.getElementById("emptyStateBox"),
    quickDemoBtn: document.getElementById("quickDemoBtn"),
    quizView: document.getElementById("quizView"),
    scoreBanner: document.getElementById("scoreBanner"),
    scoreTitle: document.getElementById("scoreTitle"),
    scoreSub: document.getElementById("scoreSub"),
    retakeQuizBtn: document.getElementById("retakeQuizBtn"),
    quizList: document.getElementById("quizList"),
    answeredLabel: document.getElementById("answeredLabel"),
    gradeQuizBtn: document.getElementById("gradeQuizBtn"),
    cardsView: document.getElementById("cardsView"),
    fcCard: document.getElementById("fcCard"),
    fcFrontLabel: document.getElementById("fcFrontLabel"),
    fcPriorityBadge: document.getElementById("fcPriorityBadge"),
    fcFrontPrompt: document.getElementById("fcFrontPrompt"),
    fcBackTag: document.getElementById("fcBackTag"),
    fcBackMain: document.getElementById("fcBackMain"),
    fcBackContext: document.getElementById("fcBackContext"),
    prevCardBtn: document.getElementById("prevCardBtn"),
    nextCardBtn: document.getElementById("nextCardBtn"),
    cardCounter: document.getElementById("cardCounter"),
    shuffleCardsBtn: document.getElementById("shuffleCardsBtn")
  };

  function escapeHtml(str) {
    return String(str).replace(/[&<>"']/g, (m) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[m]));
  }

  function shuffleArray(list) {
    const copy = list.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [copy[i], copy[j]] = [copy[j], copy[i]];
    }
    return copy;
  }

  function badgeClass(priority) {
    if (priority === "High Yield") return "priority-badge badge-high";
    if (priority === "Likely Exam Topic") return "priority-badge badge-likely";
    return "priority-badge badge-core";
  }

  function showStatus(msg, type = "info") {
    el.statusMsg.className = `status-msg ${type}`;
    el.statusMsg.textContent = msg;
    el.statusMsg.classList.remove("hidden");
  }

  function hideStatus() {
    el.statusMsg.classList.add("hidden");
  }

  function updateWordCounter() {
    const text = el.notesInput.value.trim();
    const words = text ? text.split(/\s+/).length : 0;
    el.charCounter.textContent = `${words} words • ${text.length} characters`;
  }

  function updateConnectionStatus() {
    if (navigator.onLine) {
      el.netDot.classList.remove("offline");
      el.netText.textContent = "Python Server Ready";
    } else {
      el.netDot.classList.add("offline");
      el.netText.textContent = "Running Local Offline";
    }
  }

  function renderAll() {
    el.emptyStateBox.classList.add("hidden");
    el.downloadPackBtn.disabled = false;
    el.quizTabCount.textContent = state.quiz.length;
    el.cardsTabCount.textContent = state.flashcards.length;

    renderQuiz();
    renderFlashcard();
    const activeTab = el.tabCardsBtn.classList.contains("active") ? "cards" : "quiz";
    switchTab(activeTab);
  }

  function updateAnsweredCounter() {
    el.answeredLabel.textContent = `Answered: ${Object.keys(state.answers).length} / ${state.quiz.length}`;
  }

  function renderQuiz() {
    state.graded = false;
    el.scoreBanner.classList.add("hidden");
    el.gradeQuizBtn.disabled = false;

    el.quizList.innerHTML = state.quiz.map((q) => `
      <article class="q-card" data-qid="${q.id}">
        <div class="q-meta">
          <span class="q-label"><span>Question ${q.id}</span> &bull; ${escapeHtml(q.type)}</span>
          <span class="${badgeClass(q.priority)}">${escapeHtml(q.priority)}</span>
        </div>
        <div class="q-prompt">${escapeHtml(q.question)}</div>
        <div class="options-stack">
          ${q.options.map((opt) => `
            <button type="button" class="opt-btn" data-opt="${escapeHtml(opt)}">
              <span>${escapeHtml(opt)}</span>
              <span class="opt-icon"></span>
            </button>
          `).join("")}
        </div>
        <div class="source-fact hidden">
          <strong>Source Fact:</strong> ${escapeHtml(q.explanation)}
        </div>
      </article>
    `).join("");

    el.quizList.querySelectorAll(".opt-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (state.graded) return;
        const card = btn.closest(".q-card");
        const qid = Number(card.dataset.qid);
        card.querySelectorAll(".opt-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        state.answers[qid] = btn.dataset.opt;
        updateAnsweredCounter();
      });
    });
    updateAnsweredCounter();
  }

  async function gradeQuiz() {
    if (!state.quiz.length) return;
    state.graded = true;
    let correct = 0;

    state.quiz.forEach((q) => {
      const card = el.quizList.querySelector(`.q-card[data-qid="${q.id}"]`);
      const chosen = state.answers[q.id];
      if (chosen === q.answer) correct++;

      card.querySelectorAll(".opt-btn").forEach((btn) => {
        btn.disabled = true;
        btn.classList.remove("selected");
        const iconEl = btn.querySelector(".opt-icon");
        if (btn.dataset.opt === q.answer) {
          btn.classList.add("correct");
          iconEl.textContent = "✓";
        } else if (btn.dataset.opt === chosen) {
          btn.classList.add("wrong");
          iconEl.textContent = "✕";
        }
      });
      card.querySelector(".source-fact").classList.remove("hidden");
    });

    const pct = Math.round((correct / state.quiz.length) * 100);
    el.scoreTitle.textContent = `Score: ${correct} / ${state.quiz.length} (${pct}%)`;
    el.scoreSub.textContent = pct >= 80
      ? "Excellent mastery! You are exam-ready on these high-yield concepts."
      : "Review the verified Source Facts below, practice with Flashcards, and retake.";
    el.scoreBanner.classList.remove("hidden");
    el.gradeQuizBtn.disabled = true;
    el.quizList.scrollTo({ top: 0, behavior: "smooth" });

    try {
      await fetch("/api/attempts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          study_set_id: state.studySetId,
          score: correct,
          total: state.quiz.length,
          percentage: pct
        })
      });
    } catch (e) {
    }
  }

  function renderFlashcard() {
    if (!state.flashcards.length) return;
    el.fcCard.classList.remove("flipped");
    const c = state.flashcards[state.cardIndex];
    el.fcFrontLabel.textContent = `Card ${state.cardIndex + 1} • ${c.tag}`;
    el.fcPriorityBadge.className = badgeClass(c.priority);
    el.fcPriorityBadge.textContent = c.priority;
    el.fcFrontPrompt.textContent = c.front;
    el.fcBackTag.textContent = c.priority;
    el.fcBackMain.textContent = c.back;

    if (c.context && c.context !== c.back) {
      el.fcBackContext.innerHTML = `<strong>Source Fact:</strong> ${escapeHtml(c.context)}`;
      el.fcBackContext.classList.remove("hidden");
    } else {
      el.fcBackContext.classList.add("hidden");
    }
    el.cardCounter.textContent = `${state.cardIndex + 1} / ${state.flashcards.length}`;
  }

  function switchTab(tab) {
    const isQuiz = tab === "quiz";
    el.tabQuizBtn.classList.toggle("active", isQuiz);
    el.tabCardsBtn.classList.toggle("active", !isQuiz);
    el.tabQuizBtn.setAttribute("aria-selected", String(isQuiz));
    el.tabCardsBtn.setAttribute("aria-selected", String(!isQuiz));
    if (!state.quiz.length) return;
    el.quizView.classList.toggle("hidden", !isQuiz);
    el.cardsView.classList.toggle("hidden", isQuiz);
  }

  async function generateExamSet({ silentIfShort = false, sourceLabel = "", sourceFilename = null } = {}) {
    hideStatus();
    const text = el.notesInput.value.trim();
    if (text.length < 40) {
      if (!silentIfShort) {
        showStatus("Please paste study notes, import a file, or click 'Load Sample Exam Notes' first.", "error");
      }
      return false;
    }

    const minItems = parseInt(el.minItemsSelect.value, 10) || 20;
    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ notes: text, min_items: minItems, source_filename: sourceFilename })
      });
      const data = await res.json();
      if (!res.ok) {
        if (!silentIfShort) showStatus(data.error || "Generation failed.", "error");
        return false;
      }

      state = {
        studySetId: data.study_set_id,
        quiz: data.quiz,
        flashcards: data.flashcards,
        answers: {},
        graded: false,
        cardIndex: 0
      };
      renderAll();

      if (data.warning) {
        showStatus(data.warning, "warn");
      } else {
        const prefix = sourceLabel ? `${sourceLabel} — ` : "";
        showStatus(`${prefix}Generated ${state.quiz.length} exam-prioritized quiz questions and ${state.flashcards.length} flashcards via Python!`, "success");
      }
      return true;
    } catch (err) {
      showStatus("Could not reach the Python Flask server.", "error");
      return false;
    }
  }

  async function loadSampleNotes() {
    try {
      const res = await fetch("/api/sample-notes");
      const data = await res.json();
      el.notesInput.value = data.notes || "";
      updateWordCounter();
      showStatus("Loaded 28 high-yield Biology, Computer Science (OOP), Chemistry, and History notes.", "info");
    } catch (err) {
      showStatus("Could not load sample notes from Python server.", "error");
    }
  }

  async function processFileImport(file) {
    if (!file) return;
    hideStatus();
    el.importedFileBadge.textContent = `Extracting ${file.name} in Python...`;
    el.importedFileBadge.classList.remove("hidden");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch("/api/import-file", { method: "POST", body: formData });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Could not read file.");

      el.notesInput.value = el.notesInput.value.trim()
        ? el.notesInput.value.trim() + "\n\n" + data.text
        : data.text;
      updateWordCounter();
      el.importedFileBadge.textContent = `Imported: ${data.filename}`;
      el.fileInput.value = "";
      await generateExamSet({
        silentIfShort: false,
        sourceLabel: `Imported "${data.filename}"`,
        sourceFilename: data.filename
      });
    } catch (err) {
      el.importedFileBadge.classList.add("hidden");
      showStatus(err.message || "Could not read file.", "error");
    }
  }

  window.addEventListener("online", updateConnectionStatus);
  window.addEventListener("offline", updateConnectionStatus);
  updateConnectionStatus();

  el.notesInput.addEventListener("input", updateWordCounter);
  el.notesInput.addEventListener("paste", () => {
    setTimeout(() => {
      updateWordCounter();
      generateExamSet({ silentIfShort: true, sourceLabel: "Auto-generated from pasted notes" });
    }, 50);
  });

  el.minItemsSelect.addEventListener("change", () => {
    if (el.notesInput.value.trim().length >= 40) {
      generateExamSet({ silentIfShort: true });
    }
  });

  el.loadSampleBtn.addEventListener("click", loadSampleNotes);
  el.quickDemoBtn.addEventListener("click", async () => {
    await loadSampleNotes();
    await generateExamSet();
  });

  el.clearInputBtn.addEventListener("click", () => {
    el.notesInput.value = "";
    el.fileInput.value = "";
    el.importedFileBadge.classList.add("hidden");
    updateWordCounter();
    hideStatus();
  });

  el.dropzone.addEventListener("click", () => el.fileInput.click());
  el.dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      el.fileInput.click();
    }
  });
  el.dropzone.addEventListener("dragover", (e) => {
    e.preventDefault();
    el.dropzone.classList.add("dragover");
  });
  el.dropzone.addEventListener("dragleave", () => el.dropzone.classList.remove("dragover"));
  el.dropzone.addEventListener("drop", (e) => {
    e.preventDefault();
    el.dropzone.classList.remove("dragover");
    if (e.dataTransfer.files && e.dataTransfer.files.length) {
      processFileImport(e.dataTransfer.files[0]);
    }
  });
  el.fileInput.addEventListener("change", () => {
    if (el.fileInput.files && el.fileInput.files.length) {
      processFileImport(el.fileInput.files[0]);
    }
  });

  el.generateBtn.addEventListener("click", () => generateExamSet());
  el.gradeQuizBtn.addEventListener("click", gradeQuiz);
  el.retakeQuizBtn.addEventListener("click", () => {
    state.answers = {};
    renderQuiz();
  });

  el.tabQuizBtn.addEventListener("click", () => switchTab("quiz"));
  el.tabCardsBtn.addEventListener("click", () => switchTab("cards"));

  const flipFlashcard = () => el.fcCard.classList.toggle("flipped");
  el.fcCard.addEventListener("click", flipFlashcard);
  el.fcCard.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      flipFlashcard();
    }
  });

  const prevCard = () => {
    if (!state.flashcards.length) return;
    state.cardIndex = (state.cardIndex - 1 + state.flashcards.length) % state.flashcards.length;
    renderFlashcard();
  };
  const nextCard = () => {
    if (!state.flashcards.length) return;
    state.cardIndex = (state.cardIndex + 1) % state.flashcards.length;
    renderFlashcard();
  };

  el.prevCardBtn.addEventListener("click", prevCard);
  el.nextCardBtn.addEventListener("click", nextCard);
  el.shuffleCardsBtn.addEventListener("click", () => {
    if (!state.flashcards.length) return;
    state.flashcards = shuffleArray(state.flashcards);
    state.cardIndex = 0;
    renderFlashcard();
  });

  document.addEventListener("keydown", (e) => {
    if (el.cardsView.classList.contains("hidden")) return;
    const activeTag = document.activeElement && document.activeElement.tagName;
    if (["INPUT", "TEXTAREA", "SELECT"].includes(activeTag)) return;
    if (e.code === "Space") {
      e.preventDefault();
      flipFlashcard();
    } else if (e.code === "ArrowRight") {
      nextCard();
    } else if (e.code === "ArrowLeft") {
      prevCard();
    }
  });

  let touchStartX = 0;
  el.fcCard.addEventListener("touchstart", (e) => {
    touchStartX = e.changedTouches[0].screenX;
  }, { passive: true });
  el.fcCard.addEventListener("touchend", (e) => {
    const deltaX = e.changedTouches[0].screenX - touchStartX;
    if (Math.abs(deltaX) > 50) {
      if (deltaX < 0) nextCard();
      else prevCard();
    }
  }, { passive: true });

  el.downloadPackBtn.addEventListener("click", async () => {
    if (!state.quiz.length && !state.flashcards.length) return;
    const res = await fetch("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ quiz: state.quiz, flashcards: state.flashcards })
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "StudEasy_Offline_StudyPack.html";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  });

  (async () => {
    try {
      const res = await fetch("/api/latest");
      const saved = await res.json();
      if (saved && Array.isArray(saved.quiz) && saved.quiz.length) {
        state.studySetId = saved.study_set_id;
        state.quiz = saved.quiz;
        state.flashcards = saved.flashcards || [];
        renderAll();
      }
    } catch (err) {
    }
  })();
})();
