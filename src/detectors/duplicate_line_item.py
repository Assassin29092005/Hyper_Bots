"""Detect duplicate line items within a single invoice."""
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount


class DuplicateLineItemDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            seen = {}
            for item in inv.line_items:
                key = (item.description, item.hsn, str(item.qty), str(item.rate), str(item.amount))
                if key in seen:
                    first = seen[key]
                    findings.append(Finding(
                        category='duplicate_line_item',
                        pages=inv.pages,
                        document_refs=[inv.doc_id],
                        description=f"Line item {item.line_no} is identical to line item {first.line_no}: '{item.description}' qty={item.qty} rate={format_amount(item.rate)} amount={format_amount(item.amount)}",
                        reported_value=f"2 x {format_amount(item.amount)}",
                        correct_value=format_amount(item.amount),
                    ))
                else:
                    seen[key] = item

        return findings
