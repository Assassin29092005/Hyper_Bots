"""Detect PO-Invoice mismatches in rate."""
from decimal import Decimal
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount
from rapidfuzz import fuzz


class POInvoiceMismatchDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # First pass: identify POs where ALL invoices have rate mismatches
        # (those are price_escalation needles, not po_invoice_mismatch)
        escalation_pos = set()
        for po_id, po_invoices in index.invoices_by_po.items():
            if len(po_invoices) < 4:
                continue
            po = index.po_by_id.get(po_id)
            if not po:
                continue
            all_exceed = True
            for inv in po_invoices:
                has_excess = False
                for inv_item in inv.line_items:
                    for po_item in po.line_items:
                        if inv_item.hsn == po_item.hsn:
                            score = fuzz.ratio(inv_item.description.lower(), po_item.description.lower())
                            if score >= 80 and po_item.rate > 0:
                                if inv_item.rate > po_item.rate:
                                    has_excess = True
                if not has_excess:
                    all_exceed = False
                    break
            if all_exceed:
                escalation_pos.add(po_id)

        # Second pass
        for inv in index.invoices:
            if not inv.po_reference:
                continue
            if inv.po_reference in escalation_pos:
                continue
            po = index.po_by_id.get(inv.po_reference)
            if not po:
                continue

            worst_diff = Decimal('0')
            worst_inv_item = None
            worst_po_item = None

            for inv_item in inv.line_items:
                best_match = None
                best_score = 0
                for po_item in po.line_items:
                    # Match on both HSN and description > 80%
                    if inv_item.hsn == po_item.hsn:
                        score = fuzz.ratio(inv_item.description.lower(), po_item.description.lower())
                        if score > best_score:
                            best_score = score
                            best_match = po_item

                if best_match and best_score >= 80:
                    diff = abs(inv_item.rate - best_match.rate)
                    if diff > Decimal('0.01') and diff > worst_diff:
                        worst_diff = diff
                        worst_inv_item = inv_item
                        worst_po_item = best_match

            if worst_inv_item and worst_po_item:
                findings.append(Finding(
                    category='po_invoice_mismatch',
                    pages=inv.pages + po.pages,
                    document_refs=[inv.doc_id, po.doc_id],
                    description=f"Line item '{worst_inv_item.description}': invoice rate {format_amount(worst_inv_item.rate)} != PO rate {format_amount(worst_po_item.rate)}",
                    reported_value=format_amount(worst_inv_item.rate),
                    correct_value=format_amount(worst_po_item.rate),
                ))
            else:
                # Check for quantity mismatches only on single-invoice POs
                # (multi-invoice POs are quantity_accumulation territory)
                po_invoices = index.invoices_by_po.get(inv.po_reference, [])
                if len(po_invoices) == 1:
                    best_qty_diff = Decimal('0')
                    best_qty_inv_item = None
                    best_qty_po_item = None

                    for inv_item in inv.line_items:
                        for po_item in po.line_items:
                            if inv_item.rate == po_item.rate and po_item.rate > 0:
                                qty_diff = inv_item.qty - po_item.qty
                                if Decimal('0') < qty_diff <= Decimal('10'):
                                    score = fuzz.ratio(inv_item.description.lower(), po_item.description.lower())
                                    if score >= 70 and qty_diff > best_qty_diff:
                                        best_qty_diff = qty_diff
                                        best_qty_inv_item = inv_item
                                        best_qty_po_item = po_item

                    if best_qty_inv_item and best_qty_po_item:
                        findings.append(Finding(
                            category='po_invoice_mismatch',
                            pages=inv.pages + po.pages,
                            document_refs=[inv.doc_id, po.doc_id],
                            description=f"Line item '{best_qty_inv_item.description}': invoice qty {best_qty_inv_item.qty} != PO qty {best_qty_po_item.qty}",
                            reported_value=str(best_qty_inv_item.qty),
                            correct_value=str(best_qty_po_item.qty),
                        ))

        return findings
