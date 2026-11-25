/* NEURIX Social — client runtime */
(function () {
  "use strict";

  const csrf = () => {
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? m[1] : "";
  };

  window.NX = {
    csrf,
    async post(url, data) {
      const body = data instanceof FormData ? data : new URLSearchParams(data || {});
      const res = await fetch(url, {
        method: "POST",
        headers: { "X-CSRFToken": csrf(), "X-Requested-With": "XMLHttpRequest" },
        body,
        credentials: "same-origin",
      });
      if (!res.ok) throw new Error((await res.text()) || res.statusText);
      const ct = res.headers.get("content-type") || "";
      return ct.includes("json") ? res.json() : res.text();
    },
    toast(msg, kind) {
      let host = document.querySelector(".alerts");
      if (!host) {
        host = document.createElement("div");
        host.className = "alerts";
        document.body.appendChild(host);
      }
      const el = document.createElement("div");
      el.className = "alert " + (kind || "info");
      el.textContent = msg;
      host.appendChild(el);
      setTimeout(() => {
        el.style.transition = "opacity .4s, transform .4s";
        el.style.opacity = "0";
        el.style.transform = "translateX(30px)";
        setTimeout(() => el.remove(), 400);
      }, 3600);
    },
  };

  /* ---------------- Theme ---------------- */
  const root = document.documentElement;
  const saved = localStorage.getItem("nx-theme");
  if (saved) root.setAttribute("data-theme", saved);

  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-theme-toggle]");
    if (!t) return;
    const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
    root.setAttribute("data-theme", next);
    localStorage.setItem("nx-theme", next);
  });

  /* ---------------- Reactions ---------------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-react]");
    if (!btn) return;
    e.preventDefault();
    const postId = btn.dataset.post;
    const kind = btn.dataset.react;
    try {
      const data = await NX.post(`/feed/p/${postId}/react/`, { kind });
      const card = btn.closest(".post");
      const likeBtn = card.querySelector('[data-react="like"]');
      const countEl = card.querySelector("[data-like-count]");
      if (countEl) countEl.textContent = data.count;
      card.querySelectorAll("[data-react]").forEach((b) => b.classList.remove("active"));
      if (data.active) {
        const active = card.querySelector(`[data-react="${data.active}"]`);
        if (active) active.classList.add("active");
      }
    } catch (err) {
      NX.toast("Could not react. Please try again.", "error");
    }
  });

  /* ---------------- Save ---------------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-save]");
    if (!btn) return;
    e.preventDefault();
    try {
      const data = await NX.post(`/feed/p/${btn.dataset.save}/save/`);
      btn.classList.toggle("active", data.saved);
      NX.toast(data.saved ? "Saved to your collection" : "Removed from saved", "success");
    } catch (err) {
      NX.toast("Could not save post.", "error");
    }
  });

  /* ---------------- Follow ---------------- */
  document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-follow]");
    if (!btn) return;
    e.preventDefault();
    try {
      const data = await NX.post(`/social/follow/${btn.dataset.follow}/`);
      btn.textContent = data.following ? "Following" : "Follow";
      btn.classList.toggle("btn-primary", !data.following);
      const c = document.querySelector("[data-followers-count]");
      if (c) c.textContent = data.followers;
    } catch (err) {
      NX.toast("Could not update follow.", "error");
    }
  });

  /* ---------------- Inline comment ---------------- */
  document.addEventListener("submit", async (e) => {
    const form = e.target.closest("[data-comment-form]");
    if (!form) return;
    e.preventDefault();
    const postId = form.dataset.commentForm;
    const ta = form.querySelector("textarea");
    if (!ta.value.trim()) return;
    const fd = new FormData(form);
    try {
      const html = await NX.post(`/feed/p/${postId}/comment/`, fd);
      const list = document.querySelector(`[data-comments="${postId}"]`);
      if (list) list.insertAdjacentHTML("beforeend", html);
      ta.value = "";
      ta.style.height = "auto";
      const cnt = document.querySelector(`[data-comment-count="${postId}"]`);
      if (cnt) cnt.textContent = parseInt(cnt.textContent || "0", 10) + 1;
    } catch (err) {
      NX.toast("Comment failed.", "error");
    }
  });

  /* ---------------- Auto-grow textareas ---------------- */
  document.addEventListener("input", (e) => {
    const ta = e.target;
    if (ta.tagName === "TEXTAREA" && ta.dataset.autogrow !== "off") {
      ta.style.height = "auto";
      ta.style.height = Math.min(ta.scrollHeight, 220) + "px";
    }
  });

  /* ---------------- Media preview ---------------- */
  document.addEventListener("change", (e) => {
    const input = e.target.closest("[data-media-input]");
    if (!input) return;
    const preview = document.querySelector(input.dataset.mediaInput);
    if (!preview) return;
    preview.innerHTML = "";
    Array.from(input.files).slice(0, 4).forEach((f) => {
      const url = URL.createObjectURL(f);
      const el = document.createElement(f.type.startsWith("video") ? "video" : "img");
      el.src = url;
      if (el.tagName === "VIDEO") el.controls = true;
      el.style.cssText = "width:100%;max-height:260px;object-fit:cover;border-radius:12px;margin-top:8px";
      preview.appendChild(el);
    });
  });

  /* ---------------- Infinite scroll ---------------- */
  let loading = false;
  const sentinel = document.querySelector("[data-infinite]");
  if (sentinel && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(async (entries) => {
      if (!entries[0].isIntersecting || loading) return;
      const next = sentinel.dataset.next;
      if (!next) return;
      loading = true;
      sentinel.innerHTML = '<div class="spinner" style="margin:20px auto"></div>';
      try {
        const res = await fetch(next, { headers: { "X-Requested-With": "XMLHttpRequest" } });
        const html = await res.text();
        const tmp = document.createElement("div");
        tmp.innerHTML = html;
        const feed = document.querySelector("[data-feed]");
        tmp.querySelectorAll(".post").forEach((p) => feed.appendChild(p));
        const newSentinel = tmp.querySelector("[data-infinite]");
        if (newSentinel && newSentinel.dataset.next) {
          sentinel.dataset.next = newSentinel.dataset.next;
          sentinel.innerHTML = "";
        } else {
          sentinel.remove();
        }
      } catch (err) {
        sentinel.innerHTML = "";
      }
      loading = false;
    }, { rootMargin: "400px" });
    io.observe(sentinel);
  }

  /* ---------------- Modals ---------------- */
  document.addEventListener("click", (e) => {
    const open = e.target.closest("[data-modal-open]");
    if (open) {
      e.preventDefault();
      const m = document.querySelector(open.dataset.modalOpen);
      if (m) m.classList.add("open");
    }
    if (e.target.classList.contains("modal-backdrop") || e.target.closest("[data-modal-close]")) {
      const m = e.target.closest(".modal-backdrop");
      if (m) m.classList.remove("open");
    }
  });

  /* ---------------- Notifications websocket ---------------- */
  if (window.NX_USER_ID) {
    try {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${proto}://${location.host}/ws/notifications/`);
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === "notification") {
          const d = msg.data;
          NX.toast(d.text, "info");
          const badge = document.querySelector("[data-notif-badge]");
          if (badge) {
            badge.textContent = (parseInt(badge.textContent || "0", 10) + 1);
            badge.classList.remove("hidden");
          }
        }
      };
    } catch (err) { /* websockets unavailable */ }
  }

  /* ---------------- Chat ---------------- */
  const chatBody = document.querySelector("[data-chat-body]");
  if (chatBody) {
    const convoId = chatBody.dataset.chatBody;
    const form = document.querySelector("[data-chat-form]");
    const input = form ? form.querySelector("textarea") : null;
    const typingEl = document.querySelector("[data-typing]");
    let ws = null;
    let typingTimer = null;

    const scrollDown = () => { chatBody.scrollTop = chatBody.scrollHeight; };
    scrollDown();

    const appendMsg = (m, mine) => {
      const div = document.createElement("div");
      div.className = "msg " + (mine ? "mine" : "theirs");
      div.innerHTML = `${m.reply ? `<div class="reply-quote">${m.reply}</div>` : ""}
        <div>${escapeHtml(m.body)}</div>
        ${m.attachment ? `<a href="${m.attachment}" target="_blank" class="small">📎 Attachment</a>` : ""}
        <span class="time">${new Date(m.created_at).toLocaleTimeString([], {hour:"2-digit",minute:"2-digit"})}</span>`;
      chatBody.appendChild(div);
      scrollDown();
    };

    const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

    try {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${location.host}/ws/chat/${convoId}/`);
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === "message" && msg.data.sender_id !== window.NX_USER_ID) {
          appendMsg(msg.data, false);
        } else if (msg.type === "typing" && typingEl) {
          typingEl.textContent = msg.is_typing ? `${msg.name} is typing…` : "";
        } else if (msg.type === "presence") {
          const dot = document.querySelector("[data-presence]");
          if (dot) dot.textContent = msg.online ? "Online" : "Offline";
        }
      };
    } catch (err) { /* fallback to HTTP */ }

    if (input) {
      input.addEventListener("input", () => {
        if (!ws || ws.readyState !== 1) return;
        ws.send(JSON.stringify({ action: "typing", is_typing: true }));
        clearTimeout(typingTimer);
        typingTimer = setTimeout(() => ws.send(JSON.stringify({ action: "typing", is_typing: false })), 1200);
      });
      input.addEventListener("keydown", (e) => {
        if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); form.requestSubmit(); }
      });
    }

    if (form) {
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(form);
        if (!fd.get("body") && !fd.get("attachment")) return;
        const btn = form.querySelector("button[type=submit]");
        if (btn) btn.disabled = true;
        try {
          const data = await NX.post(`/messages/${convoId}/send/`, fd);
          appendMsg(data, true);
          form.reset();
          if (input) input.style.height = "auto";
        } catch (err) {
          NX.toast("Message failed to send.", "error");
        }
        if (btn) btn.disabled = false;
      });
    }
  }

  /* ---------------- Story viewer ---------------- */
  document.addEventListener("click", (e) => {
    const s = e.target.closest("[data-story]");
    if (s) window.location.href = `/stories/${s.dataset.story}/`;
  });

  /* ---------------- Confirm actions ---------------- */
  document.addEventListener("submit", (e) => {
    const f = e.target.closest("[data-confirm]");
    if (f && !confirm(f.dataset.confirm)) e.preventDefault();
  });
})();
