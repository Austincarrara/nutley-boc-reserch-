"""Settlement amounts and the parties named in docket captions."""
from report_boc import _last_amount


def test_last_printed_amount() -> None:
    assert _last_amount("Refund / 420 Franklin Avenue / Total: $15,247.41") == 15247.41
    assert _last_amount("Cancel Charges of $1,227.05/Township Shall Accept Total Settlement of 182.25") == 182.25
    assert _last_amount("Settlement Agreement with Railroad Management Company") is None


def test_the_first_party_of_a_docket_caption_is_read_and_labelled() -> None:
    from report_boc import _party_labels, caption_party
    assert caption_party("represent the Township in the following matter, PB Nutclif Master, LLC. v. Township of "
                         "Nutley Zoning Board, Docket No. ") == "PB Nutclif Master, LLC"
    assert caption_party("Legal services pertaining to Jane Doe v. Township of Nutley, Docket No. ") == "Jane Doe"
    assert caption_party("Agenda - Tuesday, December 16, 2025\nJane Doe vs. Township of Nutley Zoning Board, Docket "
                         "No. ") == "Jane Doe"                     # caption carried over a page header
    assert caption_party("a docket with no caption at all, Docket No. ") is None
    # spellings that differ by a scanning slip are one person; an organisation keeps its fullest name
    assert _party_labels(["Jane Dow", "PB Nutclif Master, LLC", "Jane Doe", "PB Nutclif", "John Roe"]) == [
        "Jane Dow", "PB Nutclif Master, LLC", "Jane Dow", "PB Nutclif Master, LLC",
        "John Roe"]
