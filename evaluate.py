"""Audit saved GRAY jobs without loading API credentials or calling providers."""
import argparse
import json
import sqlite3
from collections import Counter
from pathlib import Path


def audit(db):
    counts = Counter()
    articles = set()
    for job_id, status, article, result in db.execute(
        "SELECT id, status, input_json, result_json FROM jobs"
    ):
        counts[status] += 1
        if status != "completed":
            continue
        url = json.loads(article).get("url")
        if url:
            articles.add(url)
        data = json.loads(result)
        documents = dict(db.execute(
            "SELECT document_id, text FROM documents WHERE job_id = ?", (job_id,)
        ))
        sources = {s["id"] for s in data["sources"]}
        for issue in data["issues"]:
            counts["issues"] += 1
            linked = 0
            for view in issue["perspectives"]:
                counts["views"] += 1
                ids = view["sourceIds"]
                if ids and all(key in sources for key in ids):
                    linked += 1
                    counts["linked_views"] += 1
            if linked >= 2:
                counts["multi_view_issues"] += 1
        for item in data["evidence"]:
            counts["quotes"] += 1
            counts["coverage_" + item["coverage"]] += 1
            quote = item["quote"]
            if quote.strip() and quote in (documents.get(item["documentId"]) or ""):
                counts["exact_matches"] += 1
    counts["distinct_completed_urls"] = len(articles)
    return dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    with sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        print(json.dumps(audit(db), sort_keys=True, indent=2))
