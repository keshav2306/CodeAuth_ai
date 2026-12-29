"""Phase 11 verification & evaluation suite for CodeAuth AI.

Runs:
1. Automated test suite across all 8 evaluation categories:
   - Functional testing
   - API testing (live Gemini)
   - Input validation
   - Error handling (including simulated Gemini failure)
   - Database testing (SQLite CRUD)
   - UI testing (Streamlit AppTest)
   - Performance testing (including large file)
   - PDF testing (valid PDF generation & header check)
2. Authorship evaluation against the labeled sample dataset in dataset/.
"""

import json
import os
import sys
import tempfile
import time
from unittest.mock import patch

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_DIR)

import analyzer
import database
import services.authorship_detector as authorship_detector
import services.quality_analyzer as quality_analyzer
from services.gemini_client import get_model_name, test_gemini_connection
from services.report_generator import generate_pdf_report


def record(results, category, test_name, passed, detail=""):
    results.append(
        {
            "category": category,
            "test": test_name,
            "status": "PASS" if passed else "FAIL",
            "detail": detail,
        }
    )
    badge = "PASS" if passed else "FAIL"
    print(f"[{badge}] {category} | {test_name}" + (f" -> {detail}" if detail else ""))


def run_test_suite():
    test_results = []
    print("\n================ PHASE 11: SYSTEM TEST SUITE ================\n")

    # 1. API Testing
    t0 = time.perf_counter()
    try:
        reply = test_gemini_connection()
        api_ok = bool(reply and reply.strip())
        api_time = round(time.perf_counter() - t0, 2)
        record(
            test_results,
            "API testing",
            f"Gemini connectivity ({get_model_name()})",
            api_ok,
            f"reply={reply.strip()!r}, time={api_time}s",
        )
    except Exception as exc:
        record(test_results, "API testing", "Gemini connectivity", False, str(exc))

    # 2. Functional Testing
    sample = "def greet(name):\n    return f'Hello, {name}!'\nprint(greet('Bebo'))\n"
    t0 = time.perf_counter()
    func_res = analyzer.analyze_code(sample)
    func_time = round(time.perf_counter() - t0, 2)
    record(
        test_results,
        "Functional testing",
        "End-to-end analyze_code()",
        "error" not in func_res
        and func_res["quality"]["gemini_status"] == "Success"
        and func_res["authorship_status"] == "Success"
        and func_res["authorship"]["human_likelihood"]
        + func_res["authorship"]["ai_likelihood"]
        == 100,
        f"time={func_time}s, quality={func_res['quality']['overall_quality_score']}",
    )

    # 3. Input Validation
    empty_res = analyzer.analyze_code("   \n  ")
    syntax_res = analyzer.analyze_code("def bad(:\n    pass")
    record(
        test_results,
        "Input validation",
        "Empty input rejected cleanly",
        "error" in empty_res,
        empty_res.get("error", ""),
    )
    record(
        test_results,
        "Input validation",
        "Invalid Python syntax caught with details",
        syntax_res.get("error") == "Invalid Python syntax"
        and bool(syntax_res.get("details")),
        syntax_res.get("details", ""),
    )

    # 4. Error Handling (Gemini failure fallback)
    with patch.object(
        quality_analyzer,
        "generate_response",
        side_effect=RuntimeError("Simulated API outage"),
    ), patch.object(
        authorship_detector,
        "generate_response",
        side_effect=RuntimeError("Simulated API outage"),
    ):
        err_res = analyzer.analyze_code(
            "# TODO temp\nx = 1\nprint(x)\n"
        )
    record(
        test_results,
        "Error handling",
        "Static analysis survives Gemini failure",
        "error" not in err_res
        and err_res["quality"]["gemini_status"] == "Failed"
        and err_res["authorship_status"] == "Failed"
        and err_res["quality"]["overall_quality_score"] > 0
        and len(err_res["authorship"]["human_indicators"]) > 0,
        f"quality={err_res['quality']['overall_quality_score']}, local_human_ind={err_res['authorship']['human_indicators']}",
    )

    # 5. Database Testing
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_db = os.path.join(tmpdir, "eval_history.db")
        ok, _ = database.verify_connection(db_path=tmp_db)
        rec_id = database.save_analysis(
            sample, func_res, source_name="greet.py", db_path=tmp_db
        )
        rows = database.get_analysis_history(db_path=tmp_db)
        detail = database.get_analysis_by_id(rec_id, db_path=tmp_db)
        deleted = database.delete_analysis(rec_id, db_path=tmp_db)
        rows_after = database.get_analysis_history(db_path=tmp_db)
        record(
            test_results,
            "Database testing",
            "SQLite connect, save, query, load JSON, delete",
            ok
            and len(rows) == 1
            and detail is not None
            and detail["result"]["structure"]["functions"] == 1
            and deleted
            and len(rows_after) == 0,
            f"saved_id={rec_id}",
        )

    # 6. Performance Testing (large file ~2400 lines)
    large_code = "\n".join(
        f"def f_{i}(v_{i}):\n    r_{i} = v_{i} + {i}\n    return r_{i}\n"
        for i in range(600)
    )
    t0 = time.perf_counter()
    large_res = analyzer.analyze_code(large_code)
    large_time = round(time.perf_counter() - t0, 2)
    record(
        test_results,
        "Performance testing",
        "Large file (2,399 lines / 600 functions)",
        "error" not in large_res
        and large_res["structure"]["functions"] == 600
        and large_res["truncated_for_ai"] is True
        and large_time < 25.0,
        f"time={large_time}s, truncated={large_res['truncated_for_ai']}",
    )

    # 7. PDF Testing
    pdf_bytes = generate_pdf_report(
        func_res,
        source_name="greet.py",
        analysis_timestamp="2026-12-27 02:45:00",
    )
    sample_pdf_path = os.path.join(PROJECT_DIR, "docs", "sample_report.pdf")
    os.makedirs(os.path.dirname(sample_pdf_path), exist_ok=True)
    with open(sample_pdf_path, "wb") as f:
        f.write(pdf_bytes)
    record(
        test_results,
        "PDF testing",
        "PDF generated with valid header & size",
        pdf_bytes.startswith(b"%PDF-") and len(pdf_bytes) > 2000,
        f"size={len(pdf_bytes)} bytes, saved={os.path.relpath(sample_pdf_path, PROJECT_DIR)}",
    )

    # 8. UI Testing (Streamlit AppTest across all 3 pages)
    try:
        from streamlit.testing.v1 import AppTest

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = os.path.join(tmpdir, "ui_eval.db")
            with patch.object(database, "DB_PATH", tmp_db):
                at = AppTest.from_file(
                    os.path.join(PROJECT_DIR, "app.py"), default_timeout=30
                )
                at.run()
                ok_dash = not at.exception

                at.sidebar.radio[0].set_value("Analyze Code").run()
                ok_analyze_page = not at.exception

                at.text_area[0].set_value(sample).run()
                at.button[0].click().run()
                ok_run = (
                    not at.exception
                    and len(database.get_analysis_history(db_path=tmp_db)) == 1
                )

                at.sidebar.radio[0].set_value("Analysis History").run()
                ok_hist = not at.exception and len(at.dataframe) == 1

        record(
            test_results,
            "UI testing",
            "Dashboard, Analyze Code, Analysis History render cleanly",
            ok_dash and ok_analyze_page and ok_run and ok_hist,
            f"dash={ok_dash}, analyze={ok_analyze_page}, run={ok_run}, history={ok_hist}",
        )
    except Exception as exc:
        record(test_results, "UI testing", "Streamlit AppTest", False, str(exc))

    return test_results


def run_dataset_evaluation():
    print("\n================ PHASE 11: DATASET EVALUATION ================\n")
    manifest_path = os.path.join(PROJECT_DIR, "dataset", "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    eval_rows = []
    for entry in manifest:
        file_path = os.path.join(PROJECT_DIR, "dataset", entry["file"])
        with open(file_path, "r", encoding="utf-8") as f:
            code = f.read()

        res = analyzer.analyze_code(code)
        auth = res.get("authorship", {})
        qual = res.get("quality", {})
        row = {
            "file": entry["file"],
            "expected_label": entry["label"],
            "human_likelihood": auth.get("human_likelihood", 50),
            "ai_likelihood": auth.get("ai_likelihood", 50),
            "predicted_classification": auth.get("classification", "Unknown"),
            "quality_score": qual.get("overall_quality_score", 0),
            "quality_classification": qual.get("quality_classification", "Unknown"),
            "elapsed_seconds": res.get("elapsed_seconds", 0.0),
            "gemini_status": qual.get("gemini_status", "Unknown"),
            "authorship_status": res.get("authorship_status", "Unknown"),
        }
        eval_rows.append(row)
        print(
            f"{row['file']:20s} | expected={row['expected_label']:6s} | "
            f"human={row['human_likelihood']:3}% ai={row['ai_likelihood']:3}% | "
            f"{row['predicted_classification']:20s} | "
            f"Q={row['quality_score']:3}/100 | {row['elapsed_seconds']:.2f}s"
        )

    print(
        "\nNote: This small 6-sample evaluation checks behavioral trends only; "
        "heuristic likelihood percentages are NOT proven detection accuracy."
    )
    return eval_rows


if __name__ == "__main__":
    suite_results = run_test_suite()
    dataset_results = run_dataset_evaluation()

    out_path = os.path.join(PROJECT_DIR, "docs", "evaluation_results.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "model": get_model_name(),
                "test_suite": suite_results,
                "dataset_evaluation": dataset_results,
                "disclaimer": (
                    "Evaluation covers 6 representative samples for "
                    "behavioral demonstration, not statistical accuracy proof."
                ),
            },
            f,
            indent=2,
        )

    failed = [item for item in suite_results if item["status"] != "PASS"]
    print(f"\nSaved evaluation report to {out_path}")
    print(f"Summary: {len(suite_results) - len(failed)}/{len(suite_results)} tests passed.")
    if failed:
        raise SystemExit(1)
