"""
=========================================================
TenderIQ Compare Routes (Multi-Page Architecture)
=========================================================
"""

import json
import pymysql
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session
)

from backend.services.ai_summary_service import generate_ai_summary
from backend.services.analytics_service import generate_analytics_summary
from backend.services.chart_service import generate_chart_data
from backend.services.compare_service import compare_tenders
from backend.services.insight_service import generate_complete_insight
from backend.services.ranking_service import (
    get_highest_matching_clauses,
    get_highest_risk_clauses,
    get_lowest_matching_clauses,
    get_ranking_summary
)
from backend.services.recommendation_service import generate_recommendation_summary
from backend.services.report_service import generate_report
from backend.utils.db import get_connection
from backend.utils.redis_client import (
    get_cache,
    invalidate_dashboard_cache,
    set_cache
)
from backend.utils.ui_setup import (
    get_risk_badge,
    get_risk_class,
    get_risk_icon
)

compare_bp = Blueprint("compare", __name__)

REPORT_CACHE_TTL = 86400  # 24 hours


def _load_report_context(report_id: int, user_id: int):
    """
    Retrieve the full comparison payload for `report_id` from Redis first,
    falling back to MySQL (`comparison_reports.comparison_result`).
    """
    cache_key = f"compare:report:{user_id}:{report_id}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute(
            """
            SELECT cr.id,
                   cr.comparison_result,
                   t1.tender_name AS tender1,
                   t2.tender_name AS tender2
            FROM comparison_reports cr
            INNER JOIN tenders t1 ON cr.tender1_id = t1.id
            INNER JOIN tenders t2 ON cr.tender2_id = t2.id
            WHERE cr.id = %s
              AND cr.user_id = %s
            """,
            (report_id, user_id)
        )
        row = cursor.fetchone()
        if not row or not row.get("comparison_result"):
            return None

        payload = json.loads(row["comparison_result"])
        payload["report_id"] = row["id"]
        payload.setdefault("tender1", row["tender1"])
        payload.setdefault("tender2", row["tender2"])

        set_cache(cache_key, payload, ttl=REPORT_CACHE_TTL)
        return payload

    except Exception as e:
        print(f"[Compare Routes] Failed to load report {report_id}: {e}")
        return None

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# POST /compare -> Run Comparison, Persist & Redirect
# =========================================================

@compare_bp.route("/compare", methods=["POST"])
def compare():
    if "user_id" not in session:
        flash("Please login first.", "error")
        return redirect("/login")

    user_id = session["user_id"]
    selected = request.form.getlist("selected_tenders")

    if len(selected) != 2:
        flash("Please select exactly two tenders.", "error")
        return redirect("/dashboard")

    tender1_id, tender2_id = selected
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
        SELECT tender_name, extracted_text
        FROM tenders
        WHERE id = %s
        """

        cursor.execute(query, (tender1_id,))
        row1 = cursor.fetchone()
        if row1 is None:
            flash("First tender not found.", "error")
            return redirect("/dashboard")
        tender_name1, text1 = row1

        cursor.execute(query, (tender2_id,))
        row2 = cursor.fetchone()
        if row2 is None:
            flash("Second tender not found.", "error")
            return redirect("/dashboard")
        tender_name2, text2 = row2

    except Exception as e:
        flash(f"Database Error: {e}", "error")
        return redirect("/dashboard")

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    # -----------------------------------------
    # Run AI Comparison & Services
    # -----------------------------------------
    comparison = compare_tenders(text1, text2)
    similarity = comparison.get("similarity", 0)
    clause_results = comparison.get("clause_results", [])

    for clause in clause_results:
        risk = clause.get("risk", {})
        risk_level = risk.get("level", "Very Low Risk")
        clause["risk_badge"] = get_risk_badge(risk_level)
        clause["risk_icon"] = get_risk_icon(risk_level)
        clause["risk_class"] = get_risk_class(risk_level)

    highest_matches = get_highest_matching_clauses(clause_results)
    highest_risks = get_highest_risk_clauses(clause_results)
    lowest_matches = get_lowest_matching_clauses(clause_results)
    ranking_summary = get_ranking_summary(clause_results)

    ai_summary = generate_ai_summary(comparison)
    risk_level = ai_summary.get("risk_level", "Very Low Risk")
    ai_summary["risk_badge"] = get_risk_badge(risk_level)
    ai_summary["risk_icon"] = get_risk_icon(risk_level)

    recommendation_summary = generate_recommendation_summary(comparison, ai_summary)
    analytics = generate_analytics_summary(comparison)
    insights = generate_complete_insight(comparison)
    chart_data = generate_chart_data(comparison, analytics)

    try:
        report = generate_report(
            tender_name1,
            tender_name2,
            comparison,
            ai_summary,
            analytics,
            insights,
            chart_data,
            recommendation_summary
        )
    except Exception as e:
        report = "Report generation failed. Please try again later."
        flash(f"Failed to generate report: {e}", "error")

    ai_engine = "Sentence Transformers (all-MiniLM-L6-v2) + Cosine Similarity"

    context_payload = {
        "tender1": tender_name1,
        "tender2": tender_name2,
        "comparison": comparison,
        "highest_matches": highest_matches,
        "highest_risks": highest_risks,
        "lowest_matches": lowest_matches,
        "ranking_summary": ranking_summary,
        "report": report,
        "analytics": analytics,
        "insights": insights,
        "chart_data": chart_data,
        "ai_engine": ai_engine,
        "ai_summary": ai_summary,
        "recommendation_summary": recommendation_summary,
    }

    # -----------------------------------------
    # Save to MySQL & Redis, then Redirect
    # -----------------------------------------
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO comparison_reports
            (
                user_id,
                tender1_id,
                tender2_id,
                similarity,
                comparison_result
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user_id,
                tender1_id,
                tender2_id,
                similarity,
                json.dumps(context_payload, default=str)
            )
        )
        conn.commit()
        report_id = cursor.lastrowid
        context_payload["report_id"] = report_id

        set_cache(f"compare:report:{user_id}:{report_id}", context_payload, ttl=REPORT_CACHE_TTL)
        invalidate_dashboard_cache(user_id)

        return redirect(f"/compare/{report_id}")

    except Exception as e:
        if conn:
            conn.rollback()
        flash(f"Failed to save comparison report: {e}", "error")
        return redirect("/dashboard")

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# Page 1: Main Comparison Overview
# =========================================================

@compare_bp.route("/compare/<int:report_id>")
def compare_overview(report_id):
    if "user_id" not in session:
        flash("Please login first.", "error")
        return redirect("/login")

    ctx = _load_report_context(report_id, session["user_id"])
    if not ctx:
        flash("Comparison report not found.", "error")
        return redirect("/dashboard")

    return render_template("compare_overview.html", active_tab="overview", **ctx)


# =========================================================
# Page 2: Clause-by-Clause Analysis
# =========================================================

@compare_bp.route("/compare/<int:report_id>/clauses")
def compare_clauses(report_id):
    if "user_id" not in session:
        flash("Please login first.", "error")
        return redirect("/login")

    ctx = _load_report_context(report_id, session["user_id"])
    if not ctx:
        flash("Comparison report not found.", "error")
        return redirect("/dashboard")

    return render_template("compare_clauses.html", active_tab="clauses", **ctx)


# =========================================================
# Page 3: AI Insights & Decision Center
# =========================================================

@compare_bp.route("/compare/<int:report_id>/insights")
def compare_insights(report_id):
    if "user_id" not in session:
        flash("Please login first.", "error")
        return redirect("/login")

    ctx = _load_report_context(report_id, session["user_id"])
    if not ctx:
        flash("Comparison report not found.", "error")
        return redirect("/dashboard")

    return render_template("compare_insights.html", active_tab="insights", **ctx)


# =========================================================
# Page 4: Visual Analytics & Clause Rankings
# =========================================================

@compare_bp.route("/compare/<int:report_id>/analytics")
def compare_analytics(report_id):
    if "user_id" not in session:
        flash("Please login first.", "error")
        return redirect("/login")

    ctx = _load_report_context(report_id, session["user_id"])
    if not ctx:
        flash("Comparison report not found.", "error")
        return redirect("/dashboard")

    return render_template("compare_analytics.html", active_tab="analytics", **ctx)


# =========================================================
# Page 5: Printable Executive Report
# =========================================================

@compare_bp.route("/compare/<int:report_id>/report")
def compare_report(report_id):
    if "user_id" not in session:
        flash("Please login first.", "error")
        return redirect("/login")

    ctx = _load_report_context(report_id, session["user_id"])
    if not ctx:
        flash("Comparison report not found.", "error")
        return redirect("/dashboard")

    return render_template("compare_report.html", active_tab="report", **ctx)