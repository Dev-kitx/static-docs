from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
import hashlib
from importlib import resources
import json
import re
from html import escape

from pygments.formatters import HtmlFormatter

from staticnest.icons import expand_icons, render_icon


THEME_ALIASES = {
    "staticnest": "static-docs",
    "static-docs": "static-docs",
}


THEME_PRESETS = {
    "static-docs": {
        "accent": "#2563eb",
        "bg": "#ffffff",
        "surface": "#ffffff",
        "surface_alt": "#fafafa",
        "border": "#e5e7eb",
        "text": "#111827",
        "muted": "#6b7280",
        "muted_soft": "#9ca3af",
        "active_bg": "#eff6ff",
        "active_text": "#2563eb",
        "code_bg": "#f8fafc",
        "quote_bg": "#ecfdf5",
        "quote_border": "#22c55e",
    },
}


BASE_CSS = r"""
:root {
  --accent: {{ accent }};
  --bg: {{ bg }};
  --surface: {{ surface }};
  --surface-alt: {{ surface_alt }};
  --border: {{ border }};
  --text: {{ text }};
  --muted: {{ muted }};
  --muted-soft: {{ muted_soft }};
  --active-bg: {{ active_bg }};
  --active-text: {{ active_text }};
  --code-bg: {{ code_bg }};
  --quote-bg: {{ quote_bg }};
  --quote-border: {{ quote_border }};
  --topbar-height: 60px;
  --sidebar-width: 300px;
  --toc-width: 280px;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: "Inter", "Segoe UI", sans-serif;
  background: var(--bg);
  color: var(--text);
}

a {
  color: inherit;
  text-decoration: none;
}

code, pre {
  font-family: "IBM Plex Mono", "SFMono-Regular", monospace;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 40;
  display: grid;
  grid-template-columns: auto 1fr;
  align-items: center;
  gap: 1.15rem;
  height: var(--topbar-height);
  padding: 0 1.25rem;
  background: rgba(255, 255, 255, 0.9);
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(8px);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 0.65rem;
  font-size: 0.86rem;
  font-weight: 700;
}

.brand-label {
  display: inline-block;
  font-size: 1rem;
  background: linear-gradient(120deg, var(--accent) 0%, color-mix(in srgb, var(--accent) 60%, white) 50%, var(--accent) 100%);
  background-size: 200% auto;
  background-position: right center;
  color: transparent;
  -webkit-background-clip: text;
  background-clip: text;
  transition: background-position 0.5s ease-in-out;
}

.brand:hover .brand-label {
  background-position: left center;
}

.brand-mark {
  width: 1.1rem;
  height: 1.1rem;
  border-radius: 0.3rem;
  border: 2px solid var(--text);
  transform: rotate(45deg);
}

.top-nav {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 1.1rem;
  min-width: 0;
}

.top-nav-link {
  color: var(--muted);
  font-size: 0.88rem;
  font-weight: 500;
}

.top-nav-link.active {
  color: var(--text);
  font-weight: 600;
}

.top-nav-group {
  position: relative;
}

.top-nav-group summary {
  list-style: none;
  cursor: pointer;
}

.top-nav-group summary::-webkit-details-marker {
  display: none;
}

.top-nav-menu {
  position: absolute;
  top: calc(100% + 0.55rem);
  left: 0;
  min-width: 12rem;
  padding: 0.4rem;
  border: 1px solid var(--border);
  border-radius: 0.8rem;
  background: var(--surface);
  box-shadow: 0 10px 32px rgba(17, 24, 39, 0.08);
}

.top-nav-menu-link {
  display: block;
  padding: 0.55rem 0.7rem;
  border-radius: 0.55rem;
  color: var(--muted);
  font-size: 0.86rem;
}

.top-nav-menu-link:hover {
  background: var(--surface-alt);
  color: var(--text);
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  justify-content: flex-end;
  min-width: 0;
}

.search-shell {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  min-width: 280px;
  padding: 0.42rem 0.68rem;
  border: 1px solid var(--border);
  border-radius: 0.65rem;
  background: var(--surface-alt);
}

.search-shell input {
  width: 100%;
  border: 0;
  outline: 0;
  background: transparent;
  font: inherit;
  color: var(--text);
  font-size: 0.9rem;
}

.search-kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.7rem;
  height: 1.35rem;
  padding: 0 0.3rem;
  border: 1px solid var(--border);
  border-radius: 0.45rem;
  color: var(--muted);
  font-size: 0.72rem;
}

.icon-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2rem;
  height: 2rem;
  border: 1px solid var(--border);
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.86rem;
  overflow: hidden;
}

.icon-link-image {
  width: 1.05rem;
  height: 1.05rem;
  object-fit: contain;
}

.layout {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr) var(--toc-width);
  min-height: calc(100vh - var(--topbar-height));
}

.sidebar {
  position: sticky;
  top: var(--topbar-height);
  height: calc(100vh - var(--topbar-height));
  overflow: auto;
  padding: 1rem 0.9rem 1.75rem 1.35rem;
  border-right: 1px solid var(--border);
  background: var(--surface);
}

.sidebar-title {
  margin: 0 0 0.8rem;
  color: var(--muted-soft);
  font-size: 0.76rem;
  font-weight: 600;
}

.nav-tree,
.toc-list {
  display: grid;
  gap: 0.15rem;
}

.nav-group-label {
  margin-top: 0.9rem;
  margin-bottom: 0.35rem;
  color: #374151;
  font-size: 0.9rem;
  font-weight: 600;
}

.nav-children {
  display: grid;
  gap: 0.15rem;
}

.nav-depth-1 { margin-left: 0.4rem; }
.nav-depth-2 { margin-left: 1rem; }

.nav-link {
  display: block;
  padding: 0.52rem 0.72rem;
  border-radius: 0.55rem;
  color: #4b5563;
  font-size: 0.9rem;
}

.nav-link:hover {
  background: #f9fafb;
}

.nav-link.active {
  background: var(--active-bg);
  color: var(--active-text);
  font-weight: 600;
}

.content-shell {
  padding: 1.4rem 2.35rem 3.5rem;
}

.breadcrumbs {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  margin-bottom: 0.85rem;
  color: var(--muted);
  font-size: 0.84rem;
}

.breadcrumb-sep {
  color: var(--muted-soft);
}

.article-toolbar {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 0.75rem;
}

.copy-link {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.55rem 0.8rem;
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  background: var(--surface);
  color: #374151;
  font: inherit;
  cursor: pointer;
  font-size: 0.88rem;
}

.article-shell h1 {
  margin: 0 0 1.25rem;
  font-size: clamp(1.75rem, 3.15vw, 2.55rem);
  line-height: 1.05;
  letter-spacing: -0.05em;
}

.article-shell h2 {
  margin-top: 2.5rem;
  margin-bottom: 0.85rem;
  padding-bottom: 0.6rem;
  border-bottom: 1px solid var(--border);
  font-size: 1.18rem;
  letter-spacing: -0.03em;
}

.article-shell h3 {
  margin-top: 1.7rem;
  margin-bottom: 0.65rem;
  font-size: 0.98rem;
}

.article-shell p,
.article-shell li,
.article-shell blockquote {
  color: #374151;
  font-size: 0.96rem;
  line-height: 1.8;
}

.article-shell ul,
.article-shell ol {
  padding-left: 1.5rem;
}

.article-shell pre {
  overflow: auto;
  margin: 0;
  padding: 1rem 1.1rem;
  border-top: 1px solid var(--border);
  background: var(--code-bg);
}

.article-shell code {
  padding: 0.16rem 0.35rem;
  border-radius: 0.35rem;
  background: #f3f4f6;
  font-size: 0.92em;
}

.article-shell pre code {
  padding: 0;
  background: transparent;
  color: #1f2937;
}

.code-block {
  margin: 1.25rem 0;
  border: 1px solid var(--border);
  border-radius: 0.85rem;
  overflow: hidden;
  background: var(--code-bg);
}

.code-block-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.7rem 0.95rem;
  background: var(--surface);
}

.code-block-language {
  color: var(--muted);
  font-size: 0.82rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.code-copy-button {
  border: 1px solid var(--border);
  border-radius: 0.55rem;
  background: var(--surface);
  color: #374151;
  padding: 0.4rem 0.65rem;
  font: inherit;
  font-size: 0.85rem;
  cursor: pointer;
}


.article-shell blockquote {
  margin: 1.5rem 0;
  padding: 1rem 1.2rem;
  border: 1px solid var(--quote-border);
  border-radius: 0.9rem;
  background: var(--quote-bg);
}

.pager {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
  margin-top: 2.5rem;
  padding-top: 1.5rem;
  border-top: 1px solid var(--border);
}

.pager-link {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 1rem 1.1rem;
  border: 1px solid var(--border);
  border-radius: 0.85rem;
  background: var(--surface);
}

.pager-link.next {
  text-align: right;
}

.pager-label {
  color: var(--muted);
  font-size: 0.82rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.toc {
  position: sticky;
  top: var(--topbar-height);
  height: calc(100vh - var(--topbar-height));
  overflow: auto;
  padding: 1.7rem 1.35rem 1.8rem 1.1rem;
  border-left: 1px solid var(--border);
  background: var(--surface);
}

.toc-title {
  margin: 0 0 1rem;
  font-size: 0.84rem;
  font-weight: 700;
}

.toc-link {
  display: block;
  padding: 0.26rem 0.5rem;
  border-left: 2px solid transparent;
  color: var(--muted);
  font-size: 0.88rem;
}

.toc-link.active {
  border-left-color: var(--active-text);
  color: var(--active-text);
  font-weight: 600;
}

.toc-level-3 {
  margin-left: 0.85rem;
}

.toc-meta {
  margin-top: 2rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border);
}

.toc-meta a {
  display: block;
  margin-top: 0.6rem;
  color: var(--muted);
  font-size: 0.86rem;
}

.search-wrapper {
  position: relative;
}

.search-results {
  display: none;
  position: absolute;
  top: calc(100% + 0.4rem);
  left: 0;
  right: 0;
  z-index: 50;
  max-height: 400px;
  overflow-y: auto;
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  background: var(--surface);
  box-shadow: 0 10px 32px rgba(17, 24, 39, 0.12);
}

.search-results.visible {
  display: block;
}

.search-result {
  display: block;
  padding: 0.85rem 0.95rem;
}

.search-result + .search-result {
  border-top: 1px solid var(--border);
}

.search-result-title {
  display: block;
  font-weight: 600;
}

.search-result-copy {
  display: block;
  margin-top: 0.22rem;
  color: var(--muted);
  font-size: 0.92rem;
  line-height: 1.55;
}

.menu-toggle {
  display: none;
}

.not-found-shell {
  display: grid;
  gap: 0.9rem;
  max-width: 34rem;
  padding: 4rem 0 2rem;
}

.not-found-eyebrow {
  margin: 0;
  color: var(--accent);
  font-size: 0.86rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.not-found-shell h1 {
  margin: 0;
  font-size: clamp(2rem, 3vw, 2.75rem);
}

.not-found-shell p:last-of-type {
  margin: 0;
  color: var(--muted);
  font-size: 1rem;
}

.not-found-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 0.4rem;
}

.not-found-search {
  position: relative;
  display: grid;
  gap: 0.5rem;
  margin-top: 0.4rem;
}

.not-found-search input {
  width: 100%;
  border: 1px solid var(--border);
  border-radius: 0.85rem;
  background: var(--surface);
  color: var(--text);
  padding: 0.8rem 0.9rem;
  font: inherit;
}

.not-found-search-results {
  display: grid;
  gap: 0.25rem;
}

.not-found-empty {
  color: var(--muted);
  font-size: 0.9rem;
}

.not-found-link {
  display: inline-flex;
  align-items: center;
  padding: 0.7rem 0.95rem;
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  color: var(--text);
  font-size: 0.92rem;
  font-weight: 600;
}

.not-found-link.primary {
  border-color: var(--accent);
  background: var(--accent);
  color: #ffffff;
}

@media (max-width: 1200px) {
  .layout {
    grid-template-columns: 280px minmax(0, 1fr);
  }

  .toc {
    display: none;
  }
}

@media (max-width: 920px) {
  .topbar {
    grid-template-columns: auto 1fr;
    gap: 0.8rem;
    padding: 0 1rem;
  }

  .search-shell {
    min-width: 0;
  }

  .layout {
    grid-template-columns: minmax(0, 1fr);
  }

  .sidebar {
    position: fixed;
    left: 0;
    top: var(--topbar-height);
    z-index: 30;
    width: min(320px, 90vw);
    transform: translateX(-101%);
    transition: transform 180ms ease;
  }

  .sidebar.open {
    transform: translateX(0);
  }

  .content-shell {
    padding: 1.25rem 1rem 3rem;
  }

  .menu-toggle {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 2.2rem;
    height: 2.2rem;
    border: 1px solid var(--border);
    border-radius: 0.65rem;
    background: var(--surface);
  }
}
"""


BASE_JS = r"""
const searchInput = document.querySelector('[data-search-input]');
const searchResults = document.querySelector('[data-search-results]');
const notFoundSearchInput = document.querySelector('[data-not-found-search]');
const notFoundSearchResults = document.querySelector('[data-not-found-results]');
const sidebar = document.querySelector('[data-sidebar]');
const menuToggle = document.querySelector('[data-menu-toggle]');
const copyButton = document.querySelector('[data-copy-link]');
const tocLinks = [...document.querySelectorAll('.toc-link')];
const sections = tocLinks
  .map((link) => document.querySelector(link.getAttribute('href')))
  .filter(Boolean);

if (menuToggle && sidebar) {
  menuToggle.addEventListener('click', () => {
    sidebar.classList.toggle('open');
  });
}

if (copyButton) {
  copyButton.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(window.location.href);
      copyButton.querySelector('span').textContent = 'Copied';
      window.setTimeout(() => {
        copyButton.querySelector('span').textContent = 'Copy page';
      }, 1200);
    } catch (_error) {
      copyButton.querySelector('span').textContent = 'Copy failed';
    }
  });
}

document.querySelectorAll('[data-code-copy]').forEach((button) => {
  button.addEventListener('click', async () => {
    const block = button.closest('.code-block');
    const code = block ? block.querySelector('code') : null;
    if (!code) return;
    try {
      await navigator.clipboard.writeText(code.textContent || '');
      button.dataset.copied = 'true';
      button.setAttribute('aria-label', 'Copied');
      window.setTimeout(() => {
        delete button.dataset.copied;
        button.setAttribute('aria-label', 'Copy code');
      }, 1200);
    } catch (_error) {
      button.setAttribute('aria-label', 'Copy failed');
    }
  });
});

let pages = [];
const inlineIndex = document.querySelector('#search-index');
if (inlineIndex) {
  try { pages = JSON.parse(inlineIndex.textContent); } catch (_e) {}
}
// Fetched the first time someone reaches for search, then reused.
let searchIndexRequest = null;
const loadSearchIndex = () => {
  searchIndexRequest ??= fetch(`${base_url}assets/search-index.json`, { cache: 'no-cache' })
    .then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    })
    .then((index) => { if (Array.isArray(index)) pages = index; })
    .catch(() => { searchIndexRequest = null; });
  return searchIndexRequest;
};

const searchMatches = (query) => {
  const normalized = query.trim().toLowerCase();
  if (!normalized) return [];
  return pages
    .map((page) => {
      const title = (page.title || '').toLowerCase();
      const summary = (page.summary || '').toLowerCase();
      const excerpt = (page.excerpt || '').toLowerCase();
      const headings = (page.headings || []).join(' ').toLowerCase();
      const content = (page.content || '').toLowerCase();
      let score = 0;
      if (title === normalized) score += 20;
      if (title.includes(normalized)) score += 10;
      if (summary.includes(normalized)) score += 6;
      if (excerpt.includes(normalized)) score += 5;
      if (headings.includes(normalized)) score += 4;
      if (content.includes(normalized)) score += 2;
      if (page.kind === 'heading' && headings.includes(normalized)) score += 8;
      return { ...page, score };
    })
    .filter((page) => page.score > 0)
    .sort((a, b) => b.score - a.score || a.title.localeCompare(b.title))
    .slice(0, 8);
};

const resultHtml = (page) => `
  <a class="search-result" href="${page.url}">
    <span class="search-result-title">${page.title}</span>
    <span class="search-result-copy">${page.excerpt || page.summary || ''}</span>
  </a>
`;

if (searchInput && searchResults) {
  const renderMatches = (matches) => {
    searchResults.innerHTML = matches.map(resultHtml).join('');
    searchResults.classList.toggle('visible', matches.length > 0);
  };

  const focusSearch = () => {
    const dialog = searchInput.closest('dialog');
    if (dialog && !dialog.open) dialog.showModal();
    searchInput.focus();
    searchInput.select();
  };

  document.querySelectorAll('[data-search-open]').forEach((button) => {
    button.addEventListener('pointerenter', loadSearchIndex);
    button.addEventListener('click', focusSearch);
  });
  searchInput.addEventListener('focus', loadSearchIndex);

  searchInput.addEventListener('input', async () => {
    await loadSearchIndex();
    const query = searchInput.value.trim().toLowerCase();
    if (!query) {
      searchResults.classList.remove('visible');
      searchResults.innerHTML = '';
      return;
    }

    renderMatches(searchMatches(query));
  });

  document.addEventListener('keydown', (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      focusSearch();
    }
    if (event.key === '/' && document.activeElement !== searchInput && !['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName || '')) {
      event.preventDefault();
      focusSearch();
    }
  });

  document.addEventListener('click', (event) => {
    if (!searchResults.contains(event.target) && event.target !== searchInput) {
      searchResults.classList.remove('visible');
    }
  });
}

if (notFoundSearchInput && notFoundSearchResults) {
  notFoundSearchInput.addEventListener('input', async () => {
    await loadSearchIndex();
    const matches = searchMatches(notFoundSearchInput.value);
    notFoundSearchResults.innerHTML = matches.length
      ? matches.map(resultHtml).join('')
      : '<p class="not-found-empty">No matches yet.</p>';
  });
}

if (sections.length) {
  function updateActiveToc() {
    const readingLine = 80;
    const atBottom = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 4;

    let active = sections[0].id;
    if (atBottom) {
      // At the bottom of the page: activate the last section
      active = sections[sections.length - 1].id;
    } else {
      // Pick the heading closest to the reading line
      let minDist = Infinity;
      sections.forEach((section) => {
        const dist = Math.abs(section.getBoundingClientRect().top - readingLine);
        if (dist < minDist) {
          minDist = dist;
          active = section.id;
        }
      });
    }

    tocLinks.forEach((link) => {
      link.classList.toggle('active', link.getAttribute('href') === `#${active}`);
    });
  }
  window.addEventListener('scroll', updateActiveToc, { passive: true });
  document.addEventListener('scroll', updateActiveToc, { passive: true });
  window.addEventListener('resize', updateActiveToc, { passive: true });
  requestAnimationFrame(updateActiveToc);
}
"""


LIVE_RELOAD_JS = r"""
(function() {
  const endpoint = "{{ live_reload_path }}";
  let version = null;
  async function check() {
    try {
      const response = await fetch(endpoint, { cache: 'no-store' });
      const payload = await response.json();
      if (version && version !== payload.version) {
        window.location.reload();
        return;
      }
      version = payload.version;
    } catch (_error) {}
  }
  setInterval(check, 1000);
  check();
})();
"""


DEFAULT_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{{ title }}</title>
    <meta name="description" content="{{ description_text }}" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
    <link rel="stylesheet" href="{{ current_url }}assets/site.css" />
    {{ custom_css_tag }}
  </head>
  <body>
    <header class="topbar">
      <div class="topbar-left">
        <button class="menu-toggle" type="button" data-menu-toggle>≡</button>
        <a class="brand" href="{{ current_url }}">
          <span class="brand-mark"></span>
          <span class="brand-label">{{ brand_name }}</span>
        </a>
      </div>
      <div class="topbar-actions">
        <nav class="top-nav">{{ top_nav_html }}</nav>
        <div class="search-wrapper">
          <label class="search-shell">
            <input type="search" placeholder="Search documentation..." data-search-input />
            <span class="search-kbd">K</span>
          </label>
          <div class="search-results" data-search-results></div>
        </div>
        {{ header_action_html }}
      </div>
    </header>
    <main class="layout">
      <aside class="sidebar" data-sidebar>
        <p class="sidebar-title">Documentation</p>
        <nav class="nav-tree">{{ nav_html }}</nav>
      </aside>
      <section class="content-shell">
        <div class="breadcrumbs">{{ breadcrumbs_html }}</div>
        <div class="article-toolbar">
          <button class="copy-link" type="button" data-copy-link><span>Copy page</span></button>
        </div>
        <article class="article-shell">
          {{ page_heading_html }}
          {{ article_html }}
          {{ pager_html }}
        </article>
      </section>
      <aside class="toc">
        <p class="toc-title">On This Page</p>
        <nav class="toc-list">{{ toc_html }}</nav>
        <div class="toc-meta">
          <a href="{{ feedback_url }}">Question? Give us feedback</a>
          <a href="{{ github_url }}">Edit this page on GitHub</a>
        </div>
      </aside>
    </main>
    <script id="search-index" type="application/json">{{ search_json }}</script>
    <script>{{ base_js }}</script>
    {{ custom_js_tag }}
    {{ live_reload_tag }}
  </body>
</html>
"""


NOT_FOUND_ARTICLE_HTML = """
<div class="not-found-shell">
  <p class="not-found-eyebrow">404</p>
  <h1>Page not found</h1>
  <p>The page you requested does not exist or may have moved.</p>
  <label class="not-found-search">
    <span class="sr-only">Search documentation</span>
    <input type="search" placeholder="Search documentation..." data-not-found-search />
    <div class="not-found-search-results" data-not-found-results></div>
  </label>
  <div class="not-found-actions">
    <a class="not-found-link primary" href="{{ current_url }}">Go home</a>
    <a class="not-found-link" href="{{ current_url }}docs/getting-started/">Open getting started</a>
  </div>
</div>
"""


STATICNEST_TEMPLATE = expand_icons("""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <script>const base_url = "{{ current_url }}";</script>
    <script>
      const storageKey = "theme";
      // Follow the reader's system setting until they pick a theme here.
      const systemDark = window.matchMedia("(prefers-color-scheme: dark)");
      const getThemePreference = () => localStorage.getItem(storageKey) || (systemDark.matches ? "dark" : "light");
      systemDark.addEventListener("change", () => applyTheme(getThemePreference()));
      const syncThemeControls = (theme) => {
        document.querySelectorAll("[data-theme-toggle]").forEach((button) => {
          const isDark = theme === "dark";
          button.setAttribute("aria-checked", String(isDark));
          button.setAttribute("title", isDark ? "Switch to light theme" : "Switch to dark theme");
        });
      };
      const applyTheme = (theme) => {
        document.documentElement.classList.toggle("dark", theme === "dark");
        syncThemeControls(theme);
      };
      applyTheme(getThemePreference());
      function onThemeSwitch() {
        const next = document.documentElement.classList.contains("dark") ? "light" : "dark";
        localStorage.setItem(storageKey, next);
        applyTheme(next);
      }
      if (localStorage.getItem("sidebar") === "collapsed") document.documentElement.classList.add("sidebar-collapsed");
      document.addEventListener("DOMContentLoaded", () => applyTheme(getThemePreference()));
    </script>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{{ title }}</title>
    <meta name="description" content="{{ description_text }}" />
    <link rel="canonical" href="{{ canonical_url }}" />
    <meta property="og:type" content="{{ og_type }}" />
    <meta property="og:title" content="{{ title }}" />
    <meta property="og:description" content="{{ description_text }}" />
    <meta property="og:url" content="{{ canonical_url }}" />
    <meta property="og:site_name" content="{{ brand_name }}" />
    <meta name="twitter:card" content="summary" />
    <meta name="twitter:title" content="{{ title }}" />
    <meta name="twitter:description" content="{{ description_text }}" />
    <link href="{{ current_url }}assets/img/favicon.ico" rel="icon" />
    <link href="{{ current_url }}assets/css/base.css?v={{ asset_version }}" rel="stylesheet" />
    <link href="{{ current_url }}assets/css/geist.css?v={{ asset_version }}" rel="stylesheet" />
    <link href="{{ current_url }}assets/css/theme.css?v={{ asset_version }}" rel="stylesheet" />
    <style>:root { --theme-accent: {{ theme_accent }}; }</style>
    <script src="{{ current_url }}assets/docs.js?v={{ asset_version }}" defer></script>
    {{ prefetch_tag }}
  </head>
  <body class="font-sans antialiased">
    <a class="skip-link" href="#content">Skip to content</a>
    <div class="docs-layout group/sidebar-wrapper{{ layout_class }}">
      {{ sidebar_html }}
      <div class="docs-backdrop" data-sidebar-toggle></div>
      <div class="docs-panel">
        <header class="docs-topbar">
          <button class="icon-button" type="button" data-sidebar-toggle aria-controls="docs-sidebar" aria-label="Toggle sidebar">{{ icon:panel-left }}</button>
          <a class="docs-brand docs-topbar-brand" href="{{ current_url }}">{{ brand_icon_html }}<span>{{ brand_name }}</span></a>
          <div class="docs-topbar-actions">
            <nav class="top-nav" aria-label="Site">{{ top_nav_html }}</nav>
            <button class="icon-button" type="button" data-search-open aria-label="Search">{{ icon:search }}</button>
            {{ header_action_html }}
            <button class="icon-button" type="button" role="switch" aria-checked="false" aria-label="Dark theme" data-theme-toggle title="Toggle theme" onclick="onThemeSwitch(event)">
              <span class="theme-icon-light">{{ icon:sun }}</span><span class="theme-icon-dark">{{ icon:moon }}</span>
            </button>
          </div>
        </header>
        <main class="docs-main" id="content">
          <div class="docs-page">
            {{ page_header_html }}
            <article><div class="typography">{{ article_html }}</div></article>
            {{ last_updated_html }}
            {{ pager_html }}
          </div>
          {{ toc_sidebar_html }}
        </main>
      </div>
    </div>
    <dialog class="docs-search" data-search-dialog aria-label="Search documentation">
      <label class="docs-search-field">
        {{ icon:search }}
        <span class="sr-only">Search documentation</span>
        <input type="search" placeholder="Search documentation..." autocomplete="off" data-search-input />
        <kbd>Esc</kbd>
      </label>
      <div class="docs-search-results" data-search-results></div>
    </dialog>
    {{ quote_issue_html }}
    {{ mermaid_tag }}
    {{ live_reload_tag }}
  </body>
</html>
""")


GITHUB_ISSUES_RE = re.compile(r"(https://github\.com/[^/\s]+/[^/\s]+/issues)(?:[/?#].*)?$")

MERMAID_TAG = """<script type="module">
      import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
      mermaid.initialize({
        startOnLoad: true,
        securityLevel: "strict",
        theme: document.documentElement.classList.contains("dark") ? "dark" : "default"
      });
    </script>"""


# Runs right after the sidebar markup, so the restored state is there on first paint.
RESTORE_SIDEBAR_JS = """
(() => {
  const nav = document.querySelector('.docs-sidebar-nav');
  const folders = Array.from(nav.querySelectorAll('.docs-nav-folder'));
  const key = `docs-nav:${base_url}`;
  let saved = null;
  try { saved = JSON.parse(sessionStorage.getItem(key)); } catch (_error) {}
  // Only groups the reader opened are remembered, not ones opened around the current page.
  const opened = new Set(saved?.open);
  folders.forEach((folder, index) => {
    if (opened.has(index)) folder.open = true;
    folder.firstElementChild.addEventListener('click', (event) => {
      if (event.target.closest('a')) return;
      if (folder.open) opened.delete(index);
      else opened.add(index);
    });
  });
  if (saved) nav.scrollTop = saved.scroll;
  const active = nav.querySelector('[data-active="true"]');
  if (active) {
    const top = active.getBoundingClientRect().top - nav.getBoundingClientRect().top;
    if (top < 0 || top > nav.clientHeight - 60) nav.scrollTop += top - nav.clientHeight / 2;
  }
  window.addEventListener('pagehide', () => {
    const state = { open: [...opened], scroll: nav.scrollTop };
    try { sessionStorage.setItem(key, JSON.stringify(state)); } catch (_error) {}
  });
})();
"""


def _package_text(*parts: str) -> str:
    return resources.files("staticnest").joinpath(*parts).read_text()


@lru_cache(maxsize=None)
def built_assets() -> dict[str, str]:
    """Shared stylesheet and script, keyed by their path inside the output ``assets`` directory."""
    return {
        "css/theme.css": _package_text("assets", "components.css") + "\n" + _package_text("assets", "theme.css"),
        "docs.js": BASE_JS + "\n" + _package_text("assets", "layout.js"),
    }


@lru_cache(maxsize=None)
def asset_version() -> str:
    """Content hash used in asset URLs, so browsers never pair a new page with old assets."""
    vendored = [_package_text("vendor", "shadcn", "css", name) for name in ("base.css", "geist.css")]
    return hashlib.sha256("".join([*built_assets().values(), *vendored]).encode()).hexdigest()[:10]


def render_prefetch_tag(base_url: str) -> str:
    """Ask the browser to fetch a docs page when the reader hovers over its link."""
    rules = {
        "prefetch": [
            {
                "where": {
                    "and": [
                        {"href_matches": f"{base_url}*"},
                        {"not": {"href_matches": f"{base_url}llms-pages/*"}},
                    ]
                },
                "eagerness": "moderate",
            }
        ]
    }
    payload = json.dumps(rules).replace("</", "<\\/")
    return f'<script type="speculationrules">{payload}</script>'


def normalize_theme_name(name: str | None) -> str | None:
    if name is None:
        return None
    return THEME_ALIASES.get(name, name)


def get_theme_preset(name: str | None, accent: str | None = None) -> dict[str, str] | dict[str, dict[str, str]]:
    if name is None:
        return THEME_PRESETS
    normalized_name = normalize_theme_name(name)
    if normalized_name not in THEME_PRESETS:
        raise ValueError("Unknown theme. Static Docs supports 'static-docs'.")
    preset = dict(THEME_PRESETS[normalized_name])
    if accent:
        preset["accent"] = accent
        preset["active_text"] = accent
    return preset


def get_pygments_css(style: str = "xcode") -> str:
    return HtmlFormatter(style=style).get_style_defs("pre.highlight")


def render_css(theme_tokens: dict[str, str], pygments_style: str = "xcode") -> str:
    rendered = BASE_CSS
    for key, value in theme_tokens.items():
        rendered = rendered.replace(f"{{{{ {key} }}}}", value)
    rendered += "\n" + get_pygments_css(pygments_style)
    return rendered


def replace_tokens(template: str, context: dict[str, str]) -> str:
    rendered = template
    for key in [
        "title",
        "description_text",
        "canonical_url",
        "og_type",
        "current_url",
        "brand_name",
        "github_url",
        "feedback_url",
        "edit_url",
        "edit_link_html",
        "header_action_html",
        "breadcrumbs_html",
        "page_title",
        "page_summary",
        "page_meta_html",
        "page_heading_html",
        "page_header_html",
        "last_updated_html",
        "quote_issue_html",
        "brand_icon_html",
        "layout_class",
        "asset_version",
        "prefetch_tag",
        "mermaid_tag",
        "custom_css_tag",
        "custom_js_tag",
        "live_reload_tag",
        "top_nav_html",
        "nav_html",
        "sidebar_html",
        "pager_html",
        "toc_html",
        "toc_sidebar_html",
        "search_json",
        "base_js",
        "article_html",
        "theme_accent",
    ]:
        rendered = rendered.replace(f"{{{{ {key} }}}}", context.get(key, ""))
    return rendered


@dataclass
class Hero:
    """Landing page content shown in place of the normal page header."""

    headline: str = ""
    install: str = ""
    actions: list[tuple[str, str]] = field(default_factory=list)


def render_hero(hero: Hero, page_title: str, summary: str, meta_html: str) -> str:
    actions_html = "".join(
        f'<a class="docs-hero-action" href="{escape(url, quote=True)}">{escape(title)}'
        f'{render_icon("arrow-right") if index == 0 else ""}</a>'
        for index, (title, url) in enumerate(hero.actions)
    )
    install_html = (
        f'<div class="code-block docs-install"><code>{escape(hero.install)}</code>'
        '<button class="code-copy-button" type="button" data-code-copy aria-label="Copy code">'
        f'<span class="code-copy-icon">{render_icon("copy")}</span>'
        f'<span class="code-check-icon">{render_icon("check")}</span></button></div>'
        if hero.install
        else ""
    )
    return (
        f'<div class="docs-hero">{meta_html}<h1 class="docs-hero-title">{escape(hero.headline or page_title)}</h1>'
        f'<p class="docs-hero-summary">{escape(summary)}</p>'
        f'<div class="docs-hero-actions">{actions_html}{install_html}</div></div>'
    )


def render_brand_icon(logo_url: str = "", logo_dark_url: str = "") -> str:
    """The site's own logo, or a neutral icon when none is configured."""
    if not logo_url:
        return render_icon("layers")
    if not logo_dark_url:
        return f'<img class="docs-logo" src="{escape(logo_url, quote=True)}" alt="" />'
    return (
        f'<img class="docs-logo theme-icon-light" src="{escape(logo_url, quote=True)}" alt="" />'
        f'<img class="docs-logo theme-icon-dark" src="{escape(logo_dark_url, quote=True)}" alt="" />'
    )


def render_quote_issue_link(feedback_url: str) -> str:
    """Button shown beside selected text. Needs a GitHub issues page to send the quote to."""
    match = GITHUB_ISSUES_RE.match(feedback_url)
    if not match:
        return ""
    return (
        f'<a class="docs-quote-issue" href="{escape(match.group(1), quote=True)}/new" target="_blank" rel="noopener" '
        f'data-quote-issue hidden>{render_icon("message-square-plus")}Open an issue</a>'
    )


def render_staticnest_page(
    *,
    brand_icon_html: str = "",
    hero: Hero | None = None,
    last_updated: date | None = None,
    selection_feedback: bool = False,
    site_title: str,
    brand_name: str,
    description: str,
    page_title: str,
    page_summary: str,
    page_badge: str = "",
    page_status: str = "",
    nav_html: str,
    toc_html: str,
    hide_sidebar: bool = False,
    hide_toc: bool = False,
    article_html: str,
    pager_html: str,
    top_nav_html: str,
    header_action_html: str,
    current_url: str,
    github_url: str,
    feedback_url: str,
    edit_url: str = "",
    markdown_url: str = "",
    accent: str = "#2563eb",
    canonical_url: str = "",
    live_reload: bool,
    live_reload_path: str,
) -> str:
    title = escape(f"{page_title} | {site_title}")
    description_text = escape(page_summary or description)
    canonical = canonical_url or current_url
    meta_items = []
    if page_badge:
        meta_items.append(f'<span class="page-badge">{escape(page_badge)}</span>')
    normalized_status = page_status.strip().lower()
    if normalized_status in {"new", "beta", "deprecated"}:
        meta_items.append(
            f'<span class="page-status page-status-{normalized_status}">{escape(normalized_status.title())}</span>'
        )
    page_meta_html = f'<div class="page-meta">{"".join(meta_items)}</div>' if meta_items else ""
    sidebar_html = "" if hide_sidebar else (
        '<aside class="docs-sidebar" id="docs-sidebar">'
        '<div class="docs-sidebar-header">'
        f'<a class="docs-brand" href="{escape(current_url, quote=True)}">{brand_icon_html}<span>{escape(brand_name)}</span></a>'
        '<button class="icon-button" type="button" data-sidebar-toggle aria-controls="docs-sidebar" '
        f'aria-label="Toggle sidebar">{render_icon("panel-left")}</button></div>'
        f'<button class="docs-search-button" type="button" data-search-open>{render_icon("search")}<span>Search</span>'
        '<span class="docs-keys" aria-hidden="true"><kbd data-mod-key>⌘</kbd><kbd>K</kbd></span></button>'
        '<nav class="docs-sidebar-nav" data-sidebar="content" aria-label="Documentation">'
        f'<ul class="docs-nav">{nav_html}</ul></nav></aside><script>{RESTORE_SIDEBAR_JS}</script>'
    )
    page_actions_html = ""
    if markdown_url:
        safe_markdown_url = escape(markdown_url, quote=True)
        edit_item_html = (
            f'<a href="{escape(edit_url, quote=True)}">{render_icon("pencil")}Edit on GitHub</a>' if edit_url else ""
        )
        page_actions_html = (
            '<div class="docs-actions">'
            f'<button class="docs-button" type="button" data-copy-markdown="{safe_markdown_url}">'
            f'{render_icon("copy")}<span>Copy Markdown</span></button>'
            f'<details class="docs-menu"><summary class="docs-button">Open{render_icon("chevron-down")}</summary>'
            '<div class="docs-menu-list">'
            f'<a href="{safe_markdown_url}">{render_icon("file-text")}View as Markdown</a>{edit_item_html}'
            "</div></details></div>"
        )
    if hero:
        page_header_html = render_hero(hero, page_title, page_summary, page_meta_html)
    else:
        page_header_html = (
            '<div class="docs-header">'
            f'<div class="docs-title-row"><h1 class="docs-title">{escape(page_title)}</h1>{page_meta_html}</div>'
            f'<p class="docs-summary">{escape(page_summary)}</p>{page_actions_html}</div>'
        )
    last_updated_html = ""
    if last_updated:
        last_updated_html = (
            f'<p class="docs-updated">{render_icon("clock")}Last updated '
            f'<time datetime="{last_updated.isoformat()}">{last_updated:%B} {last_updated.day}, {last_updated.year}</time></p>'
        )
    toc_fallback_html = '<span class="text-muted-foreground text-[0.8rem]">No headings</span>'
    edit_link_html = (
        f'<a class="block hover:text-foreground" href="{escape(edit_url, quote=True)}">Edit this page on GitHub</a>'
        if edit_url
        else ""
    )
    toc_sidebar_html = "" if hide_toc else (
        '<aside class="docs-toc" id="toc" aria-label="On this page">'
        f'<p class="docs-toc-title">{render_icon("text-align-start")}On This Page</p>'
        '<div class="toc-snake-list" data-toc-snake>'
        '<span class="toc-snake-indicator" aria-hidden="true"></span>'
        f'{toc_html or toc_fallback_html}'
        '</div>'
        '<div class="docs-toc-meta">'
        f'<a href="{escape(feedback_url, quote=True)}">Question? Give us feedback</a>'
        f'{edit_link_html}'
        '</div></aside>'
    )
    live_reload_tag = ""
    if live_reload:
        live_reload_tag = f"<script>{LIVE_RELOAD_JS.replace('{{ live_reload_path }}', live_reload_path)}</script>"
    return replace_tokens(
        STATICNEST_TEMPLATE,
        {
            "title": title,
            "description_text": description_text,
            "canonical_url": escape(canonical, quote=True),
            "og_type": "website",
            "current_url": escape(current_url, quote=True),
            "brand_name": escape(brand_name),
            "github_url": escape(github_url, quote=True),
            "page_title": escape(page_title),
            "page_summary": escape(page_summary),
            "page_meta_html": page_meta_html,
            "page_header_html": page_header_html,
            "last_updated_html": last_updated_html,
            "quote_issue_html": render_quote_issue_link(feedback_url) if selection_feedback else "",
            "brand_icon_html": brand_icon_html,
            "layout_class": " no-sidebar" if hide_sidebar else "",
            "asset_version": asset_version(),
            # The preview server rebuilds pages, so prefetched copies could be stale there.
            "prefetch_tag": "" if live_reload else render_prefetch_tag(current_url),
            "mermaid_tag": MERMAID_TAG if 'class="mermaid"' in article_html else "",
            "article_html": article_html,
            "pager_html": pager_html,
            "nav_html": nav_html,
            "sidebar_html": sidebar_html,
            "toc_html": toc_html or '<span class="text-muted-foreground text-[0.8rem]">No headings</span>',
            "toc_sidebar_html": toc_sidebar_html,
            "base_js": BASE_JS,
            "live_reload_tag": live_reload_tag,
            "theme_accent": escape(accent),
            "feedback_url": escape(feedback_url, quote=True),
            "edit_url": escape(edit_url, quote=True),
            "edit_link_html": (
                f'<a href="{escape(edit_url, quote=True)}">Edit this page on GitHub</a>' if edit_url else ""
            ),
            "header_action_html": header_action_html,
            "breadcrumbs_html": "",
            "custom_css_tag": "",
            "custom_js_tag": "",
            "top_nav_html": top_nav_html,
            "search_json": "[]",
        },
    )


def render_page(
    *,
    site_title: str,
    brand_name: str,
    description: str,
    tagline: str,
    github_url: str,
    feedback_url: str,
    header_action_html: str,
    page_title: str,
    page_summary: str,
    nav_html: str,
    top_nav_html: str,
    toc_html: str,
    article_html: str,
    current_url: str,
    search_index: list[dict[str, str]],
    template_override: str | None,
    has_custom_css: bool,
    has_custom_js: bool,
    live_reload: bool,
    live_reload_path: str,
    breadcrumbs_html: str,
    pager_html: str,
) -> str:
    template = template_override or DEFAULT_TEMPLATE
    title = escape(f"{page_title} | {site_title}")
    description_text = escape(page_summary or description)
    page_heading_html = f"<h1>{escape(page_title)}</h1>" if page_title else ""
    search_json = json.dumps(search_index).replace("</", "<\\/")
    custom_css_tag = f'<link rel="stylesheet" href="{current_url}assets/custom.css" />' if has_custom_css else ""
    custom_js_tag = f'<script src="{current_url}assets/custom.js"></script>' if has_custom_js else ""
    live_reload_tag = ""
    if live_reload:
        live_reload_tag = f"<script>{LIVE_RELOAD_JS.replace('{{ live_reload_path }}', live_reload_path)}</script>"
    toc_markup = toc_html or '<p class="toc-link">No headings on this page.</p>'
    return replace_tokens(
        template,
        {
            "title": title,
            "description_text": description_text,
            "current_url": escape(current_url, quote=True),
            "brand_name": escape(brand_name),
            "github_url": escape(github_url, quote=True),
            "feedback_url": escape(feedback_url, quote=True),
            "header_action_html": header_action_html,
            "top_nav_html": top_nav_html,
            "nav_html": nav_html,
            "breadcrumbs_html": breadcrumbs_html,
            "page_title": escape(page_title),
            "page_summary": escape(page_summary),
            "page_heading_html": page_heading_html,
            "article_html": article_html,
            "pager_html": pager_html,
            "toc_html": toc_markup,
            "search_json": search_json,
            "base_js": BASE_JS,
            "custom_css_tag": custom_css_tag,
            "custom_js_tag": custom_js_tag,
            "live_reload_tag": live_reload_tag,
        },
    )


def render_not_found_page(
    *,
    site_title: str,
    brand_name: str,
    description: str,
    github_url: str,
    feedback_url: str,
    header_action_html: str,
    top_nav_html: str,
    nav_html: str,
    current_url: str,
    search_index: list[dict[str, str]],
    has_custom_css: bool,
    has_custom_js: bool,
    live_reload: bool,
    live_reload_path: str,
) -> str:
    article_html = NOT_FOUND_ARTICLE_HTML.replace("{{ current_url }}", escape(current_url, quote=True))
    return render_page(
        site_title=site_title,
        brand_name=brand_name,
        description=description,
        tagline="",
        github_url=github_url,
        feedback_url=feedback_url,
        header_action_html=header_action_html,
        page_title="",
        page_summary="The requested page could not be found.",
        nav_html=nav_html,
        top_nav_html=top_nav_html,
        toc_html="",
        article_html=article_html,
        current_url=current_url,
        search_index=search_index,
        template_override=None,
        has_custom_css=has_custom_css,
        has_custom_js=has_custom_js,
        live_reload=live_reload,
        live_reload_path=live_reload_path,
        breadcrumbs_html='<a href="/">Documentation</a><span class="breadcrumb-sep">›</span><strong>404</strong>',
        pager_html="",
    )
