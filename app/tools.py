import os
import re

import psycopg2

DOCS = [
    {"title": "analytics-platform (Postgres + dbt + Metabase)",
     "text": "dbt staging and marts (fct_repo_snapshot, agg_repos_by_language, fct_revenue) on Postgres, exposed via Metabase. Live at analytics.portfolio.josuebarros.com."},
    {"title": "Snowflake warehouse",
     "text": "Snowflake ELT with dbt-snowflake, Streams and Tasks for incremental CDC, zero-copy Clone, Time Travel and a secure view. Loading 217 repos from S3 via COPY INTO."},
    {"title": "Databricks Delta medallion",
     "text": "Bronze/Silver/Gold medallion on Delta Lake with MERGE, Time Travel and MLlib on Databricks Free Edition serverless."},
    {"title": "AWS lake + Athena",
     "text": "S3 Parquet partitioned by language, Glue catalog and Athena SQL with partition pruning. AWS x Snowflake via external stage + COPY INTO (217 rows)."},
    {"title": "GCP BigQuery",
     "text": "GCS to BigQuery load with partitioned and clustered table, modeled with dbt-bigquery (216 rows, 6 tests)."},
    {"title": "Evals and guardrails",
     "text": "Answer groundedness, refusal behavior, PII redaction (email/cpf/phone) and prompt-injection blocking; an eval gate in CI."},
]


def _db():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=int(os.environ.get("DB_PORT", "5432")),
        dbname=os.environ.get("DB_NAME", "analytics"),
        user=os.environ.get("DB_USER", "analytics"),
        password=os.environ.get("DB_PASSWORD", "analytics"),
        connect_timeout=5,
    )


def query_warehouse(sql: str):
    s = (sql or "").strip().rstrip(";")
    if not re.match(r"(?is)^\s*(select|with)\b", s):
        return {"error": "Only SELECT/WITH queries are allowed."}
    if ";" in s:
        return {"error": "Only a single statement is allowed."}
    if not re.search(r"(?i)\blimit\b", s):
        s = s + " limit 50"
    try:
        conn = _db()
        with conn, conn.cursor() as cur:
            cur.execute(s)
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
        return {"columns": cols, "rows": [[str(v) for v in r] for r in rows[:50]]}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:200]}


def search_docs(query: str):
    toks = set(re.findall(r"[a-z0-9]+", (query or "").lower()))
    scored = []
    for d in DOCS:
        text = (d["title"] + " " + d["text"]).lower()
        scored.append((len(toks & set(re.findall(r"[a-z0-9]+", text))), d))
    scored.sort(key=lambda x: -x[0])
    out = [{"title": d["title"], "snippet": d["text"]} for sc, d in scored[:3] if sc > 0]
    if not out:
        out = [{"title": DOCS[0]["title"], "snippet": DOCS[0]["text"]}]
    return {"results": out}
