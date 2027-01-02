// Page layout behaviour. Runs after the shared search and copy script in theme.py.

const desktopQuery = window.matchMedia('(min-width: 1024px)');
const layoutRoot = document.documentElement;
const syncSidebarButtons = () => {
  const expanded = desktopQuery.matches
    ? !layoutRoot.classList.contains('sidebar-collapsed')
    : layoutRoot.classList.contains('sidebar-open');
  document.querySelectorAll('button[data-sidebar-toggle]').forEach((button) => {
    button.setAttribute('aria-expanded', String(expanded));
  });
};
document.querySelectorAll('[data-sidebar-toggle]').forEach((control) => {
  control.addEventListener('click', () => {
    if (desktopQuery.matches) {
      const collapsed = layoutRoot.classList.toggle('sidebar-collapsed');
      localStorage.setItem('sidebar', collapsed ? 'collapsed' : 'open');
    } else {
      layoutRoot.classList.toggle('sidebar-open');
    }
    syncSidebarButtons();
  });
});
desktopQuery.addEventListener('change', () => {
  layoutRoot.classList.remove('sidebar-open');
  syncSidebarButtons();
});
syncSidebarButtons();
const sidebarNav = document.querySelector('.docs-sidebar-nav');

// Browsers without speculation rules get the same fetch-on-hover from a prefetch link.
if (document.querySelector('script[type="speculationrules"]') && !HTMLScriptElement.supports?.('speculationrules')) {
  const requested = new Set([window.location.pathname]);
  document.addEventListener('pointerover', (event) => {
    const link = event.target.closest?.('a[href]');
    if (!link || link.origin !== window.location.origin || !link.pathname.endsWith('/')) return;
    if (requested.has(link.pathname) || navigator.connection?.saveData) return;
    requested.add(link.pathname);
    const hint = document.createElement('link');
    hint.rel = 'prefetch';
    hint.href = link.pathname;
    document.head.append(hint);
  });
}

if (sidebarNav) {
  const highlight = document.createElement('div');
  highlight.className = 'docs-nav-highlight';
  highlight.setAttribute('aria-hidden', 'true');
  sidebarNav.append(highlight);
  sidebarNav.addEventListener('pointerover', (event) => {
    if (event.pointerType === 'touch') return;
    const row = event.target.closest('summary') || event.target.closest('.docs-nav-link');
    if (!row) return;
    const rowRect = row.getBoundingClientRect();
    const navRect = sidebarNav.getBoundingClientRect();
    // Entering the list: appear in place instead of gliding from the last spot.
    const entering = highlight.dataset.visible !== 'true';
    if (entering) highlight.style.transition = 'none';
    highlight.style.width = `${rowRect.width}px`;
    highlight.style.height = `${rowRect.height}px`;
    highlight.style.translate = `${rowRect.left - navRect.left}px ${rowRect.top - navRect.top + sidebarNav.scrollTop}px`;
    if (entering) {
      highlight.getBoundingClientRect();
      highlight.style.transition = '';
    }
    highlight.dataset.visible = 'true';
  });
  sidebarNav.addEventListener('pointerleave', () => { highlight.dataset.visible = 'false'; });
}

const searchDialog = document.querySelector('[data-search-dialog]');
searchDialog.addEventListener('click', (event) => {
  if (event.target === searchDialog) searchDialog.close();
});
searchDialog.addEventListener('close', () => {
  searchInput.value = '';
  searchResults.innerHTML = '';
  searchResults.classList.remove('visible');
});
searchInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter') searchResults.querySelector('a')?.click();
});
if (!/Mac|iPhone|iPad/.test(navigator.platform)) {
  document.querySelectorAll('[data-mod-key]').forEach((key) => { key.textContent = 'Ctrl'; });
}

document.querySelectorAll('[data-copy-markdown]').forEach((button) => {
  const label = button.querySelector('span');
  const original = label.textContent;
  button.addEventListener('click', async () => {
    try {
      // Passing a promise keeps the click's clipboard permission in Safari.
      const markdown = fetch(button.dataset.copyMarkdown).then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.text();
      }).then((text) => new Blob([text], { type: 'text/plain' }));
      await navigator.clipboard.write([new ClipboardItem({ 'text/plain': markdown })]);
      label.textContent = 'Copied';
    } catch (_error) {
      label.textContent = 'Copy failed';
    }
    window.setTimeout(() => { label.textContent = original; }, 1500);
  });
});
document.addEventListener('click', (event) => {
  document.querySelectorAll('.docs-menu[open]').forEach((menu) => {
    if (!menu.contains(event.target)) menu.open = false;
  });
});
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Escape') return;
  document.querySelectorAll('.docs-menu[open]').forEach((menu) => { menu.open = false; });
  layoutRoot.classList.remove('sidebar-open');
  syncSidebarButtons();
});
document.querySelectorAll('.tabs').forEach((tabs) => {
  // Direct children only: a preview box can contain another set of tabs.
  const triggers = Array.from(tabs.querySelectorAll(':scope > .tabs-list > .tabs-trigger'));
  const panels = Array.from(tabs.querySelectorAll(':scope > .tabs-panel'));
  triggers.forEach((trigger) => {
    trigger.addEventListener('click', () => {
      const target = trigger.dataset.tabTarget;
      triggers.forEach((item) => item.classList.toggle('active', item === trigger));
      panels.forEach((panel) => {
        const active = panel.id === target;
        panel.classList.toggle('active', active);
        panel.hidden = !active;
      });
    });
  });
});
const topNavGroups = Array.from(document.querySelectorAll('.top-nav-group'));
const closeTopNavGroups = () => {
  topNavGroups.forEach((group) => {
    group.dataset.open = 'false';
    group.querySelector('[data-top-nav-trigger]')?.setAttribute('aria-expanded', 'false');
  });
};
topNavGroups.forEach((group) => {
  const trigger = group.querySelector('[data-top-nav-trigger]');
  trigger?.addEventListener('click', (event) => {
    event.stopPropagation();
    const willOpen = group.dataset.open !== 'true';
    closeTopNavGroups();
    group.dataset.open = String(willOpen);
    trigger.setAttribute('aria-expanded', String(willOpen));
  });
});
document.addEventListener('click', closeTopNavGroups);
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') closeTopNavGroups();
});
document.querySelectorAll('[data-heading-anchor]').forEach((button) => {
  button.addEventListener('click', async (event) => {
    event.preventDefault();
    event.stopPropagation();
    const sectionId = button.dataset.headingAnchor;
    if (!sectionId) return;
    const url = `${window.location.origin}${window.location.pathname}#${sectionId}`;
    try {
      await navigator.clipboard.writeText(url);
      button.dataset.copied = 'true';
      button.setAttribute('aria-label', 'Copied section link');
      window.setTimeout(() => {
        delete button.dataset.copied;
        button.setAttribute('aria-label', 'Copy section link');
      }, 1200);
    } catch (_error) {
      window.location.hash = sectionId;
    }
  });
});
const openLinkedDetails = () => {
  let id = window.location.hash.slice(1);
  try { id = decodeURIComponent(id); } catch (_error) {}
  const target = id ? document.getElementById(id) : null;
  if (!target?.closest('article details')) return;
  for (let block = target.closest('details'); block; block = block.parentElement.closest('details')) block.open = true;
  target.scrollIntoView();
};
window.addEventListener('hashchange', openLinkedDetails);
openLinkedDetails();
const tocSnake = document.querySelector('[data-toc-snake]');
if (tocSnake) {
  const indicator = tocSnake.querySelector('.toc-snake-indicator');
  const article = document.querySelector('article');
  const sections = Array.from(tocSnake.querySelectorAll('.staticnest-toc-link'))
    .map((link) => ({ link, heading: document.getElementById(decodeURIComponent(link.hash.slice(1))) }))
    .filter((section) => section.heading);
  let frame = 0;
  // Highlight every section that is on screen, not just the nearest heading.
  const syncToc = () => {
    frame = 0;
    const viewTop = 96;
    const viewBottom = window.innerHeight - 48;
    const tops = sections.map(({ heading }) => heading.getBoundingClientRect().top);
    const articleBottom = article.getBoundingClientRect().bottom;
    const active = sections.filter((_section, index) => (
      tops[index] < viewBottom && (tops[index + 1] ?? articleBottom) > viewTop
    ));
    sections.forEach((section) => { section.link.dataset.active = String(active.includes(section)); });
    const appearing = tocSnake.dataset.visible !== 'true';
    tocSnake.dataset.visible = String(active.length > 0);
    if (!active.length) return;
    const last = active[active.length - 1].link;
    const below = tocSnake.offsetHeight - last.offsetTop - last.offsetHeight;
    // Appear in place instead of gliding in from wherever it was last.
    if (appearing) indicator.style.transition = 'none';
    indicator.style.clipPath = `inset(${active[0].link.offsetTop}px 0px ${below}px round 0.5rem)`;
    if (appearing) {
      indicator.getBoundingClientRect();
      indicator.style.transition = '';
    }
  };
  const requestSync = () => { frame ||= requestAnimationFrame(syncToc); };
  if (sections.length) {
    window.addEventListener('scroll', requestSync, { passive: true });
    window.addEventListener('resize', requestSync, { passive: true });
    // Also covers content that changes height, such as an opened FAQ answer.
    const resized = new ResizeObserver(requestSync);
    resized.observe(article);
    resized.observe(tocSnake);
  }
}

// Selecting text offers a GitHub issue with the quote and a link to it filled in.
const quoteLink = document.querySelector('[data-quote-issue]');
if (quoteLink) {
  const content = document.querySelector('article .typography');
  const issueUrl = quoteLink.href;
  const touch = window.matchMedia('(pointer: coarse)');
  const maxQuote = 600;
  let pointerDown = false;
  let timer = 0;

  const fragment = (value) => encodeURIComponent(value).replaceAll('-', '%2D');
  const pageLink = (text) => {
    const canonical = document.querySelector('link[rel="canonical"]').href.split('#')[0];
    // A text fragment opens the page with the quoted words highlighted.
    const words = text.split(/\s+/);
    const target = words.length > 10 || text.includes('\n')
      ? `${fragment(words.slice(0, 4).join(' '))},${fragment(words.slice(-4).join(' '))}`
      : fragment(text);
    return `${canonical}#:~:text=${target}`;
  };
  const sectionTitle = (range) => {
    const before = Array.from(content.querySelectorAll('h2, h3')).filter((heading) => (
      heading.contains(range.startContainer)
      || heading.compareDocumentPosition(range.startContainer) & Node.DOCUMENT_POSITION_FOLLOWING
    ));
    return before.at(-1)?.textContent.trim();
  };
  // Boxes of the selected words only. A triple click also reaches into the next block.
  const textRects = (range) => {
    const walker = document.createTreeWalker(range.commonAncestorContainer, NodeFilter.SHOW_TEXT);
    const rects = [];
    for (let node = walker.currentNode; node; node = walker.nextNode()) {
      if (node.nodeType !== Node.TEXT_NODE || !range.intersectsNode(node) || !node.data.trim()) continue;
      const part = document.createRange();
      part.selectNodeContents(node);
      if (node === range.startContainer) part.setStart(node, range.startOffset);
      if (node === range.endContainer) part.setEnd(node, range.endOffset);
      rects.push(...Array.from(part.getClientRects()).filter((rect) => rect.width > 1));
    }
    return rects;
  };
  const hide = () => { quoteLink.hidden = true; };

  const show = () => {
    const selection = window.getSelection();
    const text = selection.toString().trim();
    if (pointerDown || selection.isCollapsed || text.length < 3) return hide();
    const range = selection.getRangeAt(0);
    if (!content.contains(range.startContainer) || !content.contains(range.commonAncestorContainer)) return hide();

    const pageTitle = document.querySelector('h1').textContent.trim();
    const section = sectionTitle(range);
    const quote = text.length > maxQuote ? `${text.slice(0, maxQuote).trimEnd()}…` : text;
    const url = new URL(issueUrl);
    url.searchParams.set('title', `Docs: ${section ? `${pageTitle} – ${section}` : pageTitle}`);
    url.searchParams.set('body', [
      quote.split('\n').map((line) => `> ${line}`).join('\n'),
      `[View in the docs](${pageLink(text)})`,
      '**What should change?**\n\n',
    ].join('\n\n'));
    quoteLink.href = url.href;

    quoteLink.hidden = false;
    const lines = textRects(range);
    if (!lines.length) return hide();
    const probe = document.createRange();
    probe.setStart(selection.anchorNode, selection.anchorOffset);
    probe.setEnd(selection.focusNode, selection.focusOffset);
    // Setting an end before the start collapses the range: the reader dragged upwards.
    const backwards = probe.collapsed;
    const multiline = lines.at(-1).top > lines[0].bottom - 4;
    const line = backwards ? lines[0] : lines.at(-1);
    const { offsetWidth: width, offsetHeight: height } = quoteLink;
    const gap = 6;
    const highest = 72;
    const lowest = window.innerHeight - height - 16;
    // Sit beside the end the reader stopped at, without covering the selected text.
    // Phones show their own menu above the selection, so go below it there.
    let top = line.top - height - gap;
    if (touch.matches || (multiline && !backwards) || top < highest) top = line.bottom + gap;
    top = Math.max(highest, Math.min(top, lowest));
    const wanted = backwards ? line.left : Math.max(line.left, line.right - width);
    const left = Math.max(12, Math.min(wanted, document.documentElement.clientWidth - width - 12));
    quoteLink.style.top = `${top + window.scrollY}px`;
    quoteLink.style.left = `${left + window.scrollX}px`;
  };
  const schedule = () => {
    window.clearTimeout(timer);
    if (window.getSelection().isCollapsed) hide();
    else timer = window.setTimeout(show, 200);
  };

  document.addEventListener('selectionchange', schedule);
  document.addEventListener('pointerdown', () => { pointerDown = true; });
  for (const type of ['pointerup', 'pointercancel']) {
    document.addEventListener(type, () => { pointerDown = false; schedule(); });
  }
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape') hide(); });
  // Keep the text selected while the button is being clicked.
  quoteLink.addEventListener('mousedown', (event) => event.preventDefault());
}
