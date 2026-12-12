"""
=========================================================
TenderIQ Dashboard Service
---------------------------------------------------------
Responsible for

1. Dashboard Statistics
2. Tender Statistics
3. Comparison Statistics
4. Similarity Statistics
5. Redis Read-Through Caching
=========================================================
"""

import pymysql
from backend.utils.db import get_connection
from backend.utils.redis_client import get_cache, set_cache

DASHBOARD_CACHE_TTL = 600  # 10 minutes


def fetch_count(query, params):
    """
    Executes a COUNT(*) AS total query and returns an integer scalar.
    """
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute(query, params)
        result = cursor.fetchone()
        return int(result["total"]) if result and result.get("total") is not None else 0

    except Exception as e:
        print(f"[Dashboard Service] {e}")
        return 0

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# Total Uploaded Tenders
# =========================================================

def get_total_tenders(user_id):
    """Returns the total number of uploaded tenders for the current user."""
    query = """
    SELECT COUNT(*) AS total
    FROM tenders
    WHERE user_id = %s
    """
    return fetch_count(query, (user_id,))


# =========================================================
# Total Comparisons
# =========================================================

def get_total_comparisons(user_id):
    """Returns the total number of comparisons performed by the user."""
    query = """
    SELECT COUNT(*) AS total
    FROM comparison_reports
    WHERE user_id = %s
    """
    return fetch_count(query, (user_id,))


# =========================================================
# Similarity Statistics
# =========================================================

def get_similarity_statistics(user_id):
    """Returns detailed similarity statistics."""
    conn = None
    cursor = None

    default_stats = {
        "total_comparisons": 0,
        "average_similarity": 0,
        "highest_similarity": 0,
        "lowest_similarity": 0,
        "similarity_range": 0,
    }

    try:
        conn = get_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        query = """
        SELECT COUNT(*) AS total_comparisons,
               ROUND(AVG(similarity), 2) AS average_similarity,
               ROUND(MAX(similarity), 2) AS highest_similarity,
               ROUND(MIN(similarity), 2) AS lowest_similarity
        FROM comparison_reports
        WHERE user_id = %s
        """

        cursor.execute(query, (user_id,))
        stats = cursor.fetchone()

        if not stats:
            return default_stats

        avg_sim = float(stats["average_similarity"] or 0)
        max_sim = float(stats["highest_similarity"] or 0)
        min_sim = float(stats["lowest_similarity"] or 0)

        return {
            "total_comparisons": int(stats["total_comparisons"] or 0),
            "average_similarity": avg_sim,
            "highest_similarity": max_sim,
            "lowest_similarity": min_sim,
            "similarity_range": round(max_sim - min_sim, 2),
        }

    except Exception as e:
        print(f"[Dashboard Service] {e}")
        return default_stats

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# Match Level Statistics (Derived from `similarity`)
# =========================================================

def get_total_excellent_matches(user_id):
    """Returns total Excellent Matches (similarity >= 80%)."""
    query = """
    SELECT COUNT(*) AS total
    FROM comparison_reports
    WHERE user_id = %s
      AND similarity >= 80
    """
    return fetch_count(query, (user_id,))


def get_total_good_matches(user_id):
    """Returns total Good Matches (65% <= similarity < 80%)."""
    query = """
    SELECT COUNT(*) AS total
    FROM comparison_reports
    WHERE user_id = %s
      AND similarity >= 65
      AND similarity < 80
    """
    return fetch_count(query, (user_id,))


def get_total_moderate_matches(user_id):
    """Returns total Moderate Matches (50% <= similarity < 65%)."""
    query = """
    SELECT COUNT(*) AS total
    FROM comparison_reports
    WHERE user_id = %s
      AND similarity >= 50
      AND similarity < 65
    """
    return fetch_count(query, (user_id,))


def get_total_poor_matches(user_id):
    """Returns total Poor Matches (similarity < 50%)."""
    query = """
    SELECT COUNT(*) AS total
    FROM comparison_reports
    WHERE user_id = %s
      AND similarity < 50
    """
    return fetch_count(query, (user_id,))


# =========================================================
# Risk Statistics
# =========================================================

def get_total_high_risk_reports(user_id):
    """Returns comparisons having High Risk similarity (30-49%)."""
    query = """
    SELECT COUNT(*) AS total
    FROM comparison_reports
    WHERE user_id = %s
      AND similarity >= 30
      AND similarity < 50
    """
    return fetch_count(query, (user_id,))


def get_total_critical_risk_reports(user_id):
    """Returns comparisons having Critical Risk similarity (<30%)."""
    query = """
    SELECT COUNT(*) AS total
    FROM comparison_reports
    WHERE user_id = %s
      AND similarity < 30
    """
    return fetch_count(query, (user_id,))


# =========================================================
# Recent Uploaded Tenders
# =========================================================

def get_recent_tenders(user_id, limit=5):
    """Returns recently uploaded tenders."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        query = """
        SELECT id,
               tender_name,
               upload_date
        FROM tenders
        WHERE user_id = %s
        ORDER BY upload_date DESC
        LIMIT %s
        """

        cursor.execute(query, (user_id, limit))
        return cursor.fetchall()

    except Exception as e:
        print(f"[Dashboard Service] {e}")
        return []

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# Recent Comparisons
# =========================================================

def get_recent_comparisons(user_id, limit=5):
    """Returns recent comparison reports."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        query = """
        SELECT cr.id,
               t1.tender_name AS tender1,
               t2.tender_name AS tender2,
               ROUND(cr.similarity, 2) AS similarity_score,
               CASE
                   WHEN cr.similarity >= 80 THEN 'Excellent Match'
                   WHEN cr.similarity >= 65 THEN 'Good Match'
                   WHEN cr.similarity >= 50 THEN 'Moderate Match'
                   ELSE 'Poor Match'
               END AS match_level,
               cr.created_at
        FROM comparison_reports cr
        INNER JOIN tenders t1 ON cr.tender1_id = t1.id
        INNER JOIN tenders t2 ON cr.tender2_id = t2.id
        WHERE cr.user_id = %s
        ORDER BY cr.created_at DESC
        LIMIT %s
        """

        cursor.execute(query, (user_id, limit))
        return cursor.fetchall()

    except Exception as e:
        print(f"[Dashboard Service] {e}")
        return []

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# Monthly Statistics
# =========================================================

def get_monthly_statistics(user_id):
    """Returns monthly comparison statistics."""
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(pymysql.cursors.DictCursor)

        query = """
        SELECT DATE_FORMAT(created_at, '%%Y-%%m') AS month,
               COUNT(*) AS total_comparisons,
               ROUND(AVG(similarity), 2) AS average_similarity,
               ROUND(MAX(similarity), 2) AS highest_similarity,
               ROUND(MIN(similarity), 2) AS lowest_similarity
        FROM comparison_reports
        WHERE user_id = %s
        GROUP BY DATE_FORMAT(created_at, '%%Y-%%m')
        ORDER BY month DESC
        """

        cursor.execute(query, (user_id,))
        monthly = cursor.fetchall()

        for row in monthly:
            row["total_comparisons"] = int(row["total_comparisons"] or 0)
            row["average_similarity"] = float(row["average_similarity"] or 0)
            row["highest_similarity"] = float(row["highest_similarity"] or 0)
            row["lowest_similarity"] = float(row["lowest_similarity"] or 0)
            row["similarity_range"] = round(
                row["highest_similarity"] - row["lowest_similarity"], 2
            )

        return monthly

    except Exception as e:
        print(f"[Dashboard Service] {e}")
        return []

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# =========================================================
# Dashboard Summary (With Redis Caching)
# =========================================================

def generate_dashboard_summary(user_id, use_cache=False):
    """
    Generates the complete dashboard summary, serving from Redis
    when cached and falling back to MySQL on cache miss.
    """
    # cache_key = f"dashboard:summary:{user_id}"

    # if use_cache:
    #     cached_summary = get_cache(cache_key)
    #     if cached_summary is not None:
    #         return cached_summary

    summary = {
        "total_tenders": get_total_tenders(user_id),
        "total_comparisons": get_total_comparisons(user_id),
        "similarity_statistics": get_similarity_statistics(user_id),
        "excellent_matches": get_total_excellent_matches(user_id),
        "good_matches": get_total_good_matches(user_id),
        "moderate_matches": get_total_moderate_matches(user_id),
        "poor_matches": get_total_poor_matches(user_id),
        "recent_tenders": get_recent_tenders(user_id),
        "recent_comparisons": get_recent_comparisons(user_id),
        "monthly_statistics": get_monthly_statistics(user_id),
        "high_risk_reports": get_total_high_risk_reports(user_id),
        "critical_risk_reports": get_total_critical_risk_reports(user_id),
    }

    # set_cache(cache_key, summary, ttl=DASHBOARD_CACHE_TTL)
    return summary
