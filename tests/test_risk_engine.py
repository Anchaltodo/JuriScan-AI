from ner.postprocess import analyze_contract_text


def test_high_risk_msa_scores_high():
    text = """
    Master Services Agreement between Apex Digital Systems Inc. and Northstar Cloud Solutions LLC.
    Value: $480,000. Effective 01 February 2026.
    This Agreement shall automatically renew for successive term periods unless 60 days written notice is given.
    Either party may terminate immediately without cause.
    Provider agrees to defend and indemnify Client against all third-party claims and losses.
    Provider bears unlimited liability for data breaches.
    This Agreement includes work made for hire and assigns all right in intellectual property.
    Late invoices incur a late fee of 1.5%.
    """
    result = analyze_contract_text(text)
    assert result["document_type"] == "Master Services Agreement"
    assert result["risk_level"] == "high"
    assert result["risk_score"] >= 65
    codes = {flag["code"] for flag in result["risk_flags"]}
    assert "UNCAPPED_LIABILITY" in codes
    assert "AUTO_RENEWAL" in codes
    assert "INDEMNIFICATION" in codes
    assert len(result["spans"]) > 0


def test_low_risk_mutual_nda():
    text = """
    Mutual Non-Disclosure Agreement between Meridian BioLabs Ltd. and Helios Analytics Group.
    Effective Date: 2026-03-10. Pilot budget: €75,000.
    Confidential information must be protected for three years.
    Either party may terminate upon 15 days written notice.
    Except for willful misconduct, aggregate liability shall not exceed €100,000.
    This Agreement shall be governed by and construed in accordance with the laws of England and Wales.
    """
    result = analyze_contract_text(text)
    assert result["document_type"] == "Non-Disclosure Agreement (NDA)"
    assert result["risk_level"] == "low"
    assert result["risk_score"] < 35
    assert "England and Wales" in result["entities"]["governing_law"]
