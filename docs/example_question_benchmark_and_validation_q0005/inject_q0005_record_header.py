#!/usr/bin/env python3
"""Inject the full q0005 benchmark record from data/eoqa_benchmark.json at the top of every HTML and Markdown report under q0005/."""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

REPO_SRC = Path("/usr/local/google/home/raulramos/projects/geostars_separated/src")
if str(REPO_SRC) not in sys.path:
    sys.path.insert(0, str(REPO_SRC))

from geostars_core.reporting import render_help_link, render_md_help_link  # noqa: E402

ROOT = Path("/usr/local/google/home/raulramos/tmp/q0005")
RECORD_PATH = ROOT / "q0005_record.json"
MARKER_HTML = "<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER -->"
MARKER_MD = "<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER_MD -->"


def build_html_banner(rec: dict) -> str:
    raw_json = json.dumps(rec, indent=2, ensure_ascii=False)
    sp = rec["source_paper"]
    help_badge = render_help_link(
        "Complete, unmodified benchmark record q0005 from data/eoqa_benchmark.json, including "
        "question ID, source publication metadata, benchmark question, ground-truth reference "
        "answer, domain, and source collection. Note: GeoSTARS validation pipelines execute "
        "strictly reference-free (ground_truth=null) and never see the reference answer during auditing.",
        title="Full Benchmark Question Record (q0005)",
    )
    return f"""{MARKER_HTML}
<section class="q0005-full-record-banner" style="background:#fffdf8;border:1px solid #d6cfc0;border-top:4px solid #0f766e;border-radius:10px;padding:18px 22px;margin:0 0 20px 0;font-family:'DM Sans',system-ui,sans-serif;color:#18222c;box-shadow:0 2px 8px rgba(24,34,44,0.05);">
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid #e5dfd2;">
    <div style="font-family:'JetBrains Mono',monospace;font-size:0.76rem;font-weight:700;text-transform:uppercase;letter-spacing:0.07em;color:#0f766e;">
      Full Benchmark Question Record · <code>data/eoqa_benchmark.json</code> · <code>{html.escape(rec['id'])}</code> {help_badge}
    </div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;font-family:'JetBrains Mono',monospace;font-size:0.74rem;">
      <span style="background:#e0f2fe;color:#0369a1;padding:2px 8px;border-radius:999px;border:1px solid #bae6fd;">id: {html.escape(rec['id'])}</span>
      <span style="background:#ecfccb;color:#3f6212;padding:2px 8px;border-radius:999px;border:1px solid #d9f99d;">domain: {html.escape(rec['domain'])}</span>
      <span style="background:#f1ede4;color:#465462;padding:2px 8px;border-radius:999px;border:1px solid #ded8cc;">collection: {html.escape(rec['source_collection'])}</span>
    </div>
  </div>
  <div style="display:grid;grid-template-columns:1fr;gap:10px;font-size:0.88rem;line-height:1.52;">
    <div><strong>Question:</strong> {html.escape(rec['question'])}</div>
    <div style="background:#f6f4ef;border-left:3px solid #0f766e;padding:9px 12px;border-radius:6px;">
      <strong>Reference Ground-Truth Answer (<code>answer</code>):</strong> {html.escape(rec['answer'])}
    </div>
    <div style="font-size:0.83rem;color:#465462;">
      <strong>Source Paper:</strong> <em>{html.escape(sp['title'])}</em> — {html.escape(sp['authors'])} ({sp['year']}) ·
      <a href="{html.escape(sp['url'])}" target="_blank" rel="noopener" style="color:#0369a1;">{html.escape(sp['url'])}</a>
    </div>
    <details style="margin-top:2px;">
      <summary style="cursor:pointer;font-family:'JetBrains Mono',monospace;font-size:0.78rem;color:#0369a1;font-weight:600;">
        Verbatim JSON Record from data/eoqa_benchmark.json (click to collapse/expand)
      </summary>
      <pre style="margin:8px 0 0 0;padding:12px;background:#16202a;color:#e5ecf2;border-radius:6px;overflow-x:auto;font-family:'JetBrains Mono',monospace;font-size:0.78rem;line-height:1.45;">{html.escape(raw_json)}</pre>
    </details>
  </div>
</section>
<!-- /GEOSTARS_Q0005_FULL_RECORD_HEADER -->
"""


def build_md_banner(rec: dict) -> str:
    raw_json = json.dumps(rec, indent=2, ensure_ascii=False)
    sp = rec["source_paper"]
    mh = render_md_help_link(
        "Complete, unmodified benchmark record q0005 from data/eoqa_benchmark.json placed at the top of every generated report.",
        title="Full Benchmark Question Record (q0005)",
    )
    return f"""{MARKER_MD}
## Full Question Record (`q0005` — `data/eoqa_benchmark.json`) {mh}

- **ID:** `{rec['id']}` | **Domain:** `{rec['domain']}` | **Source Collection:** `{rec['source_collection']}`
- **Source Paper:** *{sp['title']}* — {sp['authors']} ({sp['year']}) — <{sp['url']}>
- **Question:** {rec['question']}
- **Reference Answer (`answer`):** {rec['answer']}

```json
{raw_json}
```

---

"""


def _safe_write(path: Path, content: str) -> None:
    try:
        path.write_text(content, encoding="utf-8")
    except PermissionError:
        tmp = path.parent / f".tmp_{path.name}"
        tmp.write_text(content, encoding="utf-8")
        path.unlink()
        tmp.rename(path)


def inject_html(path: Path, banner: str) -> bool:
    txt = path.read_text(encoding="utf-8")
    if MARKER_HTML in txt:
        txt = re.sub(
            r"<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER -->.*?<!-- /GEOSTARS_Q0005_FULL_RECORD_HEADER -->\n?",
            "",
            txt,
            flags=re.DOTALL,
        )
    # Skip full-screen Leaflet/geemap maps
    if path.name.endswith("map.html") or "leaflet" in txt[:2000].lower():
        return False
    m = re.search(r"(<main\b[^>]*>)", txt, flags=re.IGNORECASE)
    if m:
        idx = m.end()
        new_txt = txt[:idx] + "\n" + banner + txt[idx:]
        _safe_write(path, new_txt)
        return True
    m2 = re.search(r'(<div\s+class="wrap"[^>]*>)', txt, flags=re.IGNORECASE)
    if m2:
        idx = m2.end()
        new_txt = txt[:idx] + "\n" + banner + txt[idx:]
        _safe_write(path, new_txt)
        return True
    m3 = re.search(r"(<body\b[^>]*>)", txt, flags=re.IGNORECASE)
    if m3:
        idx = m3.end()
        new_txt = txt[:idx] + "\n" + banner + txt[idx:]
        _safe_write(path, new_txt)
        return True
    return False


def inject_md(path: Path, md_banner: str) -> bool:
    txt = path.read_text(encoding="utf-8")
    if MARKER_MD in txt:
        txt = re.sub(
            r"<!-- GEOSTARS_Q0005_FULL_RECORD_HEADER_MD -->.*?\n---\n\n",
            "",
            txt,
            flags=re.DOTALL,
        )
    _safe_write(path, md_banner + txt)
    return True


def main() -> None:
    rec = json.loads(RECORD_PATH.read_text(encoding="utf-8"))
    html_banner = build_html_banner(rec)
    md_banner = build_md_banner(rec)

    html_count = 0
    md_count = 0
    for p in sorted(ROOT.rglob("*.html")):
        if inject_html(p, html_banner):
            html_count += 1
    for p in sorted(ROOT.rglob("*.md")):
        if inject_md(p, md_banner):
            md_count += 1
    print(f"Injected full q0005 record header into {html_count} HTML reports and {md_count} Markdown reports.")


if __name__ == "__main__":
    main()
