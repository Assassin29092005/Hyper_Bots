"""Read and group pages from the 1000-page PDF."""
import re
from collections import defaultdict
import fitz


DOC_ID_PATTERN = re.compile(
    r'^(INV-\d{4}-\d{5}|PO-\d{4}-\d{5}|EXP-\d{4}-\d{5}|BS-\d{4}-\d{5}|'
    r'CN-\d{4}-\d{5}|DN-\d{4}-\d{5}|DLN-\d{4}-\d{5}|QT-\d{4}-\d{5}|'
    r'RCT-\d{4}-\d{5}|VENDOR-MASTER)$'
)

DOC_TYPE_MAP = {
    'TAX INVOICE': 'invoice',
    'TAX INVOICE (Continued)': 'invoice',
    'PURCHASE ORDER': 'purchase_order',
    'PURCHASE ORDER (Continued)': 'purchase_order',
    'EXPENSE REPORT': 'expense_report',
    'EXPENSE REPORT (Continued)': 'expense_report',
    'BANK STATEMENT': 'bank_statement',
    'BANK STATEMENT (Continued)': 'bank_statement',
    'CREDIT NOTE': 'credit_note',
    'DEBIT NOTE': 'debit_note',
    'DELIVERY NOTE': 'delivery_note',
    'QUOTATION': 'quotation',
    'PAYMENT RECEIPT': 'payment_receipt',
}


def read_all_pages(pdf_path: str) -> list[str]:
    """Read all pages and return list of text strings (0-indexed)."""
    doc = fitz.open(pdf_path)
    pages = []
    for i in range(len(doc)):
        pages.append(doc[i].get_text())
    doc.close()
    return pages


def get_doc_id_from_page(text: str) -> str | None:
    """Extract document ID from the last few lines of a page."""
    lines = text.strip().split('\n')
    # Doc ID is typically the last non-empty line
    for line in reversed(lines[-5:]):
        line = line.strip()
        if DOC_ID_PATTERN.match(line):
            return line
    return None


def get_doc_type(text: str) -> str:
    """Get document type from first line."""
    first_line = text.strip().split('\n')[0].strip()
    return DOC_TYPE_MAP.get(first_line, 'other')


def group_pages(pages: list[str]) -> dict[str, list[int]]:
    """Group pages by document ID. Returns {doc_id: [0-based page indices]}."""
    groups = defaultdict(list)
    for i in range(4, len(pages)):  # Skip cover(0), format(1), vendor master(2,3)
        doc_id = get_doc_id_from_page(pages[i])
        if doc_id:
            groups[doc_id].append(i)
    return dict(groups)


def classify_groups(pages: list[str], groups: dict[str, list[int]]) -> dict[str, list]:
    """Classify grouped documents by type.

    Returns {type_name: [{doc_id, pages: [0-based indices]}]}.
    """
    classified = defaultdict(list)
    for doc_id, page_indices in groups.items():
        # Use the first page to determine type
        doc_type = get_doc_type(pages[page_indices[0]])
        classified[doc_type].append({
            'doc_id': doc_id,
            'page_indices': sorted(page_indices),
        })
    return dict(classified)
