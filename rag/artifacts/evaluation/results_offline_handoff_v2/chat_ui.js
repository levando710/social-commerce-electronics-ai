
    const chat = document.querySelector("#chat");
    const form = document.querySelector("#form");
    const query = document.querySelector("#query");
    const send = document.querySelector("#send");
    const profile = document.querySelector("#profile");
    const historyEnabled = document.body.dataset.history === "1";
    profile.hidden = historyEnabled;
    document.querySelector("#clear-profile").hidden = !historyEnabled;
    document.querySelector("#clear-profile").addEventListener("click", async () => {
      if (send.disabled) return;
      if (!confirm("Xóa lịch sử tìm kiếm và các lựa chọn đã ghi trên trình duyệt này?")) return;
      try {
        const response = await fetch("/api/profile/reset", {method:"POST", headers:{"Content-Type":"application/json"}, body:"{}"});
        if (!response.ok) throw new Error("Không xóa được lịch sử");
        sessionId = null;
        chat.replaceChildren();
        addBubble("assistant", "Đã xóa lịch sử và sở thích.");
      } catch (error) { addBubble("assistant", error.message); }
    });
    let sessionId = null;
    document.querySelector("#new-chat").addEventListener("click", () => {
      if (send.disabled) return;
      sessionId = null;
      chat.replaceChildren();
      profile.disabled = false;
      addBubble("assistant", "Đã bắt đầu hội thoại mới.");
    });

    function escapeHtml(value) {
      return String(value ?? "").replace(/[&<>"']/g, c => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      }[c]));
    }

    function addBubble(role, content) {
      const row = document.createElement("div");
      row.className = `row ${role}`;
      const bubble = document.createElement("div");
      bubble.className = "bubble";
      if (typeof content === "string") bubble.textContent = content;
      else bubble.appendChild(content);
      row.appendChild(bubble);
      chat.appendChild(row);
      chat.scrollTop = chat.scrollHeight;
      return row;
    }

    function resultView(data) {
      const wrap = document.createElement("div");
      const intro = document.createElement("div");
      intro.textContent = data.results.length
        ? `Mình tìm thấy ${data.results.length} kết quả liên quan nhất:`
        : "Chưa tìm thấy kết quả phù hợp.";
      wrap.appendChild(intro);
      if (data.answer) {
        if (data.answer_mode && data.answer_mode.startsWith("catalog_template")) {
          const label = document.createElement("div");
          label.className = "llm-note";
          label.textContent = "Trả lời từ dữ liệu sản phẩm, không dùng AI sinh văn bản.";
          wrap.appendChild(label);
        }
        const answer = document.createElement("div");
        answer.className = "answer";
        answer.textContent = data.answer;
        wrap.appendChild(answer);
      } else if (data.llm_error) {
        const note = document.createElement("div");
        note.className = "llm-note";
        note.textContent = "Gemini chưa trả lời: " + data.llm_error;
        wrap.appendChild(note);
      }
      if (data.query_plan && !historyEnabled) {
        const plan = document.createElement("div");
        plan.className = "llm-note";
        const tags = (data.query_plan.tags || []).join(", ");
        plan.textContent = `Query understanding (${data.query_plan.source}): ${data.query_plan.query_rewrite || data.query} ${tags ? " | tags: " + tags : ""}`;
        wrap.appendChild(plan);
      }
      const cards = document.createElement("div");
      cards.className = "cards";
      for (const item of data.results) {
        const card = document.createElement("div");
        card.className = "card";
        const image = item.product_images?.[0]
          ? `<img src="/image?path=${encodeURIComponent(item.product_images[0])}" alt="">`
          : `<div class="placeholder">No image</div>`;
        const scoreLabel = historyEnabled ? "" : `Điểm ${item.score} · `;
        const specNotice = (item.catalog_facts?.fact_warnings || []).includes("ram_capacity_requires_review")
          ? '<div class="llm-note">Thông số RAM trong nguồn dữ liệu cần kiểm tra lại; chưa được xác minh.</div>' : '';
        card.innerHTML = `
          ${image}
          <div>
            <div class="title">${escapeHtml(item.title)}</div>
            <div class="meta">${escapeHtml(scoreLabel)}Rating ${escapeHtml(item.average_rating)} · ${escapeHtml(item.review_count)} review · ${escapeHtml(item.brand)}</div>
            <div class="evidence">${escapeHtml(item.evidence)}</div>
            ${specNotice}
          </div>`;
        if (historyEnabled) {
          const reviews = document.createElement("details");
          const heading = document.createElement("summary");
          heading.textContent = "Ý kiến người dùng công khai";
          const body = document.createElement("div");
          body.className = "evidence";
          reviews.append(heading, body);
          let loaded = false;
          reviews.addEventListener("toggle", async () => {
            if (!reviews.open || loaded) return;
            body.textContent = "Đang tải...";
            try {
              const response = await fetch('/api/reviews?item_id=' + encodeURIComponent(item.doc_id));
              const result = await response.json();
              if (!response.ok) throw new Error(result.error);
              body.textContent = result.notice + '\n' + (result.reviews.length
                ? result.reviews.map(r => '[' + r.doc_id + '] ' + r.title + '\n' + r.text).join('\n\n')
                : 'Chưa có review phù hợp trong nguồn train.');
              body.style.whiteSpace = "pre-wrap";
              loaded = true;
            } catch (error) { body.textContent = error.message; }
          });
          card.lastElementChild.appendChild(reviews);
        }
        if (historyEnabled) {
          const actions = document.createElement("div");
          actions.style.cssText = "display:flex;gap:8px;margin-top:8px;flex-wrap:wrap";
          const selected = data.profile_actions?.[item.doc_id] || {};
          for (const [kind, label, activeLabel, undo] of [
            ["view", "Đánh dấu đã xem", "Đã xem", null],
            ["like", "Thích", "Bỏ thích", "unlike"],
            ["save", "Lưu", "Bỏ lưu", "unsave"]]) {
            const button = document.createElement("button");
            button.type = "button";
            button.style.cssText = "font-size:12px;padding:6px 10px;border-radius:6px";
            let active = Boolean(selected[kind]);
            button.textContent = active ? activeLabel : label;
            button.disabled = active && !undo;
            button.addEventListener("click", async () => {
              button.disabled = true;
              try {
                const response = await fetch("/api/events", {method:"POST", headers:{"Content-Type":"application/json"},
                  body:JSON.stringify({kind:active && undo ? undo : kind, item_id:item.doc_id, event_id:crypto.randomUUID()})});
                const result = await response.json();
                if (!response.ok) throw new Error(result.error || "Không lưu được lựa chọn");
                active = Boolean(result.profile.active_actions?.[item.doc_id]?.[kind]);
                button.textContent = active ? activeLabel : label;
              } catch (error) { addBubble("assistant", error.message); }
              finally { button.disabled = active && !undo; }
            });
            actions.appendChild(button);
          }
          card.lastElementChild.appendChild(actions);
        }
        cards.appendChild(card);
      }
      wrap.appendChild(cards);
      if (data.recommendations?.length) {
        const feed = document.createElement("div");
        feed.className = "answer";
        const title = document.createElement("strong");
        title.textContent = historyEnabled ? "Gợi ý cho bạn" : "Gợi ý theo nhu cầu hiện tại";
        feed.appendChild(title);
        for (const item of data.recommendations) {
          const line = document.createElement("div");
          line.textContent = item.title;
          feed.appendChild(line);
        }
        wrap.appendChild(feed);
      }
      return wrap;
    }

    async function ask(text) {
      addBubble("user", text);
      query.value = "";
      send.disabled = true;
      const loading = addBubble("assistant", "Đang truy xuất dữ liệu và gọi Gemini...");
      try {
        const response = await fetch("/api/query", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({query: text, top_k: 5, use_llm: true, use_query_llm: false,
            session_id: sessionId, user_index: profile.value === "" ? null : Number(profile.value)})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Truy xuất thất bại");
        sessionId = data.session_id || null;
        profile.disabled = Boolean(sessionId);
        loading.remove();
        addBubble("assistant", resultView(data));
      } catch (error) {
        loading.remove();
        addBubble("assistant", "Có lỗi khi truy vấn: " + error.message);
      } finally {
        send.disabled = false;
        query.focus();
      }
    }

    form.addEventListener("submit", event => {
      event.preventDefault();
      const text = query.value.trim();
      if (text) ask(text);
    });
    document.querySelectorAll(".chip").forEach(chip => {
      chip.addEventListener("click", () => ask(chip.textContent.trim()));
    });
    query.focus();
  