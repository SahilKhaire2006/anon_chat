(function () {
  "use strict";

  const chatLog = document.getElementById("chat-log");
  const chatForm = document.getElementById("chat-form");
  const messageInput = document.getElementById("message-input");
  const sendButton = document.getElementById("send-button");
  const statusEl = document.getElementById("connection-status");
  const onlineEl = document.getElementById("online-count");
  const handleEl = document.getElementById("user-handle");
  const charCountEl = document.getElementById("char-count");

  let socket = null;
  let currentUser = null;
  let reconnectTimer = null;
  let reconnectDelayMs = 1500;

  function resolveWebSocketUrl() {
    const params = new URLSearchParams(window.location.search);
    const queryWs = params.get("ws");
    if (queryWs) {
      return queryWs;
    }

    if (window.CHAT_CONFIG && window.CHAT_CONFIG.wsUrl) {
      return window.CHAT_CONFIG.wsUrl;
    }

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.hostname || "localhost";
    const port = host === "localhost" || host === "127.0.0.1" ? ":8000" : "";
    return `${protocol}//${host}${port}/ws`;
  }

  function setStatus(state, text) {
    statusEl.className = `status-badge status-${state}`;
    statusEl.textContent = text;
    const isConnected = state === "connected";
    messageInput.disabled = !isConnected;
    sendButton.disabled = !isConnected;
  }

  function formatTime(isoString) {
    if (!isoString) {
      return "";
    }
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) {
      return "";
    }
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function scrollToBottom() {
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  function appendSystemMessage(text, timestamp) {
    const row = document.createElement("div");
    row.className = "system-row";
    const timeLabel = formatTime(timestamp);
    row.textContent = timeLabel ? `${text} (${timeLabel})` : text;
    chatLog.appendChild(row);
    scrollToBottom();
  }

  function appendChatMessage(user, text, timestamp) {
    const row = document.createElement("div");
    const isSelf = currentUser && user === currentUser;
    row.className = isSelf ? "message-row is-self" : "message-row";

    const meta = document.createElement("div");
    meta.className = "message-meta";

    const userSpan = document.createElement("span");
    userSpan.className = "message-user";
    userSpan.textContent = isSelf ? `${user} (You)` : user;

    const timeSpan = document.createElement("span");
    timeSpan.className = "message-time";
    timeSpan.textContent = formatTime(timestamp);

    meta.appendChild(userSpan);
    meta.appendChild(timeSpan);

    const body = document.createElement("div");
    body.className = "message-text";
    body.textContent = text;

    row.appendChild(meta);
    row.appendChild(body);
    chatLog.appendChild(row);
    scrollToBottom();
  }

  function handlePayload(payload) {
    if (!payload || typeof payload !== "object") {
      return;
    }

    if (typeof payload.online === "number") {
      onlineEl.textContent = `Online: ${payload.online}`;
    }

    switch (payload.type) {
      case "welcome":
        currentUser = payload.user || null;
        handleEl.textContent = currentUser ? `ID: ${currentUser}` : "ID: —";
        chatLog.innerHTML = "";
        if (Array.isArray(payload.history)) {
          payload.history.forEach((item) => {
            appendChatMessage(item.user, item.text, item.timestamp);
          });
        }
        break;
      case "system":
        appendSystemMessage(payload.text, payload.timestamp);
        break;
      case "message":
        appendChatMessage(payload.user, payload.text, payload.timestamp);
        break;
      default:
        break;
    }
  }

  function connect() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }

    const wsUrl = resolveWebSocketUrl();
    setStatus("connecting", "Connecting...");

    socket = new WebSocket(wsUrl);

    socket.addEventListener("open", function () {
      reconnectDelayMs = 1500;
      setStatus("connected", "Connected");
      messageInput.focus();
    });

    socket.addEventListener("message", function (event) {
      try {
        const parsed = JSON.parse(event.data);
        handlePayload(parsed);
      } catch (_err) {
        // Ignore malformed frames
      }
    });

    socket.addEventListener("close", function () {
      setStatus("disconnected", "Disconnected");
      scheduleReconnect();
    });

    socket.addEventListener("error", function () {
      setStatus("disconnected", "Connection error");
    });
  }

  function scheduleReconnect() {
    if (reconnectTimer) {
      return;
    }
    reconnectTimer = setTimeout(function () {
      reconnectDelayMs = Math.min(reconnectDelayMs * 1.5, 15000);
      connect();
    }, reconnectDelayMs);
  }

  chatForm.addEventListener("submit", function (event) {
    event.preventDefault();
    if (!socket || socket.readyState !== WebSocket.OPEN) {
      return;
    }

    const text = messageInput.value.trim();
    if (!text) {
      return;
    }

    socket.send(JSON.stringify({ text: text }));
    messageInput.value = "";
    charCountEl.textContent = "0 / 1000";
    messageInput.focus();
  });

  messageInput.addEventListener("input", function () {
    charCountEl.textContent = `${messageInput.value.length} / 1000`;
  });

  connect();
})();
