(function () {
  const STORAGE_KEY = "novelforge_chat";

  const panel = document.getElementById("globalChatPanel");
  const messagesEl = document.getElementById("globalChatMessages");
  const inputEl = document.getElementById("globalChatInput");
  const sendEl = document.getElementById("globalChatSend");
  const toggleBtn = document.getElementById("globalChatToggle");
  const overlay = document.getElementById("globalChatOverlay");

  if (!panel) return;

  let taskId = null;
  let chatGenerating = false;

  function saveState() {
    const items = [];
    messagesEl.querySelectorAll(".chat-msg").forEach(function (el) {
      items.push({
        text: el.textContent,
        className: el.className,
        html: el.innerHTML,
      });
    });
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({ messages: items, taskId: taskId })
    );
  }

  function restoreState() {
    var raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    try {
      var data = JSON.parse(raw);
      if (data.taskId) taskId = data.taskId;
      (data.messages || []).forEach(function (item) {
        var div = document.createElement("div");
        div.className = item.className || "chat-msg chat-assistant";
        if (item.html && /<a\s/.test(item.html)) {
          div.innerHTML = item.html;
        } else {
          div.textContent = item.text || "";
        }
        messagesEl.appendChild(div);
      });
      messagesEl.scrollTop = messagesEl.scrollHeight;
      if (taskId) pollChatTask(taskId);
    } catch (e) {
      localStorage.removeItem(STORAGE_KEY);
    }
  }

  function escapeHtml(s) {
    var d = document.createElement("div");
    d.textContent = s;
    return d.innerHTML;
  }

  function addChatMessage(text, role) {
    var div = document.createElement("div");
    div.className = "chat-msg chat-" + role;
    div.textContent = text;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    saveState();
  }

  function addChatLink(text, url, role) {
    var div = document.createElement("div");
    div.className = "chat-msg chat-" + role;
    div.innerHTML = text + ' <a href="' + url + '" class="msg-link">打开查看</a>';
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    saveState();
  }

  function addChatLoading() {
    var div = document.createElement("div");
    div.className = "chat-msg chat-loading";
    div.id = "globalChatLoadingMsg";
    div.textContent = "思考中";
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    var dots = 0;
    var interval = setInterval(function () {
      dots = (dots + 1) % 4;
      var el = document.getElementById("globalChatLoadingMsg");
      if (el) el.textContent = "思考中" + ".".repeat(dots);
    }, 400);
    return interval;
  }

  function removeChatLoading(interval) {
    clearInterval(interval);
    var el = document.getElementById("globalChatLoadingMsg");
    if (el) el.remove();
    saveState();
  }

  function pollChatTask(id, loadingInterval) {
    loadingInterval = loadingInterval || null;
    var startedAt = Date.now();
    var errorCount = 0;
    (function poll() {
      if (Date.now() - startedAt > 300000) {
        if (loadingInterval) removeChatLoading(loadingInterval);
        addChatMessage("请求超时，请重试", "assistant");
        taskId = null;
        chatGenerating = false;
        if (sendEl) sendEl.disabled = false;
        saveState();
        return;
      }
      fetch("/api/task/" + id)
        .then(function (r) {
          if (r.status === 410) throw new Error("gone");
          if (!r.ok) throw new Error("status " + r.status);
          return r.json();
        })
        .then(function (data) {
          errorCount = 0;
          if (!data.ok || data.status === "running") {
            setTimeout(poll, 2000);
            return;
          }
          if (loadingInterval) removeChatLoading(loadingInterval);
          if (data.filename) {
            var url = "/view/" + data.category + "/" + data.filename;
            addChatLink("已完成，已保存到文件", url, "assistant");
            setTimeout(function () {
              location.reload();
            }, 1500);
          } else {
            addChatMessage(data.error || "创作失败", "assistant");
          }
          taskId = null;
          chatGenerating = false;
          if (sendEl) sendEl.disabled = false;
          saveState();
        })
        .catch(function (e) {
          errorCount++;
          if (errorCount >= 5 || (e && e.message === "gone")) {
            if (loadingInterval) removeChatLoading(loadingInterval);
            addChatMessage("系统繁忙，请稍后再试", "assistant");
            taskId = null;
            chatGenerating = false;
            if (sendEl) sendEl.disabled = false;
            saveState();
            return;
          }
          setTimeout(poll, 2000);
        });
    })();
  }

  function sendMessage() {
    var text = inputEl.value.trim();
    if (!text || chatGenerating) return;
    inputEl.value = "";
    addChatMessage(text, "user");
    chatGenerating = true;
    if (sendEl) sendEl.disabled = true;
    saveState();

    var loadingInterval = addChatLoading();
    saveState();

    fetch("/api/chat_index", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    })
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        if (data.ok) {
          taskId = data.task_id;
          saveState();
          pollChatTask(data.task_id, loadingInterval);
        } else {
          removeChatLoading(loadingInterval);
          addChatMessage(data.error || "请求失败", "assistant");
          chatGenerating = false;
          if (sendEl) sendEl.disabled = false;
          saveState();
        }
      })
      .catch(function () {
        removeChatLoading(loadingInterval);
        addChatMessage("网络错误", "assistant");
        chatGenerating = false;
        if (sendEl) sendEl.disabled = false;
        saveState();
      });
  }

  function toggleChat() {
    panel.classList.toggle("open");
    if (overlay) overlay.classList.toggle("open");
    if (panel.classList.contains("open")) {
      setTimeout(function () {
        if (inputEl) inputEl.focus();
      }, 300);
    }
  }

  function closeChat() {
    panel.classList.remove("open");
    if (overlay) overlay.classList.remove("open");
  }

  if (toggleBtn) toggleBtn.addEventListener("click", toggleChat);
  if (sendEl) sendEl.addEventListener("click", sendMessage);
  if (inputEl) {
    inputEl.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });
  }

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && panel.classList.contains("open")) {
      closeChat();
    }
  });

  restoreState();
})();
