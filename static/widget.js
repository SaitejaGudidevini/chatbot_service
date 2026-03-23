(function () {
  "use strict";

  // --- Configuration ---
  var scriptTag = document.currentScript;
  var clientKey = scriptTag.getAttribute("data-client-key") || "";
  var apiVersion = scriptTag.getAttribute("data-api-version") || "v1";
  var baseUrl = scriptTag.src.replace(/\/static\/widget\.js(\?.*)?$/, "");

  // Session persistence
  var SESSION_KEY = "starship_chat_session";
  var sessionId =
    sessionStorage.getItem(SESSION_KEY) || crypto.randomUUID();
  sessionStorage.setItem(SESSION_KEY, sessionId);

  // --- Shadow DOM container ---
  var host = document.createElement("div");
  host.id = "starship-chat-widget";
  document.body.appendChild(host);
  var shadow = host.attachShadow({ mode: "open" });

  // --- CSS ---
  var style = document.createElement("style");
  style.textContent =
    '*,:before,:after{box-sizing:border-box;margin:0;padding:0}' +

    /* Bubble */
    '.sc-bubble{position:fixed;bottom:24px;right:24px;width:56px;height:56px;border-radius:50%;' +
    'background:#E8845C;color:#fff;border:none;cursor:pointer;display:flex;align-items:center;' +
    'justify-content:center;box-shadow:0 4px 14px rgba(232,132,92,.45);z-index:2147483647;transition:transform .2s}' +
    '.sc-bubble:hover{transform:scale(1.08)}' +
    '.sc-bubble svg{width:28px;height:28px;fill:#fff}' +

    /* Window */
    '.sc-window{position:fixed;bottom:92px;right:24px;width:380px;height:520px;border-radius:16px;' +
    'background:#fff;display:flex;flex-direction:column;box-shadow:0 8px 32px rgba(0,0,0,.18);' +
    'z-index:2147483647;overflow:hidden;opacity:0;transform:translateY(20px);' +
    'pointer-events:none;transition:opacity .25s,transform .25s}' +
    '.sc-window.open{opacity:1;transform:translateY(0);pointer-events:auto}' +

    /* Header */
    '.sc-header{background:#3D5468;color:#fff;padding:10px 16px;display:flex;align-items:center;' +
    'justify-content:space-between;font-family:system-ui,sans-serif;font-size:15px;font-weight:600}' +
    '.sc-header-brand{display:flex;align-items:center;gap:8px}' +
    '.sc-header-logo{height:32px;width:auto}' +
    '.sc-close{background:none;border:none;color:#fff;cursor:pointer;font-size:20px;line-height:1;padding:0 2px}' +

    /* Messages area */
    '.sc-messages{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:10px;' +
    'font-family:system-ui,sans-serif;font-size:14px;line-height:1.5}' +

    /* Bubbles */
    '.sc-msg{max-width:82%;padding:10px 14px;border-radius:14px;word-wrap:break-word;white-space:pre-wrap}' +
    '.sc-msg.user{align-self:flex-end;background:#E8845C;color:#fff;border-bottom-right-radius:4px}' +
    '.sc-msg.bot{align-self:flex-start;background:#f3f4f6;color:#1f2937;border-bottom-left-radius:4px}' +

    /* Citation (GOV-3) */
    '.sc-citation{font-size:11px;color:#6b7280;margin-top:6px;align-self:flex-start;' +
    'display:flex;align-items:center;gap:4px;flex-wrap:wrap}' +
    '.sc-citation a{color:#E8845C;text-decoration:none}' +
    '.sc-citation a:hover{text-decoration:underline}' +
    '.sc-citation .sc-topic{color:#E8845C;font-weight:500}' +

    /* Feedback (GOV-6) */
    '.sc-feedback{align-self:flex-start;display:flex;gap:4px;margin-top:2px}' +
    '.sc-fb-btn{background:none;border:1px solid #e5e7eb;border-radius:6px;padding:3px 8px;' +
    'cursor:pointer;font-size:14px;transition:all .15s;color:#9ca3af;line-height:1}' +
    '.sc-fb-btn:hover{border-color:#E8845C;color:#E8845C}' +
    '.sc-fb-btn.active-up{background:#ecfdf5;border-color:#10b981;color:#10b981}' +
    '.sc-fb-btn.active-down{background:#fef2f2;border-color:#ef4444;color:#ef4444}' +

    /* Typing indicator */
    '.sc-typing{align-self:flex-start;padding:10px 14px;background:#f3f4f6;border-radius:14px;' +
    'border-bottom-left-radius:4px;display:flex;gap:4px;align-items:center}' +
    '.sc-typing span{width:6px;height:6px;background:#9ca3af;border-radius:50%;' +
    'animation:sc-bounce .6s infinite alternate}' +
    '.sc-typing span:nth-child(2){animation-delay:.2s}' +
    '.sc-typing span:nth-child(3){animation-delay:.4s}' +
    '@keyframes sc-bounce{to{opacity:.3;transform:translateY(-4px)}}' +

    /* Input area */
    '.sc-input-row{display:flex;border-top:1px solid #e5e7eb;padding:10px 12px;gap:8px;align-items:center}' +
    '.sc-input{flex:1;border:1px solid #d1d5db;border-radius:20px;padding:8px 14px;font-size:14px;' +
    'font-family:system-ui,sans-serif;outline:none;resize:none;max-height:80px;line-height:1.4}' +
    '.sc-input:focus{border-color:#E8845C}' +
    '.sc-send{width:36px;height:36px;border-radius:50%;background:#E8845C;border:none;cursor:pointer;' +
    'display:flex;align-items:center;justify-content:center;flex-shrink:0}' +
    '.sc-send:disabled{opacity:.5;cursor:default}' +
    '.sc-send svg{width:18px;height:18px;fill:#fff}' +

    /* Error */
    '.sc-error{font-size:13px;color:#dc2626;align-self:center;text-align:center;padding:4px 8px}' +

    /* Disclaimer */
    '.sc-disclaimer{font-size:10px;color:#9ca3af;font-style:italic;align-self:flex-start;margin-top:-4px}' +

    /* Mobile */
    '@media(max-width:440px){' +
      '.sc-window{right:0;bottom:0;width:100%;height:100%;border-radius:0}' +
      '.sc-bubble{bottom:16px;right:16px}' +
    '}';

  shadow.appendChild(style);

  // --- HTML ---
  var chatIcon = '<svg viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/></svg>';
  var sendIcon = '<svg viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>';

  // Bubble
  var bubble = document.createElement("button");
  bubble.className = "sc-bubble";
  bubble.innerHTML = chatIcon;
  bubble.setAttribute("aria-label", "Open chat");
  shadow.appendChild(bubble);

  // Window
  var win = document.createElement("div");
  win.className = "sc-window";
  win.innerHTML =
    '<div class="sc-header">' +
      '<div class="sc-header-brand">' +
        '<img class="sc-header-logo" src="https://www.syrahealth.com/assets/v2/img/syra-health-white-logo.png" alt="Syra Health">' +
      '</div>' +
      '<button class="sc-close" aria-label="Close chat">&times;</button>' +
    '</div>' +
    '<div class="sc-messages"></div>' +
    '<div class="sc-input-row">' +
      '<textarea class="sc-input" placeholder="Type a message\u2026" rows="1"></textarea>' +
      '<button class="sc-send" aria-label="Send">' + sendIcon + '</button>' +
    '</div>';
  shadow.appendChild(win);

  // Element refs
  var closeBtn = win.querySelector(".sc-close");
  var messages = win.querySelector(".sc-messages");
  var input = win.querySelector(".sc-input");
  var sendBtn = win.querySelector(".sc-send");

  // --- Toggle ---
  function toggleOpen() {
    var isOpen = win.classList.toggle("open");
    if (isOpen) input.focus();
  }
  bubble.addEventListener("click", toggleOpen);
  closeBtn.addEventListener("click", toggleOpen);

  // --- Auto-resize textarea ---
  input.addEventListener("input", function () {
    this.style.height = "auto";
    this.style.height = Math.min(this.scrollHeight, 80) + "px";
  });

  // --- Linkify URLs ---
  function linkify(text) {
    return text.replace(
      /(https?:\/\/[^\s<]+)/g,
      '<a href="$1" target="_blank" rel="noopener noreferrer" style="color:inherit;text-decoration:underline">$1</a>'
    );
  }

  // --- Render helpers ---
  function addMessage(text, role) {
    var div = document.createElement("div");
    div.className = "sc-msg " + role;
    if (role === "bot") {
      div.innerHTML = linkify(text);
    } else {
      div.textContent = text;
    }
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return div;
  }

  // GOV-3: Citation with topic name + source URL
  function addCitation(sourceTopic, sourceUrl) {
    if (!sourceTopic && !sourceUrl) return;
    var div = document.createElement("div");
    div.className = "sc-citation";
    var parts = [];
    if (sourceTopic) {
      parts.push('<span class="sc-topic">' + sourceTopic + '</span>');
    }
    if (sourceUrl) {
      parts.push('<a href="' + sourceUrl + '" target="_blank" rel="noopener noreferrer">View source</a>');
    }
    div.innerHTML = "\u{1F4CE} " + parts.join(" \u00B7 ");
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  // GOV-6: Feedback buttons
  function addFeedback(conversationId) {
    if (!conversationId) return;
    var div = document.createElement("div");
    div.className = "sc-feedback";

    var upBtn = document.createElement("button");
    upBtn.className = "sc-fb-btn";
    upBtn.textContent = "\uD83D\uDC4D";
    upBtn.setAttribute("aria-label", "Helpful");

    var downBtn = document.createElement("button");
    downBtn.className = "sc-fb-btn";
    downBtn.textContent = "\uD83D\uDC4E";
    downBtn.setAttribute("aria-label", "Not helpful");

    function submitFeedback(rating) {
      upBtn.classList.remove("active-up");
      downBtn.classList.remove("active-down");
      if (rating === 1) upBtn.classList.add("active-up");
      else downBtn.classList.add("active-down");
      upBtn.disabled = true;
      downBtn.disabled = true;

      fetch(baseUrl + "/api/v1/chat/feedback", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer " + clientKey,
        },
        body: JSON.stringify({ conversation_id: conversationId, rating: rating }),
      }).catch(function () { /* silent */ });
    }

    upBtn.addEventListener("click", function () { submitFeedback(1); });
    downBtn.addEventListener("click", function () { submitFeedback(-1); });

    div.appendChild(upBtn);
    div.appendChild(downBtn);
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  function addDisclaimer() {
    var div = document.createElement("div");
    div.className = "sc-disclaimer";
    div.textContent = "This is general information only and not professional medical advice.";
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  function showTyping() {
    var div = document.createElement("div");
    div.className = "sc-typing";
    div.innerHTML = "<span></span><span></span><span></span>";
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return div;
  }

  function showError(msg) {
    var div = document.createElement("div");
    div.className = "sc-error";
    div.textContent = msg;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  }

  // --- Send ---
  var sending = false;

  function send() {
    var text = input.value.trim();
    if (!text || sending) return;

    addMessage(text, "user");
    input.value = "";
    input.style.height = "auto";

    sending = true;
    sendBtn.disabled = true;
    var typing = showTyping();

    fetch(baseUrl + "/api/" + apiVersion + "/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + clientKey,
      },
      body: JSON.stringify({ question: text, session_id: sessionId }),
    })
      .then(function (res) {
        if (!res.ok) {
          return res.json().then(function (err) {
            throw new Error(err.detail || "Request failed");
          });
        }
        return res.json();
      })
      .then(function (data) {
        typing.remove();
        addMessage(data.answer, "bot");
        addCitation(data.source_topic, data.source_url);
        addFeedback(data.conversation_id);
        addDisclaimer();
      })
      .catch(function (err) {
        typing.remove();
        showError(err.message || "Something went wrong.");
      })
      .finally(function () {
        sending = false;
        sendBtn.disabled = false;
      });
  }

  sendBtn.addEventListener("click", send);
  input.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  });
})();
