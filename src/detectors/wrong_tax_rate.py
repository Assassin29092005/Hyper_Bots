"""Detect wrong GST tax rates based on HSN/SAC codes."""
from decimal import Decimal
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.hsn_gst import expected_gst_rate
from src.utils.money import format_amount

GST_SLABS = [Decimal('0'), Decimal('5'), Decimal('12'), Decimal('18'), Decimal('28')]


class WrongTaxRateDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            if inv.subtotal == Decimal('0') or not inv.line_items:
                continue

            total_gst = inv.cgst + inv.sgst

            # Compute expected tax per item using correct HSN rates
            expected_total_tax = Decimal('0')
            for item in inv.line_items:
                rate = expected_gst_rate(item.hsn)
                expected_total_tax += (item.amount * rate / 100).quantize(Decimal('0.01'))

            diff = total_gst - expected_total_tax
            if abs(diff) < Decimal('1'):
                continue

            # Try to explain the diff by a single item having a wrong GST slab
            best_item = None
            best_wrong_rate = None
            best_correct_rate = None

            for item in inv.line_items:
                correct_rate = expected_gst_rate(item.hsn)
                for slab in GST_SLABS:
                    if slab == correct_rate:
                        continue
                    # What would the tax diff be if this item used 'slab' instead of 'correct_rate'?
                    item_diff = (item.amount * (slab - correct_rate) / 100).quantize(Decimal('0.01'))
                    if abs(diff - item_diff) < Decimal('5'):
                        best_item = item
                        best_wrong_rate = slab
                        best_correct_rate = correct_rate
                        break
                if best_item:
                    break

            if best_item:
                findings.append(Finding(
                    category='wrong_tax_rate',
                    pages=inv.pages,
                    document_refs=[inv.doc_id],
                    description=f"Line item {best_item.line_no} (HSN {best_item.hsn}): taxed at {best_wrong_rate}% instead of {best_correct_rate}%",
                    reported_value=f"{best_wrong_rate}%",
                    correct_value=f"{best_correct_rate}%",
                ))

        return findings
