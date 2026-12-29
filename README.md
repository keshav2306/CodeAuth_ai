# CodeAuth AI

**AI-Powered Code Authorship & Quality Analysis Platform**

CodeAuth AI is an interactive Streamlit web application that analyzes Python source code for probabilistic authorship indicators (human vs. AI vs. mixed), objective static code quality metrics, Gemini AI improvement recommendations, persistent SQLite analysis history, and downloadable PDF reports.

---

## 1. Project Overview

With generative AI tools widely used in software development and coursework, reviewing Python code now requires both **quality auditing** and **contextual awareness of coding style**. CodeAuth AI combines deterministic Python AST analysis with Google Gemini AI reasoning inside a clean, dashboard-style web platform.

## 2. Problem Statement

- Educators, mentors, and developers lack a single tool that inspects both **authorship indicators** and **code quality** for Python files.
- Static linters catch syntax or style issues but cannot provide tailored, beginner-friendly refactoring explanations.
- Manual reviews rarely keep structured history or generate shareable PDF reports.

## 3. Objectives

1. Provide transparent, probabilistic estimates of human-written vs. AI-generated likelihood (never framed as proof).
2. Score Python code quality objectively across readability, naming conventions, duplication, and error-prone patterns.
3. Deliver practical refactoring and best-practice guidance powered by Gemini AI.
4. Keep static analysis fully functional even when the Gemini API is unavailable or slow.
5. Persist every completed analysis in SQLite and support one-click PDF report downloads.

## 4. Features

- **Modern Dashboard Layout**: Sidebar navigation across **Dashboard**, **Analyze Code**, and **Analysis History** with live database status and model badge.
- **Dual Code Input**: Paste Python code directly or upload any UTF-8 `.py` file.
- **Live Progress Feedback**: Real-time progress bar and expandable stage checklist (`st.status`) replacing indefinite spinners.
- **Graphical Visualizations**: Interactive Altair authorship donut chart, quality score breakdown bar chart, and history trend line chart.
- **Authorship Analysis**: Human vs. AI percentages, classification badge, local heuristic indicators, Gemini observations, and coding style metrics.
- **Static Code Quality Report**:
  - Readability score (30%) — line lengths (>88 chars), comment lines, blank ratio
  - Naming conventions (25%) — `snake_case`, `camelCase`, `PascalCase`, single-char names
  - Code duplication (20%) — repeated 3-line normalized blocks
  - Error-prone patterns (25%) — bare `except`, broad `Exception`, mutable defaults, `eval`/`exec`, `global`
  - O(N) optimization hints — nested loops and duplicate function definitions
- **Gemini AI Recommendations**: Structured assessment, strengths, improvements, optimizations, and best practices (with safe fallback on API failure).
- **Downloadable PDF Reports**: Professionally formatted 13-section ReportLab PDF export with header banner, summary cards, vector bars, and disclaimer (available both on live reports and saved history entries).
- **SQLite Analysis History**: Automatically saves runs with timestamps, percentages, quality scores, full report JSON, single-entry delete, and confirmation-guarded Clear All History.

## 5. Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend & Charts | Streamlit, Altair, Pandas |
| Analysis Engine | Python 3.11+, `ast`, `re`, `collections`, `ThreadPoolExecutor` |
| AI Integration | `google-genai` SDK (`gemini-3.5-flash-lite` default, JSON mode) |
| Database | SQLite (`sqlite3` built-in) |
| PDF Generation | ReportLab |
| Configuration | `python-dotenv` |
| Testing | `unittest.mock`, Streamlit `AppTest`, `evaluate.py` |

## 6. Project Architecture

```text
                CODEAUTH AI
                     |
               STREAMLIT UI
                     |
             CODE INPUT SYSTEM
               /           \
         Paste Code     Upload .py
               \           /
               CODE ANALYZER
                     |
            PYTHON PREPROCESSING
                     |
           AST + PATTERN DETECTION
                     |
              STATIC ANALYSIS
               /           \
       AUTHORSHIP         QUALITY
        ANALYSIS          ANALYSIS
           |                 |
       GEMINI API        GEMINI API   (Concurrent, 25s timeout, safe fallback)
           |                 |
           -------------------
                     |
              COMBINED REPORT
                     |
         -------------------------
         |           |           |
     Dashboard    SQLite     PDF Report
                     |
              Analysis History
```

## 7. Folder Structure

```text
CodeAuth_AI/
├── app.py                        # Streamlit Dashboard, Analyze Code & History UI
├── analyzer.py                   # Main analysis pipeline (concurrent Gemini + progress callbacks)
├── database.py                   # SQLite persistence layer (CRUD for analysis_history)
├── detector.py                   # Regex pattern detection
├── quality_checker.py            # Basic structural complexity metrics
├── evaluate.py                   # Phase 11 system test suite & dataset evaluator
├── test_api.py                   # Quick Gemini connectivity & analysis check
├── requirements.txt              # Python package dependencies
├── .env.example                  # Environment variable template (copy to .env)
├── .gitignore                    # Excludes .env, virtualenvs, cache & *.db files
├── services/
│   ├── __init__.py
│   ├── gemini_client.py          # Gemini SDK wrapper (timeout, retries, JSON mode, truncation)
│   ├── authorship_detector.py    # Local heuristics + Gemini authorship analysis + fallback
│   ├── quality_analyzer.py       # Static AST quality checks + Gemini recommendations
│   └── report_generator.py       # ReportLab 13-section PDF generator
├── dataset/                      # 6-sample labeled evaluation set (human, ai, mixed)
├── demo_samples/                 # 3 live demonstration scripts (Human, AI, Mixed)
└── docs/
    ├── INTERVIEW_QA.md           # Answers to 10 core interview/viva questions
    ├── CodeAuth_AI_Presentation.pptx  # 15-slide final presentation deck
    ├── evaluation_results.json   # Real measured output from evaluate.py
    └── sample_report.pdf         # Example generated PDF report
```

## 8. Installation

```bash
git clone <your-repo-url>
cd CodeAuth_AI

python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

## 9. Gemini API Configuration

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and add your real Gemini API key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   GEMINI_TIMEOUT_MS=25000
   ```
3. Never commit `.env` — it is already excluded in `.gitignore`.

## 10. How to Run

Start the Streamlit web application:

```bash
streamlit run app.py
```

Run the quick API check:

```bash
python test_api.py
```

Run the full system test suite and evaluation dataset (Phase 11):

```bash
python evaluate.py
```

## 11. Sample Outputs

Measured output from running `python evaluate.py` (`gemini-3.5-flash-lite`):

- **System Test Suite**: **9 / 9 passed** (API connectivity `0.71s`, end-to-end analysis `3.74s`, empty input validation, syntax error reporting, Gemini outage fallback, SQLite CRUD, large 2,399-line file `4.91s`, PDF generation `6,690` bytes, Streamlit UI across all 3 pages).
- **6-Sample Behavioral Evaluation Dataset**:

| Sample File | Expected | Human % | AI % | Predicted Classification | Quality | Runtime |
| --- | --- | --- | --- | --- | --- | --- |
| `human_written_1.py` | human | 85% | 15% | Likely Human-written | 96/100 | 1.54s |
| `human_written_2.py` | human | 85% | 15% | Likely Human-written | 100/100 | 5.04s |
| `ai_generated_1.py` | ai | 25% | 75% | Likely AI-generated | 99/100 | 1.47s |
| `ai_generated_2.py` | ai | 20% | 80% | Likely AI-generated | 100/100 | 4.52s |
| `mixed_origin_1.py` | mixed | 60% | 40% | Mixed / Uncertain | 96/100 | 1.52s |
| `mixed_origin_2.py` | mixed | 40% | 60% | Mixed / Uncertain | 94/100 | 2.05s |

> **Demo PDF**: See [`docs/sample_report.pdf`](docs/sample_report.pdf) for a real generated report.  
> **Presentation Deck**: See [`docs/CodeAuth_AI_Presentation.pptx`](docs/CodeAuth_AI_Presentation.pptx) (15 slides).  
> **Interview Guide**: See [`docs/INTERVIEW_QA.md`](docs/INTERVIEW_QA.md).

## 12. Limitations

- Authorship likelihood percentages are **experimental heuristic estimates**, not definitive proof of human or AI origin.
- The 6-sample evaluation verifies behavioral trends only and does **not** establish statistical detection accuracy.
- Well-structured human code with docstrings and type hints can overlap with AI-style signals, and very short snippets carry weak evidence.
- Currently supports Python source code only (uses Python's built-in `ast` module).
- Gemini AI insights require internet access and a valid API key (local static analysis works offline).

## 13. Future Scope

- Multi-language support (Java, JavaScript, TypeScript, C++) using Tree-sitter parsers.
- Calibrated ML classifier trained on a larger verified multi-author benchmark dataset.
- GitHub repository and multi-file project scanning with file-level heatmaps.
- Automated refactoring diffs and unit-test generation.
- Cloud database backend (PostgreSQL) and user authentication for institutional deployments.
