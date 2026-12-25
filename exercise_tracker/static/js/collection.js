(() => {
  const el = id => document.getElementById(id);
  const element = (tag, text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  function missing(image) {
    if (!image.classList?.contains("portrait") || image.hidden) return;
    image.hidden = true;
    const warning = element("small", "Portrait unavailable");
    warning.setAttribute("role", "status");
    image.after(warning);
    console.warn("Missing portrait", image.src);
  }
  document.addEventListener("error", event => missing(event.target), true);
  document.querySelectorAll("img.portrait").forEach(image => {
    if (image.complete && !image.naturalWidth) missing(image);
  });
  if (el("dismiss-award")) {
    el("dismiss-award").onclick = () => {
      el("award").hidden = true;
      document.querySelector(".practice-update a, #open-guide, [name=solved]")?.focus();
    };
  }

  const data = el("guide-data");
  if (!data) return;
  const {initial, groups, count, current, start, characters, milestones, skills} = JSON.parse(data.textContent);
  const {base, url, minds, cards} = data.dataset;
  const pairs = new Map(initial.map(row => [row.level, {creature: row, character: characters[row.level]}]));
  const dialog = el("guide");
  const field = el("field-note");
  const preview = el("level-preview");
  const search = el("find-creature");
  const group = el("biome");
  const state = el("discovered");
  const fmt = n => n.toLocaleString("en-US");
  const status = n => n > count ? "Locked" : n > current.level ? "Previously reached" : "Earned";
  const label = n => status(n) + (n > 900 ? " · Fiction" : "");
  const link = (text, href) => {
    const a = element("a", text);
    a.href = href;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    return a;
  };

  function portrait(row, size, lazy = false) {
    const img = new Image(size, size);
    img.className = "portrait";
    img.alt = row.alt;
    if (lazy) img.loading = "lazy";
    img.src = base + (size > 96 ? row.portrait : row.thumb);
    return img;
  }

  function describe(node, row) {
    const full = node === field;
    const body = element("div", "");
    body.append(element("strong", row.name), element("small", label(row.level)),
                element("p", row.description));
    if (full) {
      const credit = element("details", "");
      credit.append(element("summary", "Field notes & credit"), element("p", row.collection));
      if (row.scientific) {
        credit.append(link(row.scientific + " · GBIF", row.verification),
                      element("p", row.attribution.includes(row.creator) ? row.attribution : row.creator + " · " + row.attribution), link("iNaturalist", row.source), " · ");
      } else {
        credit.append(element("p", row.attribution));
      }
      credit.append(link(row.license, row.rights), element("p", row.changes));
      body.append(credit);
    }
    const photo = portrait(row, full ? 124 : 68);
    if (full) {
      const large = link("", photo.src);
      large.setAttribute("aria-label", "Open full portrait of " + row.name);
      large.append(photo);
      node.replaceChildren(large, body);
    } else {
      node.prepend(photo, body);
    }
  }

  const rarity = el("rarity"), category = el("category");
  const tabs = document.querySelectorAll("[data-tab]");
  const details = new Map(), lists = new Map();
  const next = milestones.find(([n]) => n > count);
  let selected, select, interval, page, isMind = false;
  try { isMind = localStorage.getItem("tracker-collection") === "characters"; } catch {}
  const kind = () => isMind ? "characters" : "creatures";
  const badge = row => {
    const tag = element("span", row.rarity);
    tag.className = "rarity " + row.rarity;
    return tag;
  };
  const mindStatus = n => n ? status(n) : "Prologue · Always available";
  function artwork(row, size) {
    if (!row.art) return element("small", "Portrait unavailable");
    const img = new Image(size, size);
    img.className = "portrait";
    img.alt = row.art.alt;
    img.src = minds + (size > 96 ? row.art.portrait : row.art.thumb);
    return img;
  }
  function describeMind(row) {
    const header = element("div", "");
    header.className = "mind-header";
    const block = element("div", "");
    block.append(element("strong", row.name), element("small", mindStatus(row.level)), badge(row),
      element("p", row.epithet), element("small", row.source + " · " + row.ability));
    if (row.companion) block.append(element("small", "Paired with " + row.companion));
    header.append(artwork(row, 116), block);
    const more = element("details", "");
    more.append(element("summary", "Profile, skills & optional puzzle"),
      element("p", row.profile), element("strong", row.level ? "Why level " + fmt(row.level) + "?" : "Why the prologue?"),
      element("p", row.placement), element("strong", "Skills · editorial ratings"));
    row.scores.forEach((value, i) => {
      const line = element("label", skills[i]);
      const bar = element("meter", "");
      bar.max = 100;
      bar.value = value;
      line.className = "skill";
      line.append(bar, String(value));
      more.append(line);
    });
    more.append(element("strong", "Optional puzzle · no XP"), element("p", row.challenge));
    const upcoming = milestones.filter(([n]) => n > Math.max(row.level, count)).slice(0, 3);
    if (upcoming.length) more.append(element("strong", "Upcoming milestones"));
    for (const [n, name] of upcoming) {
      const jump = element("button", "L" + fmt(n) + " · " + name);
      jump.type = "button";
      jump.className = "link milestone";
      jump.onclick = () => select(n);
      more.append(jump);
    }
    const credits = element("details", "");
    const isIndex = row.reference.includes("/wiki/List_of_");
    const referenceLabel = isIndex ? "Series index" : "Reference";
    credits.append(element("summary", "Sources & portrait credit"), element("p", row.continuity),
      row.reference.startsWith("https://") ? link(referenceLabel + " · " + row.name, row.reference) :
      element("p", row.reference === row.continuity ? "" : row.reference));
    if (row.art) {
      const a = row.art;
      if (a.notice) credits.append(element("p", a.notice));
      credits.append(element("p", a.creator + " · " + a.license + " · " + a.changes),
        a.source.startsWith("https://") ? link("Image source", a.source) : element("p", a.source));
    } else credits.append(element("p", "No cleared portrait in this edition."));
    if (row.level === 1000 && current.level === 1000) block.append(element("strong", "Both collections complete!"));
    const summary = element("p", row.preview);
    more.ontoggle = () => { summary.hidden = more.open; };
    field.replaceChildren(header, summary, more, credits);
  }

  // Ignore responses to older pointer positions or tab selections.
  const timers = new Map();
  function show(node, n) {
    clearTimeout(timers.get(node));
    const mind = node === field && isMind;
    const cache = mind ? details : pairs;
    function render() {
      if (mind) return describeMind(cache.get(n));
      const {creature, character} = cache.get(n);
      describe(node, creature);
      if (node === preview) {
        const line = element("div", "");
        line.className = "mind-preview";
        if (character.art) line.append(artwork(character, 36));
        line.append(element("strong", character.name), badge(character));
        node.append(line);
      } else {
        node.lastChild.children[1].after(element("small", "Paired with " + character.name));
      }
    }
    if (node === field) field.classList.toggle("locked", n > count);
    node.dataset.request = (mind ? "mind" : "pair") + n;
    const key = node.dataset.request;
    if (node === field) field.classList.toggle("mind-detail", mind);
    if (cache.has(n)) return render();
    if (node === field) node.textContent = "Loading…";
    timers.set(node, setTimeout(async () => {
      if (node.hidden) return;
      try {
        const result = await fetch(mind ? cards + "/" + n : url + "/" + n + "?pair=1");
        if (!result.ok) throw Error(result.status);
        cache.set(n, await result.json());
        if (node.dataset.request === key && !node.hidden) render();
      } catch {
        if (node.dataset.request === key) node.textContent = "Details unavailable. Select the level again to retry.";
      }
    }, 65));
  }

  const size = 20;
  const normalize = s => s.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]/g, "");
  function paint() {
    const catalog = lists.get(kind());
    if (!catalog) return;
    const query = normalize(search.value.trim().replace(/^level\s*/i, ""));
    // Exact identities take priority over matches in a series title, e.g. Spider-Man.
    const exact = row => [row.name, ...row.aliases].some(v => normalize(v) === query);
    const byIdentity = isMind && query && !/^\d+$/.test(query) && catalog.some(exact);
    const found = catalog.filter(row => {
      const {level, name} = row;
      if (interval && (level < interval[0] || level > interval[1])) return false;
      if (state.value && (level <= count) !== (state.value === "earned")) return false;
      if (isMind) {
        if (rarity.value && row.rarity !== rarity.value || category.value && row.category !== category.value) return false;
      } else if (group.value && Math.floor((level-1)/100) !== +group.value) return false;
      if (!query) return true;
      if (/^\d+$/.test(query)) return Number(query) === level;
      if (byIdentity) return exact(row);
      return [name, ...(isMind ? [...row.aliases, row.source, row.continuity] : [])].some(v => normalize(v).includes(query));
    });
    const grid = el("gallery");
    grid.replaceChildren();
    const offset = page*size;
    el("older").disabled = page === 0;
    el("newer").disabled = offset+size >= found.length;
    el("matches").textContent = found.length ?
      (offset+1) + "–" + Math.min(offset+size, found.length) + " of " + fmt(found.length) : "No matches";
    let prior;
    for (const row of found.slice(offset, offset+size)) {
      const section = Math.floor((row.level-1)/100);
      if (!isMind && prior !== section) grid.append(element("h3", groups[section]));
      prior = section;
      const button = element("button", "");
      button.type = "button";
      button.classList.toggle("locked", row.level > count);
      if (!isMind) button.append(portrait(row, 84, true));
      else if (row.art) button.append(artwork(row, 84));
      button.append(element("strong", row.name),
        element("small", "L" + fmt(row.level) + " · " + (isMind ? mindStatus(row.level) : label(row.level))));
      if (isMind) button.append(element("small", row.source), badge(row));
      button.onclick = () => select(row.level);
      grid.append(button);
    }
  }

  async function load() {
    const tab = kind();
    state.value = interval ? "earned" : "";
    group.value = interval || isMind ? "" : String((start-1)/100);
    page = interval ? 0 : Math.floor((isMind ? current.level : current.level-start)/size);
    search.value = category.value = rarity.value = "";
    el("gallery").replaceChildren();
    el("matches").textContent = "Loading…";
    el("older").disabled = el("newer").disabled = true;
    try {
      if (!lists.has(tab)) {
        const response = await fetch(isMind ? cards : url);
        if (!response.ok) throw Error(response.status);
        lists.set(tab, await response.json());
      }
      if (tab === kind()) paint();
    } catch {
      if (tab === kind()) el("matches").textContent = "Collection unavailable. Reopen to retry.";
    }
  }
  function sync() {
    for (const button of tabs) button.setAttribute("aria-pressed", button.dataset.tab === kind());
    for (const id of ["rarity-filter","category-filter","rank-note"]) el(id).hidden = !isMind;
    for (const id of ["group-filter","group-note"]) el(id).hidden = isMind;
    el("next-major").hidden = !isMind || !next;
    dialog.classList.toggle("characters", isMind);
  }
  sync();
  for (const button of tabs) button.onclick = () => {
    if (button.dataset.tab === kind()) return;
    isMind = !isMind;
    try { localStorage.setItem("tracker-collection", kind()); } catch {}
    sync();
    selectLevel(selected || (isMind ? 0 : current.level));
    if (dialog.open) load();
  };
  let selectLevel;
  function open(filter) {
    interval = filter;
    dialog.showModal();
    load();
  }
  el("open-guide").onclick = () => open();
  el("close-guide").onclick = () => dialog.close();
  el("older").onclick = () => { page--; paint(); };
  el("newer").onclick = () => { page++; paint(); };
  if (next) el("next-major").onclick = () => select(next[0]);
  for (const control of [search, group, state, category, rarity]) {
    control.oninput = () => {
      if (control === search) group.value = "";
      page = 0;
      interval = null;
      paint();
    };
  }
  window.fieldGuide = {
    show(n) {
      selected = n;
      show(field, n);
    },
    preview: n => show(preview, n),
    connect(inspect) {
      selectLevel = n => {
        if (n) return inspect(n);
        inspect(current.level);
        el("level-title").textContent = "Level 0 · Prologue";
        el("threshold").textContent = "Always available";
        el("counted").hidden = true;
        window.fieldGuide.show(0);
      };
      select = n => {
        if (dialog.open) dialog.close();
        selectLevel(n);
        field.tabIndex = -1;
        field.focus({preventScroll:true});
        field.scrollIntoView({block:"nearest"});
      };
      document.querySelectorAll("[data-inspect]").forEach(button => {
        button.onclick = () => select(+button.dataset.inspect);
      });
      const params = new URLSearchParams(location.search);
      const first = +params.get("discoveries"), last = +params.get("through");
      if (Number.isInteger(first) && Number.isInteger(last) && first >= 1 && first <= last && last <= count) open([first, last]);
    },
  };
})();
