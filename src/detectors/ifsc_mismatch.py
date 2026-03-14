"""Detect IFSC code mismatches between invoices and Vendor Master."""
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector


class IFSCMismatchDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            if not inv.ifsc or not inv.gstin:
                continue

            vendor = index.vendor_by_gstin.get(inv.gstin)
            if not vendor:
                continue

            if inv.ifsc != vendor.ifsc:
                findings.append(Finding(
                    category='ifsc_mismatch',
                    pages=inv.pages,
                    document_refs=[inv.doc_id],
                    description=f"Invoice IFSC '{inv.ifsc}' doesn't match Vendor Master IFSC '{vendor.ifsc}' for vendor '{vendor.name}'",
                    reported_value=inv.ifsc,
                    correct_value=vendor.ifsc,
                ))

        return findings
