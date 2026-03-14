"""Detect phantom PO references — invoice cites a PO that doesn't exist."""
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector


class PhantomPOReferenceDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            if not inv.po_reference:
                continue

            if inv.po_reference not in index.all_po_ids:
                findings.append(Finding(
                    category='phantom_po_reference',
                    pages=inv.pages,
                    document_refs=[inv.doc_id],
                    description=f"Invoice references PO '{inv.po_reference}' which does not exist in the dataset",
                    reported_value=inv.po_reference,
                    correct_value='PO does not exist',
                ))

        return findings
