"""
Flask UI: upload PDF/Markdown and semantic search.

Run: ``seekdb-semantic-web`` or ``python -m seekdb_semantic_demo.web_app`` (after editable install).
"""

from __future__ import annotations

import os

from flask import (
    Flask,
    flash,
    redirect,
    render_template_string,
    request,
    url_for,
)
from werkzeug.utils import secure_filename

from .ingest_pipeline import ingest_bytes
from .search_service import search_documents

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "seekdb-demo-dev-key")
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024

ALLOWED_SUFFIX = {".pdf", ".md", ".markdown"}

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SeekDB semantic search demo</title>
  <style>
    :root { --bg: #0f1419; --card: #1a2332; --text: #e7ecf3; --muted: #8b9cb3; --accent: #5b9fd4; }
    * { box-sizing: border-box; }
    body { font-family: ui-sans-serif, system-ui, sans-serif; background: var(--bg); color: var(--text);
           margin: 0; min-height: 100vh; line-height: 1.5; }
    main { max-width: 42rem; margin: 0 auto; padding: 2rem 1.25rem; }
    h1 { font-size: 1.35rem; font-weight: 600; margin-bottom: 0.25rem; }
    p.sub { color: var(--muted); font-size: 0.9rem; margin-top: 0; margin-bottom: 1.25rem; }
    section { margin-bottom: 2rem; }
    h2.section { font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.06em;
      color: var(--muted); margin: 0 0 0.65rem 0; font-weight: 600; }
    form.row { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.5rem; align-items: center; }
    input[type="search"] { flex: 1; min-width: 12rem; padding: 0.6rem 0.85rem; border-radius: 8px;
      border: 1px solid #2d3a4d; background: var(--card); color: var(--text); font-size: 1rem; }
    input[type="number"] { width: 4rem; padding: 0.6rem; border-radius: 8px; border: 1px solid #2d3a4d;
      background: var(--card); color: var(--text); }
    input[type="file"] { font-size: 0.85rem; color: var(--muted); max-width: 100%; }
    button { padding: 0.6rem 1.1rem; border-radius: 8px; border: none; background: var(--accent);
      color: #0a0e14; font-weight: 600; cursor: pointer; font-size: 0.95rem; }
    button.secondary { background: #3d4f66; color: var(--text); }
    button:hover { filter: brightness(1.08); }
    .err { color: #f0a0a0; margin-bottom: 0.75rem; font-size: 0.9rem; }
    .ok { color: #8fd49a; margin-bottom: 0.75rem; font-size: 0.9rem; }
    article { background: var(--card); border-radius: 10px; padding: 1rem 1.1rem; margin-bottom: 0.75rem;
      border: 1px solid #243044; }
    article h3 { font-size: 1rem; font-weight: 600; margin: 0 0 0.35rem 0; }
    .meta { font-size: 0.8rem; color: var(--muted); margin-bottom: 0.5rem; }
    .snippet { font-size: 0.9rem; color: #c5d0de; margin: 0; white-space: pre-wrap; }
    .empty { color: var(--muted); font-size: 0.95rem; }
    a { color: var(--accent); }
    code { font-size: 0.88em; background: #243044; padding: 0.15em 0.4em; border-radius: 4px; }
  </style>
</head>
<body>
  <main>
    <h1>Semantic search</h1>
    <p class="sub">SeekDB D0 · PDF / Markdown upload · chunk + vector L2</p>

    {% with messages = get_flashed_messages(with_categories=true) %}
      {% for cat, msg in messages %}
        <p class="{{ 'err' if cat == 'error' else 'ok' }}">{{ msg|e }}</p>
      {% endfor %}
    {% endwith %}
    {% if error %}<p class="err">{{ error|e }}</p>{% endif %}

    <section>
      <h2 class="section">Upload corpus</h2>
      <form class="row" method="post" action="{{ url_for('upload_files') }}" enctype="multipart/form-data">
        <input type="file" name="files" accept=".pdf,.md,.markdown,application/pdf,text/markdown" multiple required>
        <button type="submit" class="secondary">Ingest</button>
      </form>
      <p class="sub" style="margin-bottom:0">Or CLI:
        <code>python -m seekdb_semantic_demo ingest path/to/doc.pdf</code></p>
    </section>

    <section>
      <h2 class="section">Search</h2>
      <form class="row" method="post" action="{{ url_for('index') }}">
        <input type="hidden" name="action" value="search">
        <input type="search" name="q" value="{{ q|e }}" placeholder="Ask in natural language…" autofocus>
        <label for="k">Top</label>
        <input type="number" name="k" id="k" min="1" max="20" value="{{ k }}">
        <button type="submit">Search</button>
      </form>
    </section>

    {% if searched and not results and not error %}
      <p class="empty">No matching chunks. Upload documents above or run
        <code>python -m seekdb_semantic_demo init</code> first.</p>
    {% elif results %}
      {% for r in results %}
      <article>
        <h3>{{ r.source|e }} · chunk {{ (r.chunk_index|int) + 1 }}</h3>
        <p class="meta">id {{ r.id }} · L2 {{ "%.4f"|format(r.dist|float) }}</p>
        <p class="snippet">{{ (r.content or "")[:400]|e }}{% if r.content and r.content|length > 400 %}…{% endif %}</p>
      </article>
      {% endfor %}
    {% endif %}
  </main>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    q = ""
    k = 5
    results: list = []
    error = ""
    searched = False

    if request.method == "POST":
        action = (request.form.get("action") or "search").strip()
        if action == "search":
            searched = True
            q = (request.form.get("q") or "").strip()
            try:
                k = max(1, min(20, int(request.form.get("k") or 5)))
            except ValueError:
                k = 5
            if q:
                try:
                    results = search_documents(q, top_k=k)
                except Exception as exc:  # noqa: BLE001
                    error = str(exc)

    return render_template_string(
        PAGE,
        q=q,
        k=k,
        results=results,
        error=error,
        searched=searched,
    )


@app.post("/upload")
def upload_files():
    files = request.files.getlist("files")
    if not files or all(not f or f.filename == "" for f in files):
        flash("No file selected.", "error")
        return redirect(url_for("index"))

    total = 0
    errors: list[str] = []
    for f in files:
        if not f or f.filename == "":
            continue
        safe = secure_filename(f.filename)
        ext = os.path.splitext(safe)[1].lower()
        if ext not in ALLOWED_SUFFIX:
            errors.append(f"{safe}: use .pdf, .md, or .markdown")
            continue
        raw = f.read()
        try:
            n = ingest_bytes(source_label=safe, raw=raw)
            total += n
            if n == 0:
                errors.append(f"{safe}: no text extracted (empty or unreadable)")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{safe}: {exc}")

    if errors:
        flash(" ".join(errors), "error")
    if total:
        flash(f"Inserted {total} chunk(s).", "success")
    elif not errors:
        flash("Nothing ingested.", "error")

    return redirect(url_for("index"))


@app.get("/health")
def health():
    return {"status": "ok"}, 200


def main() -> None:
    port = int(os.environ.get("PORT", "5050"))
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
