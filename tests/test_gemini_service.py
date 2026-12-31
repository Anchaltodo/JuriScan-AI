"""Unit tests for api.gemini_service using mocked google-genai Interactions responses."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from api import config, gemini_service

SAMPLE_CONTRACT = (
    "MASTER SERVICES AGREEMENT\n"
    "This Agreement is entered into on January 1, 2026 between Acme Corp and Beta LLC. "
    "Beta LLC shall pay Acme Corp $50,000 within 30 days of invoice receipt (Net 30). "
    "Either party may terminate this Agreement upon 30 days prior written notice. "
    "Neither party shall be liable for indirect or consequential damages, and aggregate "
    "liability shall not exceed the total fees paid in the preceding 12 months."
)


def _mock_client(payload: dict) -> MagicMock:
    client = MagicMock()
    client.interactions.create.return_value = SimpleNamespace(
        output_text=json.dumps(payload),
    )
    return client


class TestGeminiService(unittest.TestCase):
    def setUp(self) -> None:
        gemini_service.reset_gemini_client()

    def test_status_never_exposes_api_key(self) -> None:
        secret = "AIzaTESTSECRETKEY1234567890"
        with patch.object(config, "GEMINI_API_KEY", secret), patch.object(
            config, "GEMINI_MODEL", "gemini-helium"
        ):
            status = gemini_service.get_gemini_status()
        self.assertTrue(status["configured"])
        self.assertEqual(status["model"], "gemini-helium")
        self.assertFalse(status["store_enabled"])
        self.assertNotIn(secret, json.dumps(status))

    def test_missing_api_key_raises_not_configured(self) -> None:
        with patch.object(config, "GEMINI_API_KEY", ""):
            with self.assertRaises(gemini_service.GeminiNotConfiguredError):
                gemini_service.summarize_and_analyze_clauses(SAMPLE_CONTRACT)

    def test_summarize_uses_store_false_and_verifies_excerpts(self) -> None:
        real_excerpt = "Either party may terminate this Agreement upon 30 days prior written notice."
        fake_excerpt = "Vendor may charge a 500% cancellation penalty without warning."
        client = _mock_client(
            {
                "executive_summary": "A services agreement between Acme Corp and Beta LLC.",
                "key_points": ["Fees are $50,000 Net 30.", "30 days written notice to terminate."],
                "parties_and_obligations": [
                    {"party": "Beta LLC", "obligations": "Pay $50,000 within 30 days of invoice."}
                ],
                "important_clauses": [
                    {
                        "title": "Termination",
                        "category": "termination",
                        "importance": "high",
                        "excerpt": real_excerpt,
                        "plain_english": "Either side can end the contract with 30 days written notice.",
                        "why_it_matters": "Sets how much notice you must give before exiting.",
                    },
                    {
                        "title": "Fabricated Penalty",
                        "category": "payment",
                        "importance": "high",
                        "excerpt": fake_excerpt,
                        "plain_english": "Hallucinated clause.",
                        "why_it_matters": "Should have excerpt cleared because it is not verbatim.",
                    },
                ],
                "suggested_questions": ["What is the liability cap?"],
            }
        )

        with patch.object(config, "GEMINI_MODEL", "gemini-helium"):
            result = gemini_service.summarize_and_analyze_clauses(
                SAMPLE_CONTRACT,
                document_type="Master Services Agreement",
                title="Acme MSA",
                client=client,
            )

        kwargs = client.interactions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], "gemini-helium")
        self.assertIs(kwargs["store"], False)
        self.assertEqual(kwargs["response_format"]["type"], "text")
        self.assertEqual(kwargs["response_format"]["mime_type"], "application/json")

        self.assertEqual(result["model"], "gemini-helium")
        self.assertFalse(result["truncated"])
        self.assertTrue(result["important_clauses"][0]["quote_verified"])
        self.assertEqual(result["important_clauses"][0]["excerpt"], real_excerpt)
        self.assertFalse(result["important_clauses"][1]["quote_verified"])
        self.assertEqual(result["important_clauses"][1]["excerpt"], "")

    def test_explain_clause_validates_and_returns_structure(self) -> None:
        with self.assertRaises(gemini_service.GeminiInputError):
            gemini_service.explain_clause("short", client=MagicMock())

        with patch.object(config, "GEMINI_MAX_CLAUSE_CHARS", 50):
            with self.assertRaises(gemini_service.GeminiInputError):
                gemini_service.explain_clause("x" * 60, client=MagicMock())

        client = _mock_client(
            {
                "plain_english": "Neither side owes indirect losses, and total damages are capped.",
                "what_it_means_for_you": "Your financial exposure is limited to 12 months of fees.",
                "watch_outs": ["Check whether exceptions apply."],
                "key_terms_defined": [{"term": "Consequential damages", "meaning": "Indirect losses."}],
            }
        )
        result = gemini_service.explain_clause(
            "Neither party shall be liable for indirect or consequential damages.",
            clause_label="Limitation of Liability",
            client=client,
        )
        self.assertIs(client.interactions.create.call_args.kwargs["store"], False)
        self.assertIn("capped", result["plain_english"])
        self.assertEqual(len(result["key_terms_defined"]), 1)

    def test_qa_filters_hallucinated_citations_and_passes_history(self) -> None:
        real_quote = "Beta LLC shall pay Acme Corp $50,000 within 30 days of invoice receipt (Net 30)."
        invented_quote = "Acme Corp guarantees 99.99% uptime and full refunds."
        client = _mock_client(
            {
                "answer": "Payment of $50,000 is due within 30 days of receiving the invoice.",
                "found_in_contract": True,
                "citations": [real_quote, invented_quote],
            }
        )

        result = gemini_service.answer_contract_question(
            SAMPLE_CONTRACT,
            "When is payment due?",
            history=[
                {"role": "user", "content": "Who are the parties?"},
                {"role": "assistant", "content": "Acme Corp and Beta LLC."},
            ],
            document_title="Acme MSA",
            client=client,
        )

        kwargs = client.interactions.create.call_args.kwargs
        self.assertIs(kwargs["store"], False)
        self.assertIn("<conversation_history>", kwargs["input"])
        self.assertTrue(result["found_in_contract"])
        self.assertEqual(result["citations"], [real_quote])

    def test_qa_input_validation_and_truncation(self) -> None:
        with self.assertRaises(gemini_service.GeminiInputError):
            gemini_service.answer_contract_question(SAMPLE_CONTRACT, "?", client=MagicMock())

        client = _mock_client(
            {"answer": "Not found in the analyzed portion.", "found_in_contract": False, "citations": []}
        )
        with patch.object(config, "GEMINI_MAX_CHARS", 120):
            result = gemini_service.answer_contract_question(
                SAMPLE_CONTRACT,
                "What is the liability cap?",
                client=client,
            )
        self.assertTrue(result["truncated"])
        self.assertFalse(result["found_in_contract"])

    def test_upstream_errors_do_not_leak_secrets(self) -> None:
        secret = "AIzaSUPERSECRETVALUE99999"
        client = MagicMock()
        err = RuntimeError(f"Request failed with key={secret}")
        err.code = 403  # type: ignore[attr-defined]
        client.interactions.create.side_effect = err

        with patch.object(config, "GEMINI_API_KEY", secret):
            with self.assertRaises(gemini_service.GeminiServiceError) as ctx:
                gemini_service.summarize_and_analyze_clauses(SAMPLE_CONTRACT, client=client)

        self.assertNotIn(secret, str(ctx.exception))
        self.assertIn("authentication failed", str(ctx.exception).lower())

    def test_invalid_json_output_raises_service_error(self) -> None:
        client = MagicMock()
        client.interactions.create.return_value = SimpleNamespace(output_text="not json at all")

        with self.assertRaises(gemini_service.GeminiServiceError):
            gemini_service.summarize_and_analyze_clauses(SAMPLE_CONTRACT, client=client)

    def test_explain_risk_breakdown_filters_codes_and_verifies_evidence(self) -> None:
        real_quote = "Either party may terminate this Agreement upon 30 days prior written notice."
        fabricated_quote = "Tenant forfeits the entire deposit immediately upon any delay."
        flags = [
            {
                "code": "ASYMMETRIC_TERMINATION",
                "title": "Immediate or Unilateral Termination",
                "severity": "high",
                "points": 14,
                "detail": "Permits immediate exit.",
            },
            {
                "code": "MISSING_GOVERNING_LAW",
                "title": "Missing Governing Law / Venue",
                "severity": "low",
                "points": 8,
                "detail": "No governing law detected.",
            },
            {
                "code": "AUTO_RENEWAL",
                "title": "Automatic Renewal Clause",
                "severity": "medium",
                "points": 14,
                "detail": "May renew automatically.",
            },
        ]
        client = _mock_client(
            {
                "overall_assessment": "Moderate risk driven by termination and missing governing law.",
                "top_priorities": ["Clarify governing law.", "Confirm notice timelines."],
                "flag_explanations": [
                    {
                        "code": "INVENTED_FLAG",
                        "plain_english": "Should be dropped.",
                        "business_impact": "None.",
                        "evidence_excerpt": real_quote,
                        "mitigation_suggestion": "Ignore.",
                    },
                    {
                        "code": "MISSING_GOVERNING_LAW",
                        "plain_english": "No state or country law is named.",
                        "business_impact": "Disputes could be slower and more expensive.",
                        "evidence_excerpt": real_quote,  # MUST be cleared for MISSING_*
                        "mitigation_suggestion": "Add a governing law clause.",
                    },
                    {
                        "code": "ASYMMETRIC_TERMINATION",
                        "plain_english": "Either side can exit with 30 days written notice.",
                        "business_impact": "Service continuity requires a 30-day transition window.",
                        "evidence_excerpt": real_quote,
                        "mitigation_suggestion": "Ensure transition assistance terms are clear.",
                    },
                    {
                        "code": "AUTO_RENEWAL",
                        "plain_english": "Contract may renew automatically.",
                        "business_impact": "Unwanted lock-in risk.",
                        "evidence_excerpt": fabricated_quote,  # MUST be cleared (unverified)
                        "mitigation_suggestion": "Add a renewal reminder.",
                    },
                ],
            }
        )

        with patch.object(config, "GEMINI_MODEL", "gemini-helium"):
            result = gemini_service.explain_risk_breakdown(
                contract_text=SAMPLE_CONTRACT,
                risk_flags=flags,
                risk_score=46,
                risk_level="medium",
                document_type="Master Services Agreement",
                title="Acme MSA",
                client=client,
            )

        kwargs = client.interactions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], "gemini-helium")
        self.assertIs(kwargs["store"], False)
        self.assertEqual(kwargs["response_format"]["mime_type"], "application/json")
        self.assertIn("46/100 (MEDIUM)", kwargs["input"])

        codes = [f["code"] for f in result["flag_explanations"]]
        self.assertEqual(codes, ["ASYMMETRIC_TERMINATION", "MISSING_GOVERNING_LAW", "AUTO_RENEWAL"])

        by_code = {f["code"]: f for f in result["flag_explanations"]}
        self.assertTrue(by_code["ASYMMETRIC_TERMINATION"]["evidence_verified"])
        self.assertEqual(by_code["ASYMMETRIC_TERMINATION"]["evidence_excerpt"], real_quote)
        self.assertFalse(by_code["MISSING_GOVERNING_LAW"]["evidence_verified"])
        self.assertEqual(by_code["MISSING_GOVERNING_LAW"]["evidence_excerpt"], "")
        self.assertFalse(by_code["AUTO_RENEWAL"]["evidence_verified"])
        self.assertEqual(by_code["AUTO_RENEWAL"]["evidence_excerpt"], "")
        self.assertFalse(result["truncated"])

    def test_explain_risk_breakdown_empty_flags_and_validation(self) -> None:
        with self.assertRaises(gemini_service.GeminiInputError):
            gemini_service.explain_risk_breakdown("   ", [], 10, "low", client=MagicMock())

        client = _mock_client(
            {
                "overall_assessment": "No major rule-based risk flags triggered.",
                "top_priorities": ["Verify party names and dates."],
                "flag_explanations": [
                    {
                        "code": "SHOULD_NOT_APPEAR",
                        "plain_english": "Ignored.",
                        "business_impact": "Ignored.",
                        "evidence_excerpt": "",
                        "mitigation_suggestion": "Ignored.",
                    }
                ],
            }
        )
        with patch.object(config, "GEMINI_MAX_CHARS", 120):
            result = gemini_service.explain_risk_breakdown(
                contract_text=SAMPLE_CONTRACT,
                risk_flags=[],
                risk_score=10,
                risk_level="low",
                client=client,
            )
        self.assertTrue(result["truncated"])
        self.assertEqual(result["flag_explanations"], [])


if __name__ == "__main__":
    unittest.main()
