import json
import sqlite3
import unittest

from evaluate import audit


class EvaluationTests(unittest.TestCase):
    def test_quotes_require_same_job_and_nonempty_text(self):
        with sqlite3.connect(":memory:") as db:
            db.execute("CREATE TABLE jobs (id, status, input_json, result_json)")
            db.execute("CREATE TABLE documents (job_id, document_id, text)")
            db.executemany("INSERT INTO documents VALUES (?, ?, ?)",
                           [(1, "a", "first quote"), (2, "a", "other")])
            views = [{"sourceIds": ids} for ids in (["a"], ["missing"], [])]
            result = {
                "issues": [{"perspectives": views}],
                "sources": [{"id": "a"}],
                "evidence": [{"documentId": "a", "quote": q, "coverage": "excerpt"}
                             for q in ("quote", "other", " ", "Quote")],
            }
            for job_id in (1, 3):
                db.execute("INSERT INTO jobs VALUES (?, 'completed', ?, ?)",
                           (job_id, '{"url":"https://example.org"}', json.dumps(result)))
            db.execute("INSERT INTO jobs VALUES (2, 'failed', '{}', NULL)")
            self.assertEqual(audit(db), {
                "completed": 2, "failed": 1, "distinct_completed_urls": 1,
                "issues": 2, "views": 6, "linked_views": 2,
                "quotes": 8, "coverage_excerpt": 8, "exact_matches": 1,
            })
