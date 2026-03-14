"""Detect vendor name typos vs Vendor Master."""
from rapidfuzz import fuzz, process
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector


class VendorNameTypoDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            name = inv.vendor_name
            if not name:
                continue

            # Check exact match first
            if name.lower() in index.vendor_by_name:
                continue

            # Fuzzy match
            result = process.extractOne(
                name, index.vendor_names,
                scorer=fuzz.ratio,
            )
            if result:
                match_name, score, _ = result
                if 75 <= score < 100:
                    # Exclude truncation: if one name starts with the other, it's not a typo
                    if name.lower().startswith(match_name.lower()) or match_name.lower().startswith(name.lower()):
                        continue
                    findings.append(Finding(
                        category='vendor_name_typo',
                        pages=inv.pages,
                        document_refs=[inv.doc_id],
                        description=f"Vendor name '{name}' appears to be a typo for '{match_name}' (similarity: {score}%)",
                        reported_value=name,
                        correct_value=match_name,
                    ))

        return findings
