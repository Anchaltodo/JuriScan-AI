"""Database persistence tests and FastAPI integration tests for AI Assistant routes."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from api import database

try:
    from fastapi.testclient import TestClient  # type: ignore

    from api import config
    from api.app import app

    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False


class TestAiDatabasePersistence(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test_ai.db"
        database.init_db(self.db_path)
        now = database.utc_now_iso()
        with database.get_db(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO users (id, full_name, email, password_hash, organization, role, created_at)
                VALUES ('u1', 'Alice', 'alice@example.com', 'hash', 'Legal', 'analyst', ?),
                       ('u2', 'Bob', 'bob@example.com', 'hash', 'Legal', 'analyst', ?)
                """,
                (now, now),
            )
            conn.execute(
                """
                INSERT INTO documents (
                    id, user_id, title, filename, source_type, extraction_method,
                    document_type, status, risk_score, risk_level, word_count, page_count,
                    raw_text, summary, entities_json, clauses_json, risk_flags_json, spans_json,
                    notes, created_at, updated_at
                )
                VALUES (
                    'd1', 'u1', 'Test MSA', 'msa.txt', 'text', 'direct_text',
                    'Master Services Agreement', 'reviewed', 20, 'low', 50, 1,
                    'Contract text', 'Summary', '{}', '[]', '[]', '[]',
                    '', ?, ?
                )
                """,
                (now, now),
            )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_upsert_and_user_isolation_for_insights(self) -> None:
        payload = {
            "model": "gemini-helium",
            "executive_summary": "A concise summary.",
            "key_points": ["Point 1"],
            "parties_and_obligations": [{"party": "Acme", "obligations": "Deliver services."}],
            "important_clauses": [{"title": "Termination", "importance": "high"}],
            "suggested_questions": ["When does it renew?"],
            "truncated": False,
            "disclaimer": "Not legal advice.",
        }
        with database.get_db(self.db_path) as conn:
            saved = database.upsert_ai_insights(conn, "d1", "u1", payload)
            self.assertEqual(saved["model"], "gemini-helium")
            self.assertEqual(saved["executive_summary"], "A concise summary.")
            self.assertIsNone(database.get_ai_insights(conn, "d1", "u2"))

            # Updating existing insights replaces cached row idempotently
            payload["executive_summary"] = "Updated summary."
            updated = database.upsert_ai_insights(conn, "d1", "u1", payload)
            self.assertEqual(updated["executive_summary"], "Updated summary.")

    def test_qa_messages_crud_and_cascade_delete(self) -> None:
        with database.get_db(self.db_path) as conn:
            database.insert_qa_message(conn, "d1", "u1", "user", "What is the term?")
            database.insert_qa_message(
                conn,
                "d1",
                "u1",
                "assistant",
                "One year.",
                found_in_contract=True,
                citations=["Term is one year."],
                model="gemini-helium",
            )
            msgs_u1 = database.list_qa_messages(conn, "d1", "u1")
            msgs_u2 = database.list_qa_messages(conn, "d1", "u2")
            self.assertEqual(len(msgs_u1), 2)
            self.assertEqual(msgs_u1[1]["citations"], ["Term is one year."])
            self.assertEqual(msgs_u2, [])

            cleared = database.clear_qa_messages(conn, "d1", "u1")
            self.assertEqual(cleared, 2)
            self.assertEqual(database.list_qa_messages(conn, "d1", "u1"), [])

            # Verify ON DELETE CASCADE removes insights and messages
            database.upsert_ai_insights(
                conn,
                "d1",
                "u1",
                {
                    "model": "gemini-helium",
                    "executive_summary": "Summary",
                    "disclaimer": "Disclaimer",
                },
            )
            database.insert_qa_message(conn, "d1", "u1", "user", "Hello?")
            conn.execute("DELETE FROM documents WHERE id = 'd1'")
            self.assertIsNone(database.get_ai_insights(conn, "d1", "u1"))
            self.assertEqual(database.list_qa_messages(conn, "d1", "u1"), [])

    def test_risk_explanations_crud_isolation_and_cascade_delete(self) -> None:
        payload = {
            "model": "gemini-helium",
            "overall_assessment": "Low risk contract overall.",
            "top_priorities": ["Verify governing law."],
            "flag_explanations": [
                {
                    "code": "MISSING_GOVERNING_LAW",
                    "plain_english": "No jurisdiction is specified.",
                    "business_impact": "Higher dispute uncertainty.",
                    "evidence_excerpt": "",
                    "evidence_verified": False,
                    "mitigation_suggestion": "Specify governing law.",
                }
            ],
            "truncated": False,
            "disclaimer": "Not legal advice.",
        }
        with database.get_db(self.db_path) as conn:
            saved = database.upsert_risk_explanations(conn, "d1", "u1", payload)
            self.assertEqual(saved["model"], "gemini-helium")
            self.assertEqual(saved["overall_assessment"], "Low risk contract overall.")
            self.assertIsNone(database.get_risk_explanations(conn, "d1", "u2"))

            # Cross-user upsert cannot overwrite owning user's row
            with self.assertRaises(PermissionError):
                database.upsert_risk_explanations(conn, "d1", "u2", payload)

            # Owning user update replaces cached row idempotently
            payload["overall_assessment"] = "Updated risk assessment."
            updated = database.upsert_risk_explanations(conn, "d1", "u1", payload)
            self.assertEqual(updated["overall_assessment"], "Updated risk assessment.")

            # ON DELETE CASCADE removes cached risk explanations
            conn.execute("DELETE FROM documents WHERE id = 'd1'")
            self.assertIsNone(database.get_risk_explanations(conn, "d1", "u1"))


@unittest.skipUnless(FASTAPI_AVAILABLE, "FastAPI/httpx not installed in this Python environment")
class TestAiApiRoutes(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp.name) / "test_api_ai.db"
        self._orig_config_db = config.DATABASE_PATH
        self._orig_db_db = database.DATABASE_PATH
        config.DATABASE_PATH = self.db_path
        database.DATABASE_PATH = self.db_path
        database.init_db(self.db_path)
        self.client = TestClient(app)

    def tearDown(self) -> None:
        self.client.close()
        config.DATABASE_PATH = self._orig_config_db
        database.DATABASE_PATH = self._orig_db_db
        self._tmp.cleanup()

    def _register(self, email: str) -> dict:
        resp = self.client.post(
            "/api/auth/register",
            json={
                "full_name": "Test User",
                "email": email,
                "password": "StrongPassword!123",
                "organization": "Acme",
            },
        )
        self.assertEqual(resp.status_code, 201, resp.text)
        return {"Authorization": f"Bearer {resp.json()['access_token']}"}

    def _create_doc(self, headers: dict) -> str:
        resp = self.client.post(
            "/api/documents/analyze-text",
            json={
                "title": "Sample MSA",
                "text": (
                    "Agreement dated January 1, 2026 between Acme Corp and Beta LLC. "
                    "Beta LLC shall pay $50,000 Net 30. Either party may terminate on 30 days notice."
                ),
                "save_to_vault": True,
            },
            headers=headers,
        )
        self.assertEqual(resp.status_code, 201, resp.text)
        return resp.json()["document"]["id"]

    def test_health_exposes_ai_status_without_secret(self) -> None:
        secret = "AIzaDO_NOT_EXPOSE_123456"
        with patch.object(config, "GEMINI_API_KEY", secret):
            resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("ai", resp.json())
        self.assertNotIn(secret, json.dumps(resp.json()))

    def test_auth_isolation_caching_explain_qa_and_clear(self) -> None:
        headers_a = self._register("alice@example.com")
        headers_b = self._register("bob@example.com")
        doc_id = self._create_doc(headers_a)

        # Unauthenticated blocked
        self.assertEqual(self.client.get(f"/api/documents/{doc_id}/ai/insights").status_code, 401)
        # Other user blocked
        self.assertEqual(
            self.client.get(f"/api/documents/{doc_id}/ai/insights", headers=headers_b).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(f"/api/documents/{doc_id}/ai/analyze", headers=headers_b).status_code,
            404,
        )

        # Missing API key returns 503
        with patch.object(config, "GEMINI_API_KEY", ""):
            r503 = self.client.post(f"/api/documents/{doc_id}/ai/analyze", headers=headers_a)
            self.assertEqual(r503.status_code, 503)

        mock_summary = {
            "executive_summary": "MSA between Acme Corp and Beta LLC.",
            "key_points": ["$50,000 Net 30"],
            "parties_and_obligations": [{"party": "Beta LLC", "obligations": "Pay $50,000"}],
            "important_clauses": [
                {
                    "title": "Termination",
                    "category": "termination",
                    "importance": "high",
                    "excerpt": "Either party may terminate on 30 days notice.",
                    "quote_verified": True,
                    "plain_english": "30 days notice to cancel.",
                    "why_it_matters": "Controls exit timing.",
                }
            ],
            "suggested_questions": ["When is payment due?"],
            "model": "gemini-helium",
            "truncated": False,
            "disclaimer": "Informational only.",
        }

        with patch("api.ai_routes.summarize_and_analyze_clauses", return_value=mock_summary) as mock_fn:
            first = self.client.post(f"/api/documents/{doc_id}/ai/analyze", headers=headers_a)
            self.assertEqual(first.status_code, 200)
            self.assertFalse(first.json()["cached"])
            self.assertEqual(mock_fn.call_count, 1)

            # Second call hits SQLite cache
            second = self.client.post(f"/api/documents/{doc_id}/ai/analyze", headers=headers_a)
            self.assertEqual(second.status_code, 200)
            self.assertTrue(second.json()["cached"])
            self.assertEqual(mock_fn.call_count, 1)

            # force=true bypasses cache
            forced = self.client.post(f"/api/documents/{doc_id}/ai/analyze?force=true", headers=headers_a)
            self.assertEqual(forced.status_code, 200)
            self.assertFalse(forced.json()["cached"])
            self.assertEqual(mock_fn.call_count, 2)

        mock_explain = {
            "plain_english": "You can end the agreement by giving 30 days notice.",
            "what_it_means_for_you": "Plan exits a month ahead.",
            "watch_outs": ["Notice must be timely."],
            "key_terms_defined": [],
            "model": "gemini-helium",
            "disclaimer": "Informational only.",
        }
        with patch("api.ai_routes.explain_clause", return_value=mock_explain):
            exp = self.client.post(
                f"/api/documents/{doc_id}/ai/explain-clause",
                json={
                    "clause_text": "Either party may terminate on 30 days notice.",
                    "clause_label": "Termination",
                },
                headers=headers_a,
            )
            self.assertEqual(exp.status_code, 200)
            self.assertIn("30 days notice", exp.json()["explanation"]["plain_english"])

        mock_qa = {
            "answer": "Payment of $50,000 is due Net 30.",
            "found_in_contract": True,
            "citations": ["Beta LLC shall pay $50,000 Net 30."],
            "model": "gemini-helium",
            "truncated": False,
            "disclaimer": "Informational only.",
        }
        with patch("api.ai_routes.answer_contract_question", return_value=mock_qa):
            ask = self.client.post(
                f"/api/documents/{doc_id}/ai/ask",
                json={"question": "What are the payment terms?"},
                headers=headers_a,
            )
            self.assertEqual(ask.status_code, 200)
            self.assertEqual(ask.json()["assistant_message"]["citations"], ["Beta LLC shall pay $50,000 Net 30."])

        state = self.client.get(f"/api/documents/{doc_id}/ai/insights", headers=headers_a)
        self.assertEqual(state.status_code, 200)
        self.assertIsNotNone(state.json()["insights"])
        self.assertEqual(len(state.json()["messages"]), 2)

        cleared = self.client.delete(f"/api/documents/{doc_id}/ai/history", headers=headers_a)
        self.assertEqual(cleared.status_code, 200)
        self.assertEqual(cleared.json()["deleted_messages"], 2)

    def test_risk_explanations_auth_isolation_caching_force_and_503(self) -> None:
        headers_a = self._register("risk_alice@example.com")
        headers_b = self._register("risk_bob@example.com")
        doc_id = self._create_doc(headers_a)

        # Unauthenticated blocked (401)
        self.assertEqual(
            self.client.get(f"/api/documents/{doc_id}/ai/risk-explanations").status_code, 401
        )
        self.assertEqual(
            self.client.post(f"/api/documents/{doc_id}/ai/explain-risks").status_code, 401
        )

        # Other user blocked (404)
        self.assertEqual(
            self.client.get(
                f"/api/documents/{doc_id}/ai/risk-explanations", headers=headers_b
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                f"/api/documents/{doc_id}/ai/explain-risks", headers=headers_b
            ).status_code,
            404,
        )

        # GET before generation returns null without calling Gemini
        initial = self.client.get(
            f"/api/documents/{doc_id}/ai/risk-explanations", headers=headers_a
        )
        self.assertEqual(initial.status_code, 200)
        self.assertIsNone(initial.json()["risk_explanations"])
        self.assertIn("ai", initial.json())

        # Missing API key returns 503
        with patch.object(config, "GEMINI_API_KEY", ""):
            r503 = self.client.post(
                f"/api/documents/{doc_id}/ai/explain-risks", headers=headers_a
            )
            self.assertEqual(r503.status_code, 503)

        mock_result = {
            "overall_assessment": "Low to moderate risk due to missing governing law.",
            "top_priorities": ["Add governing law and liability cap."],
            "flag_explanations": [
                {
                    "code": "MISSING_GOVERNING_LAW",
                    "plain_english": "The contract omits which law governs disputes.",
                    "business_impact": "Dispute forum and costs are less predictable.",
                    "evidence_excerpt": "",
                    "evidence_verified": False,
                    "mitigation_suggestion": "Specify a governing law and venue.",
                }
            ],
            "model": "gemini-helium",
            "truncated": False,
            "disclaimer": "Informational only.",
        }

        with patch("api.ai_routes.explain_risk_breakdown", return_value=mock_result) as mock_fn:
            # First call invokes Gemini and persists
            first = self.client.post(
                f"/api/documents/{doc_id}/ai/explain-risks", headers=headers_a
            )
            self.assertEqual(first.status_code, 200)
            self.assertFalse(first.json()["cached"])
            self.assertEqual(mock_fn.call_count, 1)

            # Second call hits SQLite cache
            second = self.client.post(
                f"/api/documents/{doc_id}/ai/explain-risks", headers=headers_a
            )
            self.assertEqual(second.status_code, 200)
            self.assertTrue(second.json()["cached"])
            self.assertEqual(mock_fn.call_count, 1)

            # GET returns cached risk explanations without calling Gemini
            fetched = self.client.get(
                f"/api/documents/{doc_id}/ai/risk-explanations", headers=headers_a
            )
            self.assertEqual(fetched.status_code, 200)
            self.assertEqual(
                fetched.json()["risk_explanations"]["overall_assessment"],
                mock_result["overall_assessment"],
            )
            self.assertEqual(mock_fn.call_count, 1)

            # force=true bypasses cache and regenerates
            forced = self.client.post(
                f"/api/documents/{doc_id}/ai/explain-risks?force=true", headers=headers_a
            )
            self.assertEqual(forced.status_code, 200)
            self.assertFalse(forced.json()["cached"])
            self.assertEqual(mock_fn.call_count, 2)

        # Verify audit log entry was recorded
        with database.get_db(self.db_path) as conn:
            audit = conn.execute(
                "SELECT action FROM audit_logs WHERE target_id = ? AND action = 'document.ai_explain_risks'",
                (doc_id,),
            ).fetchall()
            self.assertEqual(len(audit), 2)

            # Deleting document cascades to cached risk explanations
            conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            self.assertIsNone(
                conn.execute(
                    "SELECT 1 FROM document_risk_explanations WHERE document_id = ?",
                    (doc_id,),
                ).fetchone()
            )


if __name__ == "__main__":
    unittest.main()
