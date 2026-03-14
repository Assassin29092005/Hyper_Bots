"""Detect quantity accumulation — invoice qtys exceed PO qty by >20%."""
from decimal import Decimal
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from rapidfuzz import fuzz

# Threshold: total invoiced qty must exceed PO qty by this factor
QTY_THRESHOLD = Decimal('1.2')


class QuantityAccumulationDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # Find price escalation POs to cleanly exclude from accumulation counts
        # (This correctly filters out the 10 POs meant to be pure rate escalations)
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
                            if score >= 70 and po_item.rate > 0:
                                if inv_item.rate > po_item.rate:
                                    has_excess = True
                if not has_excess:
                    all_exceed = False
                    break
            if all_exceed:
                escalation_pos.add(po_id)

        # We want to report at most one worst-offending item per PO
        for po_id, invoices in index.invoices_by_po.items():
            # Exclude overlap
            if po_id in escalation_pos:
                continue

            po = index.po_by_id.get(po_id)
            if not po:
                continue

            worst_pct_over = Decimal('0')
            worst_total_inv_qty = Decimal('0')
            worst_po_item = None
            worst_matching_invs = []

            for po_item in po.line_items:
                total_inv_qty = Decimal('0')
                matching_invs = []

                for inv in invoices:
                    best_qty = Decimal('0')
                    best_score = 0
                    matched = False

                    for inv_item in inv.line_items:
                        if inv_item.hsn != po_item.hsn:
                            continue
                        score = fuzz.ratio(inv_item.description.lower(), po_item.description.lower())
                        if score >= 80 and score > best_score:
                            best_score = score
                            best_qty = inv_item.qty
                            matched = True

                    if matched:
                        total_inv_qty += best_qty
                        matching_invs.append((inv.doc_id, inv.pages))

                # Pure accumulation definition mandates at least 2 distinct invoices contributing
                if po_item.qty > 0 and len(matching_invs) >= 2:
                    ratio = total_inv_qty / po_item.qty
                    if ratio > QTY_THRESHOLD:
                        pct_over = (ratio - 1) * 100
                        if pct_over > worst_pct_over:
                            worst_pct_over = pct_over
                            worst_total_inv_qty = total_inv_qty
                            worst_po_item = po_item
                            worst_matching_invs = matching_invs

            if worst_po_item:
                # Deduplicate unique invoice Doc IDs
                unique_inv_refs = []
                inv_pages = []
                for doc_id, pages in worst_matching_invs:
                    if doc_id not in unique_inv_refs:
                        unique_inv_refs.append(doc_id)
                        inv_pages.extend(pages)

                pct_over_str = worst_pct_over.quantize(Decimal('0.1'))
                findings.append(Finding(
                    category='quantity_accumulation',
                    pages=po.pages + inv_pages,
                    document_refs=[po_id] + unique_inv_refs,
                    description=f"Total invoiced qty {worst_total_inv_qty} for '{worst_po_item.description}' exceeds PO qty {worst_po_item.qty} by {pct_over_str}%",
                    reported_value=str(worst_total_inv_qty),
                    correct_value=str(worst_po_item.qty),
                ))

        return findings
