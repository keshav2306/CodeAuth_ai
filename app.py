from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

from analyzer import analyze_code
from database import (
    clear_analysis_history,
    delete_analysis,
    get_analysis_by_id,
    get_analysis_history,
    save_analysis,
    verify_connection,
)
from services.gemini_client import get_model_name
from services.report_generator import generate_pdf_report


MAX_PREVIEW_LINES = 200


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CodeAuth AI — Code Analysis Platform",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==========================================
# CUSTOM STYLING (THEME-SAFE)
# ==========================================

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
    }
    .ca-hero {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #312E81 100%);
        border: 1px solid rgba(99, 102, 241, 0.35);
        border-radius: 16px;
        padding: 1.75rem 2rem;
        margin-bottom: 1.25rem;
        color: #F8FAFC;
    }
    .ca-hero h1 {
        margin: 0 0 0.35rem 0;
        font-size: 2.05rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #FFFFFF;
    }
    .ca-hero p {
        margin: 0;
        font-size: 1.02rem;
        color: #CBD5E1;
    }
    .ca-badge {
        display: inline-block;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(99, 102, 241, 0.22);
        border: 1px solid rgba(129, 140, 248, 0.45);
        color: #E0E7FF;
        margin-bottom: 0.6rem;
    }
    .ca-card {
        border: 1px solid rgba(148, 163, 184, 0.28);
        border-radius: 12px;
        padding: 1rem 1.15rem;
        background: rgba(148, 163, 184, 0.06);
        margin-bottom: 0.75rem;
    }
    .ca-card h4 {
        margin: 0 0 0.35rem 0;
        font-size: 0.96rem;
        font-weight: 650;
    }
    .ca-card p {
        margin: 0;
        font-size: 0.88rem;
        opacity: 0.85;
    }
    .ca-pill-human {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.82rem;
        background: rgba(13, 148, 136, 0.16);
        color: #0D9488;
        border: 1px solid rgba(13, 148, 136, 0.4);
    }
    .ca-pill-ai {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.82rem;
        background: rgba(225, 29, 72, 0.14);
        color: #E11D48;
        border: 1px solid rgba(225, 29, 72, 0.38);
    }
    .ca-pill-mixed {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.82rem;
        background: rgba(217, 119, 6, 0.15);
        color: #D97706;
        border: 1px solid rgba(217, 119, 6, 0.4);
    }
    .ca-sidebar-brand {
        padding: 0.6rem 0.75rem;
        border-radius: 10px;
        background: linear-gradient(135deg, #1E293B 0%, #312E81 100%);
        color: #F8FAFC;
        margin-bottom: 0.8rem;
    }
    .ca-sidebar-brand h2 {
        margin: 0;
        font-size: 1.25rem;
        color: #FFFFFF;
    }
    .ca-sidebar-brand p {
        margin: 0.15rem 0 0 0;
        font-size: 0.78rem;
        color: #CBD5E1;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# HELPER FUNCTIONS & CHARTS
# ==========================================

def clamp_progress(value):
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        numeric = 0.0
    return max(0.0, min(1.0, numeric))


def classification_badge(label):
    lowered = str(label).lower()
    if "ai" in lowered:
        css = "ca-pill-ai"
    elif "human" in lowered:
        css = "ca-pill-human"
    else:
        css = "ca-pill-mixed"
    return f'<span class="{css}">{label}</span>'


def make_authorship_donut(human_pct, ai_pct):
    df = pd.DataFrame(
        {
            "Origin": ["Human-written", "AI-generated"],
            "Percentage": [float(human_pct), float(ai_pct)],
        }
    )
    return (
        alt.Chart(df)
        .mark_arc(innerRadius=58, outerRadius=95, padAngle=0.02)
        .encode(
            theta=alt.Theta("Percentage:Q"),
            color=alt.Color(
                "Origin:N",
                scale=alt.Scale(
                    domain=["Human-written", "AI-generated"],
                    range=["#0D9488", "#E11D48"],
                ),
                legend=alt.Legend(orient="bottom", title=None),
            ),
            tooltip=[
                alt.Tooltip("Origin:N"),
                alt.Tooltip("Percentage:Q", format=".0f", title="Likelihood (%)"),
            ],
        )
        .properties(height=250)
    )


def make_quality_bar_chart(quality):
    readability_score = quality.get("readability", {}).get("readability_score", 0)
    naming_score = quality.get("naming_conventions", {}).get("naming_score", 0)
    dup_score = max(
        0, 100 - quality.get("code_duplication", {}).get("duplicate_count", 0) * 15
    )
    error_score = max(
        0, 100 - quality.get("error_prone_patterns", {}).get("issue_count", 0) * 15
    )
    overall_score = quality.get("overall_quality_score", 0)

    df = pd.DataFrame(
        {
            "Category": [
                "Overall",
                "Readability",
                "Naming",
                "Duplication",
                "Error Safety",
            ],
            "Score": [
                overall_score,
                readability_score,
                naming_score,
                dup_score,
                error_score,
            ],
        }
    )
    order = ["Overall", "Readability", "Naming", "Duplication", "Error Safety"]
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6)
        .encode(
            x=alt.X("Score:Q", scale=alt.Scale(domain=[0, 100]), title="Score (0–100)"),
            y=alt.Y("Category:N", sort=order, title=None),
            color=alt.Color(
                "Score:Q",
                scale=alt.Scale(
                    domain=[0, 50, 75, 100],
                    range=["#E11D48", "#D97706", "#0D9488", "#4F46E5"],
                ),
                legend=None,
            ),
            tooltip=["Category:N", alt.Tooltip("Score:Q", title="Score /100")],
        )
        .properties(height=250)
    )


def make_history_trend_chart(history_rows):
    ordered = list(reversed(history_rows[:30]))
    df = pd.DataFrame(
        [
            {
                "Run": f"#{row['id']}",
                "Order": idx,
                "Quality Score": float(row["quality_score"]),
                "AI Likelihood (%)": float(row["ai_likelihood"]),
                "Source": row["source_name"],
            }
            for idx, row in enumerate(ordered, start=1)
        ]
    )
    melted = df.melt(
        id_vars=["Run", "Order", "Source"],
        value_vars=["Quality Score", "AI Likelihood (%)"],
        var_name="Metric",
        value_name="Value",
    )
    return (
        alt.Chart(melted)
        .mark_line(point=True, strokeWidth=2.5)
        .encode(
            x=alt.X("Run:N", sort=list(df["Run"]), title="Analysis Entry"),
            y=alt.Y("Value:Q", scale=alt.Scale(domain=[0, 100]), title="Score / %"),
            color=alt.Color(
                "Metric:N",
                scale=alt.Scale(
                    domain=["Quality Score", "AI Likelihood (%)"],
                    range=["#4F46E5", "#E11D48"],
                ),
                legend=alt.Legend(orient="bottom", title=None),
            ),
            tooltip=["Run:N", "Source:N", "Metric:N", "Value:Q"],
        )
        .properties(height=260)
    )


def render_code_preview(code, title="Code Preview"):
    lines = code.splitlines()
    st.subheader(title)
    if len(lines) > MAX_PREVIEW_LINES:
        preview = "\n".join(lines[:MAX_PREVIEW_LINES])
        st.caption(
            f"Showing first {MAX_PREVIEW_LINES} of {len(lines)} lines. "
            "Static AST analysis covers the entire file."
        )
        st.code(preview, language="python")
    else:
        st.code(code, language="python")


def render_pdf_download_button(
    result,
    source_name="Pasted code",
    analysis_timestamp=None,
    key_suffix="live",
):
    safe_ts = (analysis_timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")).replace(
        " ", "_"
    ).replace(":", "")
    filename = f"CodeAuth_AI_Report_{safe_ts}.pdf"
    try:
        pdf_bytes = generate_pdf_report(
            result,
            source_name=source_name,
            analysis_timestamp=analysis_timestamp,
        )
        st.download_button(
            label="📄 Download PDF Report",
            data=pdf_bytes,
            file_name=filename,
            mime="application/pdf",
            type="primary",
            key=f"download_pdf_{key_suffix}",
        )
    except Exception as error:
        st.error(f"Could not generate PDF report: {error}")


def render_analysis_report(
    result,
    source_name="Pasted code",
    analysis_timestamp=None,
    key_suffix="live",
):
    authorship = result.get("authorship", {})
    quality = result.get("quality", {})
    authorship_status = result.get("authorship_status", "Success")

    human_pct = authorship.get("human_likelihood", 50)
    ai_pct = authorship.get("ai_likelihood", 50)
    auth_class = authorship.get("classification", "Mixed / Uncertain")
    overall_score = quality.get("overall_quality_score", 0)
    quality_class = quality.get("quality_classification", "Unknown")

    st.divider()
    header_col, dl_col = st.columns([3, 1])
    with header_col:
        st.subheader("Analysis Report")
        meta_parts = [f"Source: **{source_name}**"]
        if analysis_timestamp:
            meta_parts.append(f"Date: **{analysis_timestamp}**")
        if result.get("elapsed_seconds") is not None:
            meta_parts.append(f"Runtime: **{result['elapsed_seconds']:.2f}s**")
        st.caption("  •  ".join(meta_parts))
    with dl_col:
        render_pdf_download_button(
            result,
            source_name=source_name,
            analysis_timestamp=analysis_timestamp,
            key_suffix=key_suffix,
        )

    if result.get("truncated_for_ai"):
        st.info(
            "Large file detected: static AST analysis covered the entire file, "
            "while the snippet sent to Gemini was truncated for speed and token limits."
        )

    # Top KPI Strip
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Human-written Likelihood", f"{human_pct}%")
    k2.metric("AI-generated Likelihood", f"{ai_pct}%")
    k3.metric("Overall Quality Score", f"{overall_score}/100")
    k4.metric("Quality Rating", quality_class)

    tab_overview, tab_auth, tab_quality, tab_gemini, tab_tech = st.tabs(
        [
            "📈 Overview & Charts",
            "🕵️ Authorship Analysis",
            "🛠️ Code Quality",
            "✨ Gemini Recommendations",
            "⚙️ Technical Details",
        ]
    )

    # ---- Tab 1: Overview & Charts ----
    with tab_overview:
        c_left, c_right = st.columns(2)
        with c_left:
            st.markdown("#### Authorship Likelihood Distribution")
            st.altair_chart(
                make_authorship_donut(human_pct, ai_pct),
                width="stretch",
            )
            st.markdown(
                f"Classification: {classification_badge(auth_class)}",
                unsafe_allow_html=True,
            )
        with c_right:
            st.markdown("#### Code Quality Score Breakdown")
            st.altair_chart(
                make_quality_bar_chart(quality),
                width="stretch",
            )
            st.caption(
                "Scores combine Readability (30%), Naming (25%), "
                "Duplication (20%), and Error Safety (25%)."
            )

        st.markdown("#### Executive Summary")
        st.info(authorship.get("explanation", "No explanation available."))

    # ---- Tab 2: Authorship Analysis ----
    with tab_auth:
        if authorship_status == "Failed":
            st.warning(
                "Gemini authorship analysis was unavailable. Showing local "
                "heuristic indicators instead."
            )
            if result.get("authorship_error"):
                st.caption(f"Reason: {result['authorship_error']}")

        st.markdown(
            f"### Authorship Classification: {classification_badge(auth_class)}",
            unsafe_allow_html=True,
        )
        st.write(authorship.get("explanation", ""))

        p1, p2 = st.columns(2)
        with p1:
            st.write(f"**Human likelihood:** {human_pct}%")
            st.progress(clamp_progress(human_pct / 100))
        with p2:
            st.write(f"**AI likelihood:** {ai_pct}%")
            st.progress(clamp_progress(ai_pct / 100))

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### Human-associated Indicators")
            human_ind = authorship.get("human_indicators", [])
            if human_ind:
                for item in human_ind:
                    st.write("•", item)
            else:
                st.write("No strong human-associated heuristic indicators found.")

            st.markdown("#### Human Observations")
            human_obs = authorship.get("human_observations", [])
            if human_obs:
                for item in human_obs:
                    st.write("•", item)
            else:
                st.write("No specific human-style observations returned.")

        with col2:
            st.markdown("#### AI-associated Indicators")
            ai_ind = authorship.get("ai_indicators", [])
            if ai_ind:
                for item in ai_ind:
                    st.write("•", item)
            else:
                st.write("No strong AI-associated heuristic indicators found.")

            st.markdown("#### AI Observations")
            ai_obs = authorship.get("ai_observations", [])
            if ai_obs:
                for item in ai_obs:
                    st.write("•", item)
            else:
                st.write("No specific AI-style observations returned.")

        with st.expander("Coding Style Metrics"):
            st.json(authorship.get("coding_style", {}))

        st.warning(
            "Authorship estimates are probabilistic indicators, not definitive "
            "proof of whether code was written by a human or AI."
        )

    # ---- Tab 3: Code Quality Analysis ----
    with tab_quality:
        q1, q2 = st.columns(2)
        q1.metric("Overall Quality Score", f"{overall_score}/100")
        q2.metric("Quality Classification", quality_class)
        st.progress(clamp_progress(overall_score / 100))

        st.divider()
        st.markdown("#### 1. Readability Analysis")
        readability = quality.get("readability", {})
        rc1, rc2, rc3, rc4 = st.columns(4)
        rc1.metric("Readability Score", f'{readability.get("readability_score", 0)}/100')
        rc2.metric("Total Lines", readability.get("total_lines", 0))
        rc3.metric("Comment Lines", readability.get("comment_lines", 0))
        rc4.metric("Long Lines (>88)", readability.get("long_line_count", 0))

        long_lines = readability.get("long_lines", [])
        if long_lines:
            st.warning("Long lines detected:")
            if readability.get("long_line_count", 0) > len(long_lines):
                st.caption(
                    f"Showing first {len(long_lines)} of "
                    f"{readability['long_line_count']} long lines."
                )
            st.json(long_lines)
        else:
            st.success("No excessively long lines detected.")

        st.divider()
        st.markdown("#### 2. Naming Convention Analysis")
        naming = quality.get("naming_conventions", {})
        st.metric("Naming Score", f'{naming.get("naming_score", 0)}/100')
        st.json(naming.get("naming_counts", {}))
        if naming.get("issues"):
            for issue in naming["issues"]:
                st.warning(issue)
        else:
            st.success("No major naming convention issues detected.")

        st.divider()
        st.markdown("#### 3. Code Duplication Detection")
        duplication = quality.get("code_duplication", {})
        st.metric("Duplicate Blocks", duplication.get("duplicate_count", 0))
        if duplication.get("duplicate_blocks"):
            st.json(duplication["duplicate_blocks"])
        else:
            st.success("No repeated three-line blocks detected.")

        st.divider()
        st.markdown("#### 4. Error-Prone Pattern Detection")
        errors = quality.get("error_prone_patterns", {})
        st.metric("Potential Issues", errors.get("issue_count", 0))
        if errors.get("issues"):
            for issue in errors["issues"]:
                st.warning(issue)
        else:
            st.success("No targeted error-prone patterns detected.")

        st.divider()
        st.markdown("#### 5. Optimization Suggestions")
        optimization = quality.get("optimization_suggestions", [])
        if optimization:
            for suggestion in optimization:
                st.write("💡", suggestion)
        else:
            st.success("No obvious optimization suggestions from static checks.")

    # ---- Tab 4: Gemini Recommendations ----
    with tab_gemini:
        gemini = quality.get("gemini_recommendations", {})
        if quality.get("gemini_status") == "Success":
            st.success("Gemini AI recommendations generated successfully.")
            st.markdown("#### Overall Assessment")
            st.write(gemini.get("overall_assessment", "No assessment available."))

            gc1, gc2 = st.columns(2)
            with gc1:
                st.markdown("#### ✅ Strengths")
                for item in gemini.get("strengths", []):
                    st.write("•", item)

                st.markdown("#### ⚡ Optimization Recommendations")
                for item in gemini.get("optimization_recommendations", []):
                    st.write("•", item)

            with gc2:
                st.markdown("#### 🔧 Improvements")
                for item in gemini.get("improvements", []):
                    st.write("•", item)

                st.markdown("#### 📌 Best Practices")
                for item in gemini.get("best_practices", []):
                    st.write("•", item)
        else:
            st.warning(
                "Static quality analysis completed, "
                "but Gemini recommendations are unavailable."
            )
            st.write(gemini.get("error", "Unknown Gemini error"))

    # ---- Tab 5: Technical Details ----
    with tab_tech:
        tc1, tc2 = st.columns(2)
        with tc1:
            st.markdown("#### Code Structure (AST)")
            st.json(result.get("structure", {}))
            st.markdown("#### Regex Pattern Detection")
            st.json(result.get("patterns", {}))
        with tc2:
            st.markdown("#### Code Complexity")
            st.json(result.get("complexity", {}))
            st.markdown("#### Code Preprocessing")
            st.json(result.get("preprocessing", {}))

    st.divider()
    st.caption(
        "⚠️ Disclaimer: CodeAuth AI provides experimental authorship estimates "
        "and static code quality assessments. These heuristic scores are not "
        "definitive proof of authorship, security, or correctness. Always review "
        "code manually before using it in production."
    )


# ==========================================
# DATABASE INIT & SIDEBAR NAVIGATION
# ==========================================

db_ok = False
db_error = None
saved_history = []

try:
    verify_connection()
    saved_history = get_analysis_history(limit=200)
    db_ok = True
except Exception as error:
    db_error = str(error)

st.sidebar.markdown(
    """
    <div class="ca-sidebar-brand">
        <h2>🔍 CodeAuth AI</h2>
        <p>Authorship &amp; Quality Platform</p>
    </div>
    """,
    unsafe_allow_html=True,
)

nav_options = ["Dashboard", "Analyze Code", "Analysis History"]
default_page = st.session_state.get("active_page", "Dashboard")
if default_page not in nav_options:
    default_page = "Dashboard"

page = st.sidebar.radio(
    "Navigation",
    nav_options,
    index=nav_options.index(default_page),
)
st.session_state["active_page"] = page

st.sidebar.divider()
st.sidebar.markdown("**System Status**")
if db_ok:
    st.sidebar.success(f"SQLite Connected • {len(saved_history)} saved")
else:
    st.sidebar.error("SQLite Unavailable")
    st.sidebar.caption(db_error)

st.sidebar.info(f"Model: `{get_model_name()}`")


# ==========================================
# PAGE 1: DASHBOARD
# ==========================================

if page == "Dashboard":
    st.markdown(
        """
        <div class="ca-hero">
            <span class="ca-badge">AI-Powered Code Analysis Platform</span>
            <h1>CodeAuth AI</h1>
            <p>
                Analyze Python code for authorship likelihood, readability,
                naming conventions, duplication, error-prone patterns, and
                Gemini AI recommendations — with downloadable PDF reports.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    total_runs = len(saved_history)
    avg_quality = (
        round(sum(r["quality_score"] for r in saved_history) / total_runs, 1)
        if total_runs
        else 0.0
    )
    avg_ai = (
        round(sum(r["ai_likelihood"] for r in saved_history) / total_runs, 1)
        if total_runs
        else 0.0
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Analyses", total_runs)
    m2.metric("Avg Quality Score", f"{avg_quality}/100" if total_runs else "—")
    m3.metric("Avg AI Likelihood", f"{avg_ai}%" if total_runs else "—")
    m4.metric("Database Status", "Online" if db_ok else "Offline")

    st.divider()
    st.subheader("Platform Workflow")
    w1, w2, w3, w4 = st.columns(4)
    with w1:
        st.markdown(
            """
            <div class="ca-card">
                <h4>1. Paste or Upload</h4>
                <p>Paste Python source code directly or upload any UTF-8 <code>.py</code> file.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with w2:
        st.markdown(
            """
            <div class="ca-card">
                <h4>2. Static + AST Engine</h4>
                <p>Instant readability, naming, duplication, complexity, and bug-pattern checks.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with w3:
        st.markdown(
            """
            <div class="ca-card">
                <h4>3. Gemini AI Insights</h4>
                <p>Concurrent authorship assessment and practical refactoring guidance.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with w4:
        st.markdown(
            """
            <div class="ca-card">
                <h4>4. History &amp; PDF Report</h4>
                <p>Auto-saved to SQLite history with one-click downloadable PDF reports.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    if saved_history:
        st.subheader("Recent Analysis Trends")
        st.altair_chart(make_history_trend_chart(saved_history), width="stretch")

        st.subheader("Latest Saved Reports")
        preview_rows = [
            {
                "ID": row["id"],
                "Timestamp": row["timestamp"],
                "Source": row["source_name"],
                "Human %": f'{round(row["human_likelihood"])}%',
                "AI %": f'{round(row["ai_likelihood"])}%',
                "Classification": row["authorship_classification"],
                "Quality": f'{round(row["quality_score"])}/100 ({row["quality_classification"]})',
            }
            for row in saved_history[:5]
        ]
        st.dataframe(preview_rows, width="stretch", hide_index=True)
    else:
        st.info(
            "No analyses saved yet. Select **Analyze Code** in the sidebar "
            "to run your first Python code analysis and generate a PDF report."
        )


# ==========================================
# PAGE 2: ANALYZE CODE
# ==========================================

elif page == "Analyze Code":
    st.markdown(
        """
        <div class="ca-hero">
            <span class="ca-badge">Static AST + Gemini AI</span>
            <h1>Analyze Python Code</h1>
            <p>Paste Python code or upload a <code>.py</code> file to generate authorship insights, quality scores, and a PDF report.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    input_tab_paste, input_tab_upload = st.tabs(["✍️ Paste Code", "📁 Upload .py File"])

    pasted_code = ""
    uploaded_code = ""
    uploaded_name = None
    upload_decode_error = None

    with input_tab_paste:
        pasted_code = st.text_area(
            "Paste your Python code here:",
            height=260,
            placeholder="def example(x):\n    return x * 2",
        )

    with input_tab_upload:
        uploaded_file = st.file_uploader(
            "Upload your Python file (.py)",
            type=["py"],
        )
        if uploaded_file is not None:
            try:
                uploaded_code = uploaded_file.getvalue().decode("utf-8-sig")
                uploaded_name = uploaded_file.name
                st.success(f"Loaded file: **{uploaded_name}**")
            except UnicodeDecodeError:
                upload_decode_error = (
                    "Could not decode the uploaded file as UTF-8 text. "
                    "Please upload a valid UTF-8 Python (.py) file."
                )
                st.error(upload_decode_error)

    # Prefer uploaded file if present, otherwise pasted code
    if uploaded_code:
        code_input = uploaded_code
        source_name = uploaded_name or "Uploaded file"
    else:
        code_input = pasted_code
        source_name = "Pasted code"

    if code_input:
        with st.expander("Preview Input Code", expanded=False):
            render_code_preview(code_input, title="Input Source")

    if st.button("🚀 Analyze Code", type="primary"):
        if upload_decode_error and not pasted_code.strip():
            st.session_state.pop("analysis_result", None)
            st.error(upload_decode_error)
        elif not code_input.strip():
            st.session_state.pop("analysis_result", None)
            st.warning("Please provide Python code by pasting or uploading a .py file.")
        else:
            progress_bar = st.progress(0.0, text="Starting analysis...")
            status_box = st.status("Running CodeAuth AI pipeline...", expanded=True)

            def update_progress(message, fraction):
                clamped = clamp_progress(fraction)
                progress_bar.progress(clamped, text=message)
                status_box.write(f"• {message}")

            try:
                result = analyze_code(
                    code_input,
                    progress_callback=update_progress,
                )

                if "error" in result:
                    st.session_state.pop("analysis_result", None)
                    status_box.update(
                        label="Analysis stopped due to an input error.",
                        state="error",
                        expanded=True,
                    )
                    error_text = result["error"]
                    if result.get("details"):
                        st.error(f"{error_text}: {result['details']}")
                    else:
                        st.error(error_text)
                    progress_bar.empty()
                else:
                    analysis_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    st.session_state["analysis_result"] = result
                    st.session_state["analysis_source"] = source_name
                    st.session_state["analysis_timestamp"] = analysis_ts

                    if db_ok:
                        try:
                            record_id = save_analysis(
                                code_input,
                                result,
                                source_name=source_name,
                            )
                            status_box.write(
                                f"• Saved to Analysis History (Entry #{record_id})."
                            )
                        except Exception as save_error:
                            st.warning(
                                "Analysis succeeded, but could not save to "
                                f"history database: {save_error}"
                            )

                    elapsed = result.get("elapsed_seconds", 0.0)
                    gemini_ok = (
                        result.get("quality", {}).get("gemini_status") == "Success"
                        and result.get("authorship_status") == "Success"
                    )
                    if gemini_ok:
                        status_box.update(
                            label=f"Analysis complete in {elapsed:.2f}s!",
                            state="complete",
                            expanded=False,
                        )
                        st.success(
                            f"Code analysis completed successfully in {elapsed:.2f}s!"
                        )
                    else:
                        status_box.update(
                            label=(
                                f"Static analysis complete in {elapsed:.2f}s "
                                "(some Gemini insights unavailable)."
                            ),
                            state="complete",
                            expanded=True,
                        )
                        st.info(
                            "Static analysis results are displayed below. "
                            "One or more Gemini requests could not complete."
                        )

            except Exception as error:
                st.session_state.pop("analysis_result", None)
                status_box.update(
                    label="Analysis failed unexpectedly.",
                    state="error",
                    expanded=True,
                )
                st.error(f"Analysis failed: {str(error)}")
                progress_bar.empty()

    if "analysis_result" in st.session_state:
        render_analysis_report(
            st.session_state["analysis_result"],
            source_name=st.session_state.get("analysis_source", source_name),
            analysis_timestamp=st.session_state.get("analysis_timestamp"),
            key_suffix="live",
        )


# ==========================================
# PAGE 3: ANALYSIS HISTORY
# ==========================================

elif page == "Analysis History":
    st.title("🕒 Analysis History")
    st.write(
        "Review trends, inspect previous full reports, export PDFs, or delete saved records."
    )
    st.divider()

    if not db_ok:
        st.error(f"Unable to connect to SQLite database: {db_error}")
    elif not saved_history:
        st.info(
            "No saved analyses yet. Run an analysis on the **Analyze Code** "
            "page to build your history."
        )
    else:
        total_runs = len(saved_history)
        avg_quality = round(
            sum(item["quality_score"] for item in saved_history) / total_runs,
            1,
        )
        avg_ai = round(
            sum(item["ai_likelihood"] for item in saved_history) / total_runs,
            1,
        )

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Analyses", total_runs)
        col2.metric("Average Quality Score", f"{avg_quality}/100")
        col3.metric("Average AI Likelihood", f"{avg_ai}%")

        st.subheader("Quality & AI Likelihood Trend")
        st.altair_chart(make_history_trend_chart(saved_history), width="stretch")

        st.subheader("Saved Analyses")
        table_rows = [
            {
                "ID": row["id"],
                "Timestamp": row["timestamp"],
                "Source": row["source_name"],
                "Lines": row["line_count"],
                "Human %": f'{round(row["human_likelihood"])}%',
                "AI %": f'{round(row["ai_likelihood"])}%',
                "Authorship": row["authorship_classification"],
                "Quality Score": f'{round(row["quality_score"])}/100',
                "Quality": row["quality_classification"],
                "Gemini": row["gemini_status"],
            }
            for row in saved_history
        ]
        st.dataframe(table_rows, width="stretch", hide_index=True)

        st.divider()
        st.subheader("Manage History")

        label_map = {
            row["id"]: (
                f"#{row['id']} — {row['timestamp']} | {row['source_name']} | "
                f"Quality {round(row['quality_score'])}/100 | "
                f"AI {round(row['ai_likelihood'])}%"
            )
            for row in saved_history
        }
        selected_id = st.selectbox(
            "Select an analysis entry to inspect, export, or delete:",
            options=list(label_map.keys()),
            format_func=lambda item_id: label_map[item_id],
        )

        col_del_one, col_del_all = st.columns([1, 2])
        with col_del_one:
            if st.button(f"Delete Entry #{selected_id}", type="secondary"):
                delete_analysis(selected_id)
                st.success(f"Deleted analysis entry #{selected_id}.")
                st.rerun()

        with col_del_all:
            confirm_clear = st.checkbox("Confirm clearing all analysis history")
            if st.button("Clear All History", disabled=not confirm_clear):
                removed = clear_analysis_history()
                st.success(f"Cleared {removed} saved analysis record(s).")
                st.rerun()

        selected_record = get_analysis_by_id(selected_id)
        if selected_record:
            st.divider()
            st.subheader(
                f"Report Details — Entry #{selected_record['id']} "
                f"({selected_record['timestamp']})"
            )
            with st.expander("View Analyzed Source Code", expanded=False):
                render_code_preview(
                    selected_record["code_snippet"],
                    title="Analyzed Code",
                )
            if selected_record["result"] is not None:
                render_analysis_report(
                    selected_record["result"],
                    source_name=selected_record["source_name"],
                    analysis_timestamp=selected_record["timestamp"],
                    key_suffix=f"history_{selected_record['id']}",
                )
            else:
                st.warning("Full report JSON for this record could not be parsed.")
