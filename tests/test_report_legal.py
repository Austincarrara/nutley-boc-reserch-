"""The settlements section masks private individuals in lawsuit captions and keeps organisations' names."""
from report_boc import _last_amount, mask_people


def test_private_individuals_are_masked_in_captions() -> None:
    assert mask_people("Settlement Agreement with Plaintiff, Jane Doe/ Production of the documents") == (
        "Settlement Agreement with Plaintiff, [private individual]/ Production of the documents")
    assert mask_people("a settlement agreement with John Roe/ OPRA") == (
        "a settlement agreement with [private individual]/ OPRA")
    assert mask_people("to represent the Township in the matter Jane Doe vs. Township of Nutley Zoning Board") == (
        "to represent the Township in the matter [private individual] vs. Township of Nutley Zoning Board")
    assert mask_people("Outside litigation counsel / Roe vs. Township of Nutley et al.") == (
        "Outside litigation counsel / [private individual] vs. Township of Nutley et al.")


def test_organisations_keep_their_names() -> None:
    for text in ("in the matter PB Nutclif Master, LLC v. Nutley Zoning Board, Docket No. ESX-L-002816-23",
                 "Authorizing Settlement of Litigation/NJDEP V. Occidental Chemical Corporation/Docket No. X",
                 "Authorize a settlement agreement with Diamond Spring Real Estate Investment Inc.",
                 "execution of a settlement agreement with Prism for the development of the ON3 Campus"):
        assert mask_people(text) == text


def test_last_printed_amount() -> None:
    assert _last_amount("Refund / 420 Franklin Avenue / Total: $15,247.41") == 15247.41
    assert _last_amount("Cancel Charges of $1,227.05/Township Shall Accept Total Settlement of 182.25") == 182.25
    assert _last_amount("Settlement Agreement with Railroad Management Company") is None


def test_pertaining_to_caption_is_masked() -> None:
    assert mask_people("Legal services pertaining to Jane Doe v. Township of Nutley Zoning Board") == (
        "Legal services pertaining to [private individual] v. Township of Nutley Zoning Board")


def test_captions_written_vs_without_a_full_stop_are_masked() -> None:
    """Dec 15, 2026 agenda: 'in the matter of <name> vs Township of Nutley Zoning Board' (no full stop)."""
    assert mask_people("represent the Township in the matter of Jane Doe vs Township of Nutley Zoning Board") == (
        "represent the Township in the matter of [private individual] vs Township of Nutley Zoning Board")
    assert mask_people("in the following matter, Jane Dow vs. Township of Nutley Zoning Board Docket No.") == (
        "in the following matter, [private individual] vs. Township of Nutley Zoning Board Docket No.")
    assert mask_people("in the matter PB Nutclif Master, LLC v. Nutley Zoning Board") == (
        "in the matter PB Nutclif Master, LLC v. Nutley Zoning Board")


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
        "[private individual 1]", "PB Nutclif Master, LLC", "[private individual 1]", "PB Nutclif Master, LLC",
        "[private individual 2]"]
