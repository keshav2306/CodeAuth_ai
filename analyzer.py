import ast
import time
from concurrent.futures import ThreadPoolExecutor

from detector import detect_patterns
from quality_checker import calculate_complexity

from services.authorship_detector import (
    analyze_authorship,
    analyze_local_authorship_features,
    build_fallback_authorship,
)
from services.quality_analyzer import (
    analyze_static_quality,
    get_gemini_recommendations,
)


# ==========================================
# STEP 1: CODE PREPROCESSING
# ==========================================

def preprocess_code(code):
    lines = code.splitlines()

    total_lines = len(lines)
    blank_lines = 0
    comment_lines = 0
    code_lines = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            blank_lines += 1
        elif stripped.startswith("#"):
            comment_lines += 1
        else:
            code_lines += 1

    return {
        "total_lines": total_lines,
        "blank_lines": blank_lines,
        "comment_lines": comment_lines,
        "code_lines": code_lines,
    }


# ==========================================
# STEP 2: CODE STRUCTURE ANALYSIS
# ==========================================

def analyze_structure(tree):
    structure = {
        "functions": 0,
        "classes": 0,
        "for_loops": 0,
        "while_loops": 0,
        "conditions": 0,
        "imports": 0,
        "try_blocks": 0,
        "return_statements": 0,
    }

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            structure["functions"] += 1
        elif isinstance(node, ast.ClassDef):
            structure["classes"] += 1
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            structure["for_loops"] += 1
        elif isinstance(node, ast.While):
            structure["while_loops"] += 1
        elif isinstance(node, ast.If):
            structure["conditions"] += 1
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            structure["imports"] += 1
        elif isinstance(node, ast.Try):
            structure["try_blocks"] += 1
        elif isinstance(node, ast.Return):
            structure["return_statements"] += 1

    return structure


def _report_progress(progress_callback, message, fraction):
    if callable(progress_callback):
        progress_callback(message, max(0.0, min(1.0, float(fraction))))


# ==========================================
# STEP 3: MAIN ANALYSIS FUNCTION
# ==========================================

def analyze_code(code, progress_callback=None):
    start_time = time.perf_counter()

    # Validate input
    _report_progress(progress_callback, "Validating Python code...", 0.05)

    if not isinstance(code, str) or not code.strip():
        return {"error": "Please provide valid Python code."}

    # Parse Python code (AST)
    try:
        tree = ast.parse(code)
    except SyntaxError as error:
        return {
            "error": "Invalid Python syntax",
            "details": str(error),
        }

    # Static analysis (runs locally, never blocked by Gemini)
    _report_progress(
        progress_callback,
        "Analyzing code structure, patterns, and complexity...",
        0.20,
    )
    preprocessing = preprocess_code(code)
    structure = analyze_structure(tree)
    patterns = detect_patterns(code)
    complexity = calculate_complexity(structure, preprocessing)

    _report_progress(
        progress_callback,
        "Running static code quality checks...",
        0.40,
    )
    quality = analyze_static_quality(code, tree=tree)
    if "error" in quality:
        return quality

    local_authorship = analyze_local_authorship_features(code)

    # Run both Gemini AI calls concurrently to cut total wait time roughly in half
    _report_progress(
        progress_callback,
        "Requesting Gemini AI quality & authorship insights...",
        0.60,
    )

    authorship_error = None

    with ThreadPoolExecutor(max_workers=2) as executor:
        quality_future = executor.submit(
            get_gemini_recommendations,
            code,
            quality["readability"],
            quality["naming_conventions"],
            quality["code_duplication"],
            quality["error_prone_patterns"],
            quality["optimization_suggestions"],
        )
        authorship_future = executor.submit(
            analyze_authorship,
            code,
            structure,
            patterns,
            complexity,
            local_authorship,
        )

        # Collect quality recommendations
        try:
            gemini_analysis = quality_future.result()
            gemini_status = "Success"
        except Exception as error:
            gemini_analysis = {
                "error": str(error),
                "overall_assessment": (
                    "Gemini recommendations temporarily unavailable."
                ),
            }
            gemini_status = "Failed"

        _report_progress(
            progress_callback,
            "Finalizing authorship analysis...",
            0.85,
        )

        # Collect authorship analysis (preserve local indicators if Gemini fails)
        try:
            authorship = authorship_future.result()
            authorship_status = "Success"
        except Exception as error:
            authorship_error = str(error)
            authorship = build_fallback_authorship(
                local_authorship,
                authorship_error,
            )
            authorship_status = "Failed"

    quality["gemini_recommendations"] = gemini_analysis
    quality["gemini_status"] = gemini_status

    elapsed_seconds = round(time.perf_counter() - start_time, 2)
    truncated_for_ai = bool(
        gemini_analysis.get("truncated_for_ai")
        or authorship.get("truncated_for_ai")
    )

    _report_progress(
        progress_callback,
        f"Analysis completed in {elapsed_seconds}s.",
        1.0,
    )

    return {
        "authorship": authorship,
        "authorship_status": authorship_status,
        "authorship_error": authorship_error,
        "quality": quality,
        "structure": structure,
        "complexity": complexity,
        "patterns": patterns,
        "preprocessing": preprocessing,
        "elapsed_seconds": elapsed_seconds,
        "truncated_for_ai": truncated_for_ai,
    }


# ==========================================
# STEP 4: LOCAL TESTING
# ==========================================

if __name__ == "__main__":
    sample_code = """
class Student:

    def __init__(self, name):
        self.name = name

    def display(self):
        for i in range(5):
            print(self.name)
"""

    result = analyze_code(sample_code)
    print("\nCODE ANALYSIS RESULT")
    print(result)
