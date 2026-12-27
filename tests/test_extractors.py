from utils.regex_extractors import extract_amounts, extract_dates, extract_parties


def test_extract_dates_multiple_formats():
    text = "Signed on 2026-01-15, effective 01 February 2026, expires 12/31/2027, notice by Mar 5, 2027."
    dates = extract_dates(text)
    assert any("2026-01-15" in d for d in dates)
    assert any("01 February 2026" in d for d in dates)
    assert any("12/31/2027" in d for d in dates)
    assert any("Mar 5, 2027" in d for d in dates)


def test_extract_amounts_multi_currency():
    text = "Fees: $480,000, €75,000, £12,500.50, ₹24,00,000, and USD 150,000."
    amounts = extract_amounts(text)
    assert "$480,000" in amounts
    assert "€75,000" in amounts
    assert "£12,500.50" in amounts
    assert "₹24,00,000" in amounts
    assert any("150,000" in a for a in amounts)


def test_extract_parties_contracts_and_offer_letters():
    msa = "This Agreement is between Apex Digital Systems Inc. and Northstar Cloud Solutions LLC."
    parties = extract_parties(msa)
    joined = " | ".join(parties["list"])
    assert "Apex Digital Systems Inc" in joined
    assert "Northstar Cloud Solutions LLC" in joined

    offer = "Dear Ananya Rao, welcome to Veridian Fintech Pvt. Ltd. as Senior Engineer."
    offer_parties = extract_parties(offer)
    assert offer_parties["candidate"] == "Ananya Rao"
    assert "Veridian Fintech Pvt. Ltd" in (offer_parties["company"] or "")


def test_party_extractor_ignores_heading_across_newlines():
    text = "MASTER SERVICES AGREEMENT\n\nThis Master Services Agreement is between Apex Digital Systems Inc. and Northstar Cloud Solutions LLC."
    parties = extract_parties(text)
    assert all("MASTER SERVICES" not in p.upper() for p in parties["list"])
    assert any("Apex Digital Systems Inc" in p for p in parties["list"])
    assert any("Northstar Cloud Solutions LLC" in p for p in parties["list"])
