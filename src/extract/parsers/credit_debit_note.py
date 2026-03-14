"""Parse CREDIT NOTE and DEBIT NOTE documents."""
from src.models import CreditNote, DebitNote
from src.utils.money import parse_amount


def _find_value_after_label(lines: list[str], label: str) -> str:
    for i, line in enumerate(lines):
        if line.strip() == label and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ''


def parse_credit_note(pages: list[str], doc_id: str, page_indices: list[int]) -> CreditNote:
    lines = pages[page_indices[0]].split('\n')
    return CreditNote(
        doc_id=doc_id,
        pages=[idx + 1 for idx in page_indices],
        date=_find_value_after_label(lines, 'Date:'),
        vendor=_find_value_after_label(lines, 'Vendor:'),
        gstin=_find_value_after_label(lines, 'GSTIN:'),
        original_ref=_find_value_after_label(lines, 'Original Invoice:'),
        reason=_find_value_after_label(lines, 'Reason:'),
        amount=parse_amount(_find_value_after_label(lines, 'Amount:')),
    )


def parse_debit_note(pages: list[str], doc_id: str, page_indices: list[int]) -> DebitNote:
    lines = pages[page_indices[0]].split('\n')
    return DebitNote(
        doc_id=doc_id,
        pages=[idx + 1 for idx in page_indices],
        date=_find_value_after_label(lines, 'Date:'),
        vendor=_find_value_after_label(lines, 'Vendor:'),
        gstin=_find_value_after_label(lines, 'GSTIN:'),
        original_ref=_find_value_after_label(lines, 'Original Invoice:'),
        reason=_find_value_after_label(lines, 'Reason:'),
        amount=parse_amount(_find_value_after_label(lines, 'Amount:')),
    )
