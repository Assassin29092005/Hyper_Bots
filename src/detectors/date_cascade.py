"""Detect date cascade — invoice date significantly before PO date."""
from datetime import date as dt_date
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.dates import parse_date

# Needle requires a massive gap (e.g. year typo)
MIN_GAP_DAYS = 300


class DateCascadeDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            if not inv.po_reference:
                continue
            po = index.po_by_id.get(inv.po_reference)
            if not po:
                continue

            inv_date = parse_date(inv.date)
            po_date = parse_date(po.date)

            if not inv_date or not po_date:
                continue
            if not inv_date.valid or not po_date.valid:
                continue

            try:
                inv_dt = dt_date(inv_date.year, inv_date.month, inv_date.day)
                po_dt = dt_date(po_date.year, po_date.month, po_date.day)
            except ValueError:
                continue

            gap = (po_dt - inv_dt).days

            if gap >= MIN_GAP_DAYS:
                findings.append(Finding(
                    category='date_cascade',
                    pages=inv.pages + po.pages,
                    document_refs=[inv.doc_id, po.doc_id],
                    description=f"Invoice date {inv.date} is {gap} days before PO date {po.date} (likely year typo)",
                    reported_value=inv.date,
                    correct_value=f"After {po.date}",
                ))

        return findings
