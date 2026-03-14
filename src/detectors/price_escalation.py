"""Detect price escalation — all invoices against a PO exceed contracted rate."""
from decimal import Decimal
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount
from rapidfuzz import fuzz

# Minimum rate excess to consider as escalation (2%)
MIN_RATE_EXCESS = Decimal('0.02')


class PriceEscalationDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for po_id, invoices in index.invoices_by_po.items():
            po = index.po_by_id.get(po_id)
            if not po:
                continue
            if len(invoices) < 4:
                continue  # Need 4+ invoices

            worst_po_item = None
            worst_escalated_invs = []
            worst_max_rate = Decimal('0')

            for po_item in po.line_items:
                escalated_invs = []
                matched_invs = 0

                for inv in invoices:
                    for inv_item in inv.line_items:
                        if inv_item.hsn == po_item.hsn:
                            score = fuzz.ratio(inv_item.description.lower(), po_item.description.lower())
                            if score >= 70:
                                matched_invs += 1
                                # Check for meaningful rate excess (> 2%)
                                if po_item.rate > 0:
                                    excess = (inv_item.rate - po_item.rate) / po_item.rate
                                    if excess > MIN_RATE_EXCESS:
                                        escalated_invs.append((inv, inv_item))

                # ALL matched invoices must exceed the PO rate
                if matched_invs >= 4 and len(escalated_invs) == matched_invs:
                    max_rate = max(item.rate for _, item in escalated_invs)
                    if not worst_po_item or max_rate > worst_max_rate:
                        worst_po_item = po_item
                        worst_escalated_invs = escalated_invs
                        worst_max_rate = max_rate

            if worst_po_item and worst_escalated_invs:
                inv_refs = []
                inv_pages = []
                for inv, _ in worst_escalated_invs:
                    if inv.doc_id not in inv_refs:
                        inv_refs.append(inv.doc_id)
                        inv_pages.extend(inv.pages)

                findings.append(Finding(
                    category='price_escalation',
                    pages=po.pages + inv_pages,
                    document_refs=[po_id] + inv_refs,
                    description=f"All {len(worst_escalated_invs)} invoices for '{worst_po_item.description}' charge rates exceeding PO rate {format_amount(worst_po_item.rate)} (max: {format_amount(worst_max_rate)})",
                    reported_value=format_amount(worst_max_rate),
                    correct_value=format_amount(worst_po_item.rate),
                ))

        return findings
