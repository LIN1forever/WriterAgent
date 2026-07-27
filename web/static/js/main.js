document.addEventListener("DOMContentLoaded", () => {
  /* ─── 顶部 Tab 切换（世界观 / 人物 / 情节 / 章节）─── */
  const tabBtns = document.querySelectorAll(".tab-btn");
  const panels = {
    world: document.getElementById("tab-world"),
    person: document.getElementById("tab-person"),
    plot: document.getElementById("tab-plot"),
    chapters: document.getElementById("tab-chapters"),
    workbench: document.getElementById("tab-workbench"),
  };

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      tabBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      Object.entries(panels).forEach(([key, panel]) => {
        panel.classList.toggle("active", key === btn.dataset.tab);
      });
      localStorage.setItem("novelforge_active_tab", btn.dataset.tab);
    });
  });

  var savedTab = localStorage.getItem("novelforge_active_tab");
  if (savedTab && panels[savedTab]) {
    tabBtns.forEach(function (b) {
      b.classList.toggle("active", b.dataset.tab === savedTab);
    });
    Object.entries(panels).forEach(function (entry) {
      entry[1].classList.toggle("active", entry[0] === savedTab);
    });
  }

  /* ─── AI 创作弹窗（调用 POST /api/create + 轮询 GET /api/task）─── */
  const modal = document.getElementById("createModal");
  const createBtn = document.getElementById("createBtn");
  const modalClose = document.getElementById("modalClose");
  const targetOpts = document.querySelectorAll(".target-option");
  const userInput = document.getElementById("userInput");
  const modalSubmit = document.getElementById("modalSubmit");
  const modalStatus = document.getElementById("modalStatus");

  function openModal() {
    modal.classList.add("open");
    userInput.value = "";
    modalStatus.textContent = "";
    modalStatus.className = "modal-status";
    modalSubmit.disabled = false;
    modalSubmit.textContent = "开始创作";
    userInput.focus();
  }

  function closeModal() {
    modal.classList.remove("open");
  }

  if (createBtn) createBtn.addEventListener("click", openModal);
  modalClose.addEventListener("click", closeModal);
  modal.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  targetOpts.forEach((opt) => {
    opt.addEventListener("click", () => {
      targetOpts.forEach((o) => o.classList.remove("active"));
      opt.classList.add("active");
      opt.querySelector("input").checked = true;
    });
  });

  async function pollTask(taskId, startedAt) {
    startedAt = startedAt || Date.now();
    if (Date.now() - startedAt > 300000) {
      modalStatus.textContent = "创作超时，请重试";
      modalStatus.className = "modal-status error";
      modalSubmit.disabled = false;
      modalSubmit.textContent = "开始创作";
      return;
    }
    try {
      const resp = await fetch("/api/task/" + taskId);
      if (resp.status === 410) {
        modalStatus.textContent = "任务已过期（服务重启导致），请重新提交";
        modalStatus.className = "modal-status error";
        modalSubmit.disabled = false;
        modalSubmit.textContent = "开始创作";
        return;
      }
      const data = await resp.json();
      if (!data.ok) {
        setTimeout(() => pollTask(taskId, startedAt), 2000);
        return;
      }
      if (data.status === "running") {
        setTimeout(() => pollTask(taskId, startedAt), 2000);
        return;
      }
      if (data.status === "error") {
        modalStatus.textContent = data.error || "创作失败，请重试";
        modalStatus.className = "modal-status error";
        modalSubmit.disabled = false;
        modalSubmit.textContent = "开始创作";
        return;
      }
      modalStatus.textContent = "创作完成！跳转中…";
      modalStatus.className = "modal-status success";
      setTimeout(() => {
        closeModal();
        window.location.href = `/view/${data.category}/${data.filename}`;
      }, 500);
    } catch {
      setTimeout(() => pollTask(taskId, startedAt), 2000);
    }
  }

  modalSubmit.addEventListener("click", async () => {
    const target = document.querySelector('input[name="target"]:checked');
    const text = userInput.value.trim();
    if (!text) {
      modalStatus.textContent = "请输入创作需求";
      modalStatus.className = "modal-status error";
      return;
    }

    modalSubmit.disabled = true;
    modalSubmit.textContent = "创作中…";
    modalStatus.textContent = "AI 正在分析并生成内容…";
    modalStatus.className = "modal-status";

    try {
      const resp = await fetch("/api/create", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          target: target ? target.value : "worldview",
          user_input: text,
        }),
      });
      const data = await resp.json();
      if (data.ok) {
        pollTask(data.task_id);
      } else {
        modalStatus.textContent = data.error || "创作失败";
        modalStatus.className = "modal-status error";
        modalSubmit.disabled = false;
        modalSubmit.textContent = "开始创作";
      }
    } catch (err) {
      modalStatus.textContent = "网络错误，请重试";
      modalStatus.className = "modal-status error";
      modalSubmit.disabled = false;
      modalSubmit.textContent = "开始创作";
    }
  });

  /* ─── 新建空白文件弹窗 ─── */
  const newFileModal = document.getElementById("newFileModal");
  const newFileClose = document.getElementById("newFileClose");
  const newFileInput = document.getElementById("newFileInput");
  const newFileSubmit = document.getElementById("newFileSubmit");
  const newFileStatus = document.getElementById("newFileStatus");
  const newFileTitle = document.getElementById("newFileTitle");
  let newFileTarget = "world";

  document.querySelectorAll(".new-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.target;
      newFileTarget = target;
      const labels = { world: "世界观", plot: "情节梗概", person: "人物设定", chapters: "章节" };
      const label = labels[target] || "文件";
      newFileTitle.textContent = `新建${label}文件`;
      newFileInput.value = "";
      newFileStatus.textContent = "";
      newFileStatus.className = "modal-status";
      newFileSubmit.disabled = false;
      newFileSubmit.textContent = "创建";
      newFileModal.classList.add("open");
      setTimeout(() => newFileInput.focus(), 100);
    });
  });

  function closeNewFileModal() {
    newFileModal.classList.remove("open");
  }

  newFileClose.addEventListener("click", closeNewFileModal);
  newFileModal.addEventListener("click", (e) => {
    if (e.target === newFileModal) closeNewFileModal();
  });

  newFileInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") newFileSubmit.click();
  });

  newFileSubmit.addEventListener("click", async () => {
    const title = newFileInput.value.trim();
    if (!title) {
      newFileStatus.textContent = "请输入标题";
      newFileStatus.className = "modal-status error";
      return;
    }

    newFileSubmit.disabled = true;
    newFileSubmit.textContent = "创建中…";

    try {
      const resp = await fetch(`/api/new/${newFileTarget}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title }),
      });
      const data = await resp.json();

      if (data.ok) {
        newFileStatus.textContent = "已创建，跳转中…";
        newFileStatus.className = "modal-status success";
        setTimeout(() => {
          closeNewFileModal();
          window.location.href = `/view/${data.category}/${data.filename}`;
        }, 400);
      } else {
        newFileStatus.textContent = data.error || "创建失败";
        newFileStatus.className = "modal-status error";
        newFileSubmit.disabled = false;
        newFileSubmit.textContent = "创建";
      }
    } catch (err) {
      newFileStatus.textContent = "网络错误，请重试";
      newFileStatus.className = "modal-status error";
      newFileSubmit.disabled = false;
      newFileSubmit.textContent = "创建";
    }
  });
});

/* ─── 工作台创作助手 ─── */
(function () {
  const wbChatMessages = document.getElementById("workbenchChatMessages");
  const wbChatInput = document.getElementById("workbenchChatInput");
  const wbChatSend = document.getElementById("workbenchChatSend");
  const wbOutputBody = document.getElementById("workbenchOutputBody");
  if (!wbChatMessages || !wbChatInput || !wbChatSend || !wbOutputBody) return;

  let wbGenerating = false;

  function wbAddMsg(text, role) {
    const div = document.createElement("div");
    div.className = "chat-msg chat-" + role;
    div.textContent = text;
    wbChatMessages.appendChild(div);
    wbChatMessages.scrollTop = wbChatMessages.scrollHeight;
  }

  function wbSetOutput(html) {
    wbOutputBody.innerHTML = html;
  }

  function wbSetOutputError(msg) {
    wbOutputBody.innerHTML =
      '<div class="workbench-output-error">' + escapeHtml(msg) + "</div>";
  }

  function wbShowLoading() {
    const div = document.createElement("div");
    div.className = "chat-msg chat-loading";
    div.id = "wbLoadingMsg";
    div.textContent = "思考中";
    wbChatMessages.appendChild(div);
    wbChatMessages.scrollTop = wbChatMessages.scrollHeight;
    let dots = 0;
    return setInterval(function () {
      dots = (dots + 1) % 4;
      const el = document.getElementById("wbLoadingMsg");
      if (el) el.textContent = "思考中" + ".".repeat(dots);
    }, 400);
  }

  function wbHideLoading(interval) {
    clearInterval(interval);
    const el = document.getElementById("wbLoadingMsg");
    if (el) el.remove();
  }

  function escapeHtml(s) {
    const d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML;
  }

  async function wbSend() {
    const text = wbChatInput.value.trim();
    if (!text || wbGenerating) return;
    wbChatInput.value = "";
    wbAddMsg(text, "user");
    wbGenerating = true;
    wbChatSend.disabled = true;

    const loadingInterval = wbShowLoading();

    try {
      const resp = await fetch("/api/chat_index", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await resp.json();

      if (data.ok) {
        const taskId = data.task_id;
        const startedAt = Date.now();
        (function wbPoll() {
          if (Date.now() - startedAt > 300000) {
            wbHideLoading(loadingInterval);
            wbAddMsg("请求超时，请重试", "assistant");
            wbGenerating = false;
            wbChatSend.disabled = false;
            return;
          }
          fetch("/api/task/" + taskId)
            .then(function (r) {
              if (r.status === 410) throw new Error("gone");
              if (!r.ok) throw new Error("err");
              return r.json();
            })
            .then(function (td) {
              if (!td.ok || td.status === "running") {
                setTimeout(wbPoll, 2000);
                return;
              }
              wbHideLoading(loadingInterval);
              if (td.content) {
                wbSetOutput(
                  '<div class="workbench-output-content">' +
                    escapeHtml(td.content) +
                    "</div>"
                );
                wbAddMsg("已完成！已保存到文件", "assistant");
              } else {
                wbAddMsg(td.error || "创作失败", "assistant");
                wbSetOutputError(td.error || "创作失败");
              }
              wbGenerating = false;
              wbChatSend.disabled = false;
            })
            .catch(function (e) {
              if (e && e.message === "gone") {
                wbHideLoading(loadingInterval);
                wbAddMsg("系统繁忙，请稍后再试", "assistant");
                wbGenerating = false;
                wbChatSend.disabled = false;
                return;
              }
              setTimeout(wbPoll, 2000);
            });
        })();
      } else {
        wbHideLoading(loadingInterval);
        wbAddMsg(data.error || "请求失败", "assistant");
        wbGenerating = false;
        wbChatSend.disabled = false;
      }
    } catch (err) {
      wbHideLoading(loadingInterval);
      wbAddMsg("网络错误", "assistant");
      wbGenerating = false;
      wbChatSend.disabled = false;
    }
  }

  wbChatSend.addEventListener("click", wbSend);
  wbChatInput.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      wbSend();
    }
  });
})();

/* ─── Inline editing (project name / author) ─── */
document.querySelectorAll(".meta-value.editable").forEach((el) => {
  const field = el.dataset.field;

  el.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      el.blur();
    }
  });

  el.addEventListener("blur", () => {
    const val = el.textContent.trim();
    if (!val) {
      el.textContent = field === "name" ? "未命名作品" : "未设置";
      return;
    }
    fetch("/api/project", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ [field]: val }),
    }).catch(() => showToast("保存失败", "error"));
  });
});

/* ─── Toast ─── */
function showToast(msg, type) {
  type = type || "info";
  const c = document.getElementById("toastContainer");
  const el = document.createElement("div");
  el.className = `toast toast-${type}`;
  el.textContent = msg;
  el.addEventListener("click", () => {
    el.classList.add("toast-out");
    setTimeout(() => el.remove(), 300);
  });
  c.appendChild(el);
  setTimeout(() => {
    if (el.parentNode) {
      el.classList.add("toast-out");
      setTimeout(() => el.remove(), 300);
    }
  }, 3500);
}

/* ─── 侧边栏开关（≤900px 自动隐藏）──────────── */
function toggleSidebar() {
  document.querySelector(".sidebar").classList.toggle("open");
  document.querySelector(".sidebar-overlay").classList.toggle("open");
}

function closeSidebar() {
  document.querySelector(".sidebar").classList.remove("open");
  document.querySelector(".sidebar-overlay").classList.remove("open");
}

/* ─── Delete file from card ─── */
function deleteFile(btn) {
  const cat = btn.dataset.category;
  const name = btn.dataset.filename;
  if (!confirm(`确定要删除「${name}」吗？此操作不可恢复。`)) return;

  fetch(`/api/delete/${cat}/${name}`, { method: "POST" })
    .then((r) => r.json())
    .then((d) => {
      if (d.ok) {
        const card = btn.closest(".file-card");
        card.style.opacity = "0";
        card.style.transform = "scale(0.95)";
        setTimeout(() => card.remove(), 300);
        showToast("已删除", "success");
      } else {
        showToast("删除失败", "error");
      }
    })
    .catch(() => showToast("网络错误", "error"));
}
