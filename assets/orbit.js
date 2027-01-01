/* Plain links and full static lists are usable before this file loads. */
(() => {
  const one = (s, el = document) => el.querySelector(s);
  const all = (s, el = document) => Array.from(el.querySelectorAll(s));
  const drawer = one("#drawer"),
    viewer = one("#viewer"),
    menu = one(".menu");
  for (const modal of [drawer, viewer]) {
    one("button[data-act=close]", modal).onclick = () => modal.close();
    modal.onclick = (event) => {
      if (event.target === modal) modal.close();
    };
  }
  menu.onclick = () => {
    drawer.showModal();
    menu.setAttribute("aria-expanded", "true");
  };
  drawer.onclose = () => menu.setAttribute("aria-expanded", "false");
  all("a", drawer).forEach((a) => (a.onclick = () => drawer.close()));
  // The home intake code already handles these events there.
  if (!one("#consultForm")) {
    document.addEventListener("click", (e) => {
      const a = e.target.closest("a");
      if (!a) return;
      const event =
        a.protocol === "tel:"
          ? "tel_click"
          : a.hostname === "open.kakao.com"
            ? "kakao_click"
            : null;
      if (event && typeof window.gtag === "function")
        window.gtag("event", event, {});
    });
  } else {
    const overlay = one("#consultOverlay");
    let openedFrom;
    document.addEventListener(
      "click",
      (e) => {
        const trigger = e.target.closest("[data-consult-open]");
        if (trigger) openedFrom = trigger;
      },
      true,
    );
    new MutationObserver(() => {
      const active = overlay.classList.contains("active");
      for (const el of all(
        "body > header,body > main,body > footer,.invitation,.dock,.totop,.skip-link",
      ))
        el.inert = active;
      if (!active) openedFrom?.focus({ preventScroll: true });
    }).observe(overlay, { attributes: true, attributeFilter: ["class"] });
    const quick = location.hash === "#quick-consult";
    if (quick || location.hash === "#consult") {
      history.replaceState(
        history.state,
        "",
        location.pathname + location.search + "#contact",
      );
      one(quick ? ".dock-submit" : ".invitation [data-consult-open]").click();
    }
  }
  const prose = one(".prose");
  if (prose) {
    let change = 0;
    const small = one("[data-act=small]"),
      large = one("[data-act=large]");
    function resize(step) {
      change = Math.max(-1, Math.min(3, change + step));
      document.documentElement.style.setProperty("--shift", change * 2 + "px");
      small.disabled = change === -1;
      large.disabled = change === 3;
    }
    small.onclick = () => resize(-1);
    large.onclick = () => resize(1);
    for (const img of all("img", prose)) {
      if (img.closest("a")) continue;
      img.tabIndex = 0;
      img.setAttribute("role", "button");
      img.setAttribute("aria-label", (img.alt || "자료") + " 확대");
      img.onclick = () => {
        const full = new Image();
        full.src = img.src;
        full.alt = img.alt;
        full.onclick = () => full.classList.toggle("zoom");
        one("div", viewer).replaceChildren(full);
        viewer.showModal();
      };
      img.onkeydown = (e) => {
        if (["Enter", " "].includes(e.key)) {
          e.preventDefault();
          img.click();
        }
      };
    }
  }
  const toc = one(".toc"),
    links = all("[data-jump]");
  if (toc) {
    const trigger = one("[data-act=toc]"),
      mobile = matchMedia("(max-width:980px)");
    function expand(on) {
      toc.classList.toggle("open", on);
      trigger.setAttribute("aria-expanded", String(on || !mobile.matches));
      trigger.tabIndex = mobile.matches ? 0 : -1;
    }
    trigger.onclick = () => expand(!toc.classList.contains("open"));
    links.forEach((link) => (link.onclick = () => expand(false)));
    mobile.addEventListener("change", () => expand(false));
    expand(false);
  }
  const progress = one("progress"),
    up = one(".totop");
  let pending = false;
  function position() {
    pending = false;
    up.hidden = scrollY < 750;
    if (!prose) return;
    const r = prose.getBoundingClientRect();
    progress.value = Math.min(
      1,
      Math.max(0, (innerHeight - r.top) / Math.max(1, r.height)),
    );
    progress.hidden = scrollY < 150 || r.bottom < 0;
    let current;
    for (const a of links) {
      const el = document.getElementById(a.dataset.jump);
      if (el && el.getBoundingClientRect().top < innerHeight * 0.36)
        current = a;
    }
    for (const a of links) {
      if (a === current) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
  }
  addEventListener(
    "scroll",
    () => {
      if (!pending) requestAnimationFrame(position);
      pending = true;
    },
    { passive: true },
  );
  position();

  const list = one(".listing");
  if (!list) return;
  const input = one("input[type=search]", list),
    tabs = all("[data-filter]", list),
    pager = one(".pager", list),
    total = one(".total", list);
  const entries = all(".entry", list),
    filterBy = list.dataset.kind === "find" ? "kind" : "topic";
  const norm = (s) =>
    s
      .normalize("NFC")
      .toLowerCase()
      .replace(/[\s·.,?!#()[\]\-_]/g, "");
  const text = entries.map((a) => norm(a.innerText + " " + a.dataset.tags));
  let full,
    loading,
    failed = false;
  let page = 1,
    filter = "all",
    limit = 10;
  function display(save = false) {
    const q = norm(input.value);
    if (q && !full && !loading && !failed) {
      loading = fetch("orbit-search.json")
        .then((r) => {
          if (!r.ok) throw Error("search");
          return r.json();
        })
        .then((data) => {
          full = entries.map((a) => norm(data[a.dataset.item] || ""));
        })
        .catch(() => {
          failed = true;
        })
        .finally(() => {
          loading = null;
          display();
        });
    }
    const matching = entries.filter(
      (a, i) =>
        (filter === "all" || a.dataset[filterBy].split(" ").includes(filter)) &&
        (!q || text[i].includes(q) || full?.[i].includes(q)),
    );
    const pages = Math.max(1, Math.ceil(matching.length / limit));
    if (!loading) page = Math.min(pages, page);
    const visible = new Set(matching.slice((page - 1) * limit, page * limit));
    entries.forEach((a) => (a.hidden = !visible.has(a)));
    for (const btn of tabs)
      btn.setAttribute("aria-pressed", String(btn.dataset.filter === filter));
    total.hidden = !q && filter === "all";
    total.textContent =
      (loading && q
        ? "본문 검색 중…"
        : matching.length
          ? "검색 결과 " + matching.length + "편"
          : "일치하는 글이 없습니다.") +
      (q && failed ? " 제목과 요약에서 검색했습니다." : "");
    if (!total.hidden) {
      const reset = document.createElement("button");
      reset.textContent = "초기화";
      reset.onclick = () => {
        filter = "all";
        input.value = "";
        page = 1;
        display(true);
        input.focus();
      };
      total.append(reset);
    }
    pager.replaceChildren();
    pager.hidden = pages < 2;
    for (let i = 1; i <= pages; i++) {
      const b = document.createElement("button");
      b.textContent = i;
      b.setAttribute("aria-label", i + "쪽");
      if (i === page) b.setAttribute("aria-current", "page");
      b.onclick = () => {
        page = i;
        display(true);
        list.scrollIntoView();
        one(".entry:not([hidden])", list)?.focus({ preventScroll: true });
      };
      pager.append(b);
    }
    if (save) {
      // Keep search terms out of the URL and analytics.
      history.replaceState(
        { orbit: { term: input.value, filter, page } },
        "",
        location.pathname + location.search,
      );
    }
  }
  function restore() {
    const dest = entries.findIndex((el) => "#" + el.id === location.hash);
    const state = history.state?.orbit;
    if (dest >= 0) {
      page = 1 + Math.floor(dest / limit);
      input.value = "";
      filter = "all";
    } else if (state) {
      page = state.page;
      input.value = state.term;
      filter = state.filter;
    }
    display();
    if (dest >= 0) entries[dest].scrollIntoView();
  }
  for (const b of tabs)
    b.onclick = () => {
      page = 1;
      filter = b.dataset.filter;
      display(true);
    };
  input.oninput = () => {
    page = 1;
    display(true);
  };
  input.onkeydown = (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      input.blur();
      list.scrollIntoView();
    }
  };
  one("[data-act=search]", list).onclick = () => {
    if (!input.value) input.focus();
    else {
      display(true);
      list.scrollIntoView();
    }
  };
  addEventListener("hashchange", restore);
  restore();
})();
