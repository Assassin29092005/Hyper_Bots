"""Detect GSTIN state code vs address state mismatches."""
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.gstin import gstin_state_code, GSTIN_STATE_CODES, state_name_to_code
import re


def extract_state_from_address(address: str) -> str:
    """Extract state name from address string like '..., Chennai, Telangana - 577588'."""
    # Address format: "City, State - Pincode"
    # Try to get the part before the pincode, after the last comma
    parts = address.split(',')
    if len(parts) >= 2:
        last_part = parts[-1].strip()
        # Remove pincode
        state = re.sub(r'\s*-\s*\d{6}\s*$', '', last_part).strip()
        if state:
            return state
    return ''


class GSTINStateMismatchDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            if not inv.gstin or not inv.address:
                continue

            gstin_code = gstin_state_code(inv.gstin)
            gstin_state = GSTIN_STATE_CODES.get(gstin_code, '')

            address_state = extract_state_from_address(inv.address)
            if not address_state:
                continue

            address_code = state_name_to_code(address_state)

            if address_code and gstin_code and address_code != gstin_code:
                expected_state = GSTIN_STATE_CODES.get(gstin_code, gstin_code)
                findings.append(Finding(
                    category='gstin_state_mismatch',
                    pages=inv.pages,
                    document_refs=[inv.doc_id],
                    description=f"GSTIN {inv.gstin} indicates state {expected_state} (code {gstin_code}) but address says {address_state}",
                    reported_value=address_state,
                    correct_value=expected_state,
                ))

        return findings
