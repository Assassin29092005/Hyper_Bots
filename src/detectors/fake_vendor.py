"""Detect fake vendors — invoice vendor not in Vendor Master."""
from rapidfuzz import process, fuzz
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector


class FakeVendorDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            name = inv.vendor_name
            if not name:
                continue

            # Check GSTIN match first — if GSTIN exists in vendor master, it's not fake
            if inv.gstin and inv.gstin in index.vendor_by_gstin:
                continue

            # Exact name match
            if name.lower() in index.vendor_by_name:
                continue

            # Fuzzy match
            result = process.extractOne(
                name, index.vendor_names,
                scorer=fuzz.ratio,
            )

            if result:
                _, score, _ = result
                if score < 70:
                    # No reasonable match — likely fake vendor
                    findings.append(Finding(
                        category='fake_vendor',
                        pages=inv.pages,
                        document_refs=[inv.doc_id],
                        description=f"Vendor '{name}' does not exist in Vendor Master (best match score: {score}%)",
                        reported_value=name,
                        correct_value='Not in Vendor Master',
                    ))
            else:
                findings.append(Finding(
                    category='fake_vendor',
                    pages=inv.pages,
                    document_refs=[inv.doc_id],
                    description=f"Vendor '{name}' does not exist in Vendor Master",
                    reported_value=name,
                    correct_value='Not in Vendor Master',
                ))

        return findings
