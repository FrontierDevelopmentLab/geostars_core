"""Shared zero-dependency `(?)` hover explanation helpers for HTML and Markdown reports.

Provides WCAG 1.4.13-compliant (hoverable, Escape-dismissible, persistent, viewport-clamped,
top-layer Popover API + fixed-position fallback) `(?)` explanation triggers and popovers across
all GeoSTARS HTML and Markdown report renderers using strictly the Python 3.11+ standard library.
"""

from __future__ import annotations

import html

__all__ = [
    "HELP_POPOVER_BUNDLE",
    "HELP_POPOVER_CSS",
    "HELP_POPOVER_HTML",
    "HELP_POPOVER_JS",
    "inject_html_help_overlay",
    "render_help_link",
    "render_md_help_link",
]


def _collapse_ws(text: str) -> str:
    return " ".join(text.split()).strip()


def render_help_link(
    explanation: str,
    *,
    title: str = "",
    label: str = "Explain what is being shown",
    as_span: bool = False,
) -> str:
    """Render an inline ``(?)`` trigger that opens an explanation popover on hover/focus/tap.

    Parameters
    ----------
    explanation:
        Plain-language explanation of what the element, graph, table, or section shows and how
        to interpret it. Returns ``""`` when empty.
    title:
        Optional short heading shown at the top of the hover popover.
    label:
        Accessible label fallback when ``title`` is omitted.
    as_span:
        Set ``True`` when embedding inside an interactive ancestor (such as ``<a>`` or
        ``<button>``) so HTML5 interactive-element nesting rules remain strictly valid.
    """
    body_txt = _collapse_ws(explanation)
    if not body_txt:
        return ""
    title_txt = _collapse_ws(title)
    aria_txt = f"Explain: {title_txt}" if title_txt else _collapse_ws(label)
    native_title = f"{title_txt} — {body_txt}" if title_txt else body_txt

    esc_aria = html.escape(aria_txt, quote=True)
    esc_title = html.escape(title_txt, quote=True)
    esc_body = html.escape(body_txt, quote=True)
    esc_native = html.escape(native_title, quote=True)

    title_attr = f' data-help-title="{esc_title}"' if title_txt else ""
    common_attrs = (
        f'class="gs-help" aria-label="{esc_aria}"'
        f'{title_attr} data-help-body="{esc_body}" title="{esc_native}"'
    )
    if as_span:
        return f'<span role="button" tabindex="0" {common_attrs}>(?)</span>'
    return f'<a href="#gs-help" role="button" {common_attrs}>(?)</a>'


def render_md_help_link(explanation: str, *, title: str = "") -> str:
    """Render a CommonMark/GFM ``[(?)](# "...")`` hover tooltip link for Markdown reports."""
    body_txt = _collapse_ws(explanation)
    if not body_txt:
        return ""
    title_txt = _collapse_ws(title)
    combined = f"{title_txt}: {body_txt}" if title_txt else body_txt
    safe_tip = combined.replace("\\", "\\\\").replace('"', "'")
    return f'[(?)](# "{safe_tip}")'


HELP_POPOVER_CSS = """
.gs-help {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-left: 0.32rem;
  padding: 0.04rem 0.34rem;
  border-radius: 999px;
  font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace);
  font-size: 0.69rem;
  font-weight: 600;
  font-style: normal;
  line-height: 1.3;
  letter-spacing: 0;
  text-transform: none;
  text-decoration: none !important;
  color: var(--ice, var(--accent, #0369a1)) !important;
  background: rgba(3, 105, 161, 0.08);
  border: 1px solid rgba(3, 105, 161, 0.26);
  cursor: help;
  vertical-align: middle;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
}
.gs-help:hover,
.gs-help:focus-visible {
  background: var(--ice, var(--accent, #0369a1));
  border-color: var(--ice, var(--accent, #0369a1));
  color: #ffffff !important;
  outline: 2px solid var(--ice, var(--accent, #0369a1));
  outline-offset: 2px;
}
.gs-help-heading {
  display: inline-flex;
  align-items: baseline;
  gap: 0.25rem;
  flex-wrap: wrap;
}
.gs-help-popover {
  position: fixed;
  inset: auto;
  margin: 0;
  z-index: 3200;
  width: min(370px, calc(100vw - 24px));
  padding: 0.78rem 0.92rem;
  border-radius: 10px;
  background: var(--surface, var(--card, #fffdf8));
  color: var(--text, var(--ink, #18222c));
  border: 1px solid var(--border-strong, #c7bfb0);
  border-top: 3px solid var(--ice, var(--accent, #0369a1));
  box-shadow: 0 12px 30px rgba(24, 34, 44, 0.2);
  font-family: var(--font-body, 'DM Sans', system-ui, -apple-system, sans-serif);
  font-size: 0.82rem;
  font-weight: 400;
  line-height: 1.48;
  text-align: left;
  text-transform: none;
  letter-spacing: normal;
  pointer-events: auto;
}
.gs-help-popover[hidden] {
  display: none !important;
}
.gs-help-popover__title {
  font-family: var(--font-mono, 'JetBrains Mono', ui-monospace, monospace);
  font-size: 0.73rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.045em;
  color: var(--ice, var(--accent, #0369a1));
  margin: 0 0 0.32rem;
  padding-bottom: 0.28rem;
  border-bottom: 1px solid var(--border, #ded8cc);
}
.gs-help-popover__body {
  margin: 0;
  color: var(--text, var(--ink, #18222c));
  word-break: break-word;
}
@media (prefers-reduced-motion: reduce) {
  .gs-help {
    transition: none;
  }
}
"""

HELP_POPOVER_HTML = (
    '<div id="gs-help-popover" class="gs-help-popover" '
    'role="tooltip" popover="manual" hidden></div>'
)

HELP_POPOVER_JS = """
(function () {
  'use strict';
  const pop = document.getElementById('gs-help-popover');
  if (!pop || pop.dataset.gsBound === '1') return;
  pop.dataset.gsBound = '1';

  let activeTrigger = null;
  let pinnedTrigger = null;
  let hideTimer = null;
  const supportsPopover = typeof pop.showPopover === 'function';

  function clearHideTimer() {
    if (hideTimer !== null) {
      window.clearTimeout(hideTimer);
      hideTimer = null;
    }
  }

  function detachAria() {
    if (activeTrigger && activeTrigger.getAttribute('aria-describedby') === 'gs-help-popover') {
      activeTrigger.removeAttribute('aria-describedby');
    }
  }

  function closeHelp() {
    clearHideTimer();
    detachAria();
    activeTrigger = null;
    pinnedTrigger = null;
    if (supportsPopover) {
      try { pop.hidePopover(); } catch (_e) {}
    }
    pop.hidden = true;
  }

  function positionHelp(trigger) {
    const rect = trigger.getBoundingClientRect();
    const popRect = pop.getBoundingClientRect();
    const margin = 12;
    let top = rect.bottom + 8;
    if (top + popRect.height > window.innerHeight - margin) {
      const above = rect.top - popRect.height - 8;
      const maxTop = Math.max(margin, window.innerHeight - popRect.height - margin);
      top = above >= margin ? above : maxTop;
    }
    let left = rect.left + (rect.width - popRect.width) / 2;
    left = Math.max(margin, Math.min(left, window.innerWidth - popRect.width - margin));
    pop.style.top = Math.round(top) + 'px';
    pop.style.left = Math.round(left) + 'px';
  }

  function openHelp(trigger) {
    clearHideTimer();
    const bodyText = trigger.getAttribute('data-help-body') || '';
    if (!bodyText) return;
    const titleText = trigger.getAttribute('data-help-title') || '';

    detachAria();
    activeTrigger = trigger;
    trigger.setAttribute('aria-describedby', 'gs-help-popover');

    pop.replaceChildren();
    if (titleText) {
      const tEl = document.createElement('div');
      tEl.className = 'gs-help-popover__title';
      tEl.textContent = titleText;
      pop.appendChild(tEl);
    }
    const bEl = document.createElement('p');
    bEl.className = 'gs-help-popover__body';
    bEl.textContent = bodyText;
    pop.appendChild(bEl);

    pop.hidden = false;
    if (supportsPopover && !pop.matches(':popover-open')) {
      try { pop.showPopover(); } catch (_e) {}
    }
    positionHelp(trigger);
  }

  function scheduleClose() {
    clearHideTimer();
    if (pinnedTrigger) return;
    hideTimer = window.setTimeout(function () {
      if (!pinnedTrigger) closeHelp();
    }, 150);
  }

  document.querySelectorAll('.gs-help').forEach(function (el) {
    if (!el.getAttribute('data-help-body') && el.getAttribute('title')) {
      el.setAttribute('data-help-body', el.getAttribute('title') || '');
    }
    el.removeAttribute('title');

    el.addEventListener('mouseenter', function () {
      if (!pinnedTrigger || pinnedTrigger === el) openHelp(el);
    });
    el.addEventListener('mouseleave', scheduleClose);
    el.addEventListener('focus', function () {
      openHelp(el);
    });
    el.addEventListener('blur', function () {
      if (pinnedTrigger !== el) scheduleClose();
    });
    el.addEventListener('click', function (ev) {
      ev.preventDefault();
      ev.stopPropagation();
      if (pinnedTrigger === el) {
        closeHelp();
      } else {
        pinnedTrigger = el;
        openHelp(el);
      }
    });
    el.addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter' || ev.key === ' ') {
        ev.preventDefault();
        ev.stopPropagation();
        if (pinnedTrigger === el) {
          closeHelp();
        } else {
          pinnedTrigger = el;
          openHelp(el);
        }
      }
    });
  });

  pop.addEventListener('mouseenter', clearHideTimer);
  pop.addEventListener('mouseleave', scheduleClose);

  document.addEventListener('click', function (ev) {
    if (pinnedTrigger && !pop.contains(ev.target) && !pinnedTrigger.contains(ev.target)) {
      closeHelp();
    }
  });
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape' && activeTrigger) {
      closeHelp();
    }
  });
  window.addEventListener('scroll', function () {
    if (activeTrigger) positionHelp(activeTrigger);
  }, true);
  window.addEventListener('resize', function () {
    if (activeTrigger) positionHelp(activeTrigger);
  });
})();
"""

HELP_POPOVER_BUNDLE = f"{HELP_POPOVER_HTML}\n<script>\n{HELP_POPOVER_JS}\n</script>"


def inject_html_help_overlay(
    raw_html: str,
    *,
    badge_label: str = "Interactive EO Map",
    explanation: str = (
        "Interactive Earth Observation map exported from Google Earth Engine via geemap. "
        "Pan and scroll to inspect spatial patterns, and use the layer switcher in the "
        "top-right corner to toggle satellite composites, masks, and derived overlays."
    ),
) -> str:
    """Inject a non-intrusive floating ``(?)`` help badge and hover popover into standalone HTML.

    Designed for third-party HTML exports such as ``geemap.Map.to_html()`` where full control
    over the template is not available. Safely no-ops if ``gs-help-popover`` is already present.
    """
    if "gs-help-popover" in raw_html:
        return raw_html
    tip = render_help_link(explanation, title=badge_label)
    overlay_css = (
        f"<style>{HELP_POPOVER_CSS}\n"
        ".gs-map-help-bar{position:fixed;bottom:14px;left:14px;z-index:2500;"
        "display:inline-flex;align-items:center;gap:6px;padding:6px 11px;"
        "border-radius:999px;background:rgba(255,253,248,0.94);color:#18222c;"
        "border:1px solid #c7bfb0;box-shadow:0 4px 14px rgba(24,34,44,0.16);"
        "font-family:system-ui,-apple-system,sans-serif;font-size:12px;font-weight:600;}"
        "</style>"
    )
    overlay_bar = (
        f'<div class="gs-map-help-bar">'
        f"<span>{html.escape(_collapse_ws(badge_label))}</span>{tip}</div>"
        f"{HELP_POPOVER_BUNDLE}"
    )
    lower = raw_html.lower()
    head_idx = lower.rfind("</head>")
    if head_idx != -1:
        raw_html = raw_html[:head_idx] + overlay_css + raw_html[head_idx:]
        lower = raw_html.lower()
    else:
        raw_html = overlay_css + raw_html
        lower = raw_html.lower()

    body_idx = lower.rfind("</body>")
    if body_idx != -1:
        return raw_html[:body_idx] + overlay_bar + raw_html[body_idx:]
    return raw_html + overlay_bar
