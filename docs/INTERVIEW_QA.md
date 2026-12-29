# CodeAuth AI — Interview & Viva Preparation Guide

Concise, strong answers for the 10 core project demonstration questions.

---

### 1. What problem does CodeAuth AI solve?
CodeAuth AI helps educators, reviewers, and learners inspect Python code in one place by combining **probabilistic authorship indicators** (human vs AI vs mixed patterns) with **actionable code quality analysis** (readability, naming, duplication, error-prone patterns) and **AI-assisted refactoring suggestions** — plus persistent history and downloadable PDF reports.

---

### 2. Why did you choose Python?
- Python has a built-in `ast` module for accurate, zero-dependency syntax-tree parsing.
- Python's ecosystem makes integration simple: **Streamlit** for interactive web UI, **`google-genai`** for Gemini API, **`sqlite3`** for local persistence, **Altair** for visualizations, and **ReportLab** for PDF reports.
- It is widely readable, fast to iterate on, and ideal for analyzing Python source code directly.

---

### 3. What is AST (Abstract Syntax Tree)?
An **AST** is a tree representation of Python source code produced by `ast.parse()`. Unlike plain text or regex search, an AST understands grammar and structure — distinguishing actual function definitions, classes, loops, conditionals, imports, `try` blocks, bare `except` clauses, mutable default arguments, and `eval`/`exec` calls without getting fooled by strings or comments.

---

### 4. How does code authorship detection work?
CodeAuth AI combines **two complementary signals**:
1. **Local static heuristics** (`services/authorship_detector.py`): coding style metrics (line/comment/blank ratios, `snake_case` vs `camelCase`), human-associated indicators (informal `TODO`/`FIXME`/`temp` comments, debug `print()` calls, short variable names, spacing quirks), and AI-associated indicators (descriptive step comments, type hints, docstrings, structured `try/except` blocks).
2. **Gemini AI qualitative analysis**: evaluates naming consistency, organization, abstraction, and style patterns holistically alongside the static features and returns structured JSON.

---

### 5. How are human and AI likelihoods calculated?
Gemini returns estimated `human_likelihood` and `ai_likelihood` values. `normalize_scores()` clamps both to `[0, 100]` and scales them so they always sum to exactly `100%`. Classification thresholds are:
- `AI >= 65%` → **Likely AI-generated**
- `Human >= 65%` → **Likely Human-written**
- Otherwise → **Mixed / Uncertain**

If Gemini is unavailable, `build_fallback_authorship()` computes a bounded heuristic score (`25%–75%`) purely from the local indicators and clearly marks the estimate as fallback mode.

---

### 6. Why did you integrate Gemini?
Static analysis excels at exact structural rules (line lengths, AST nodes, duplicate blocks, bare `except`), while **Gemini** provides semantic reasoning: explaining *why* a pattern looks human- or AI-influenced, offering beginner-friendly refactoring tips, identifying strengths, and suggesting Python best practices tailored to the exact snippet.

---

### 7. What is the difference between static analysis and AI analysis?
| Aspect | Static Analysis | AI Analysis (Gemini) |
| --- | --- | --- |
| Method | Deterministic AST, regex, counters | Probabilistic LLM reasoning |
| Speed | Milliseconds, offline | ~1–4 seconds, requires internet & API key |
| Reliability | 100% repeatable & never hallucinates | Non-deterministic; can fail on timeouts/quotas |
| Best for | Exact metrics, duplication, syntax, rules | Style nuance, readability advice, explanations |

Combining both gives CodeAuth AI speed, transparency, and graceful degradation.

---

### 8. How does your application handle API failures?
- Requests use bounded timeouts (`GEMINI_TIMEOUT_MS=25000`) and capped retries (`attempts=2` on transient `429/500/502/503` errors) so the UI never hangs indefinitely.
- The two Gemini calls run **concurrently** in a `ThreadPoolExecutor(max_workers=2)` with independent `try/except` blocks.
- Large files are truncated before sending to Gemini while full static AST analysis still completes locally.
- If Gemini fails, users still see all static quality metrics, local authorship indicators, fallback estimates, and a clear explanation of the error.

---

### 9. Why did you use SQLite?
- Built directly into Python's standard library (`sqlite3`) — zero server setup or external credentials needed.
- Stores structured metrics (`timestamp`, `source_name`, `human_likelihood`, `ai_likelihood`, `quality_score`) alongside `full_result_json` in a single portable file (`codeauth_history.db`).
- Parameterized queries protect against SQL injection and support instant listing, full-report reload, single-entry deletion, and clearing history.

---

### 10. What are the limitations of AI-code detection?
- No automated detector can **prove** authorship — clean human code often looks like AI code, and edited AI code looks human or mixed.
- Short snippets carry weak signal.
- Prompts/models evolve over time, so static style indicators drift.
- That is why CodeAuth AI explicitly frames percentages as **probabilistic heuristic estimates**, includes an explicit disclaimer on both UI and PDF reports, and pairs authorship with objective code quality analysis.
