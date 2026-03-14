"""Detect arithmetic errors in invoices."""
from decimal import Decimal
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount
from src.utils.hsn_gst import expected_gst_rate

GST_SLABS = [Decimal('0'), Decimal('5'), Decimal('12'), Decimal('18'), Decimal('28')]


class ArithmeticErrorDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            # Check each line item: qty * rate == amount
            for item in inv.line_items:
                expected = (item.qty * item.rate).quantize(Decimal('0.01'))
                if abs(item.amount - expected) > Decimal('0.50'):
                    findings.append(Finding(
                        category='arithmetic_error',
                        pages=inv.pages,
                        document_refs=[inv.doc_id],
                        description=f"Line item {item.line_no}: {item.qty} x {format_amount(item.rate)} should be {format_amount(expected)}, not {format_amount(item.amount)}",
                        reported_value=format_amount(item.amount),
                        correct_value=format_amount(expected),
                    ))

            # Check subtotal == sum of line item amounts
            if inv.line_items:
                expected_subtotal = sum(item.amount for item in inv.line_items)
                if abs(inv.subtotal - expected_subtotal) > Decimal('1.00'):
                    findings.append(Finding(
                        category='arithmetic_error',
                        pages=inv.pages,
                        document_refs=[inv.doc_id],
                        description=f"Subtotal should be {format_amount(expected_subtotal)}, not {format_amount(inv.subtotal)}",
                        reported_value=format_amount(inv.subtotal),
                        correct_value=format_amount(expected_subtotal),
                    ))

            # Check grand total = subtotal + cgst + sgst
            if inv.subtotal != Decimal('0'):
                expected_gt = inv.subtotal + inv.cgst + inv.sgst
                if abs(inv.grand_total - expected_gt) > Decimal('1.00'):
                    findings.append(Finding(
                        category='arithmetic_error',
                        pages=inv.pages,
                        document_refs=[inv.doc_id],
                        description=f"Grand total should be {format_amount(expected_gt)} (subtotal + CGST + SGST), not {format_amount(inv.grand_total)}",
                        reported_value=format_amount(inv.grand_total),
                        correct_value=format_amount(expected_gt),
                    ))

            # Check CGST/SGST computation: expected tax from line items
            # Only check if line items and subtotal are clean (no upstream errors)
            # and no billing typos (which distort amounts and cascade to tax)
            TIME_TYPO_FRACS = {Decimal('0.15'), Decimal('0.30'), Decimal('0.45')}
            if inv.line_items and inv.subtotal != Decimal('0'):
                has_upstream_error = False
                expected_subtotal = Decimal('0')
                for item in inv.line_items:
                    exp_amt = (item.qty * item.rate).quantize(Decimal('0.01'))
                    if abs(item.amount - exp_amt) > Decimal('0.50'):
                        has_upstream_error = True
                        break
                    # Skip if billing typo present (qty with hrs unit and time-like fraction)
                    if item.unit.lower().strip().rstrip('.') in {'hrs', 'hours', 'hr', 'hour'}:
                        if item.qty < Decimal('10') and (item.qty % 1) in TIME_TYPO_FRACS:
                            has_upstream_error = True
                            break
                    expected_subtotal += item.amount
                if not has_upstream_error and abs(inv.subtotal - expected_subtotal) > Decimal('1.00'):
                    has_upstream_error = True

                if not has_upstream_error:
                    total_gst = inv.cgst + inv.sgst
                    expected_tax = Decimal('0')
                    for item in inv.line_items:
                        rate = expected_gst_rate(item.hsn)
                        expected_tax += (item.amount * rate / 100).quantize(Decimal('0.01'))

                    tax_diff = abs(total_gst - expected_tax)
                    if tax_diff > Decimal('5'):
                        # Only report as arithmetic_error if the diff can NOT be explained
                        # by a wrong GST slab on any single item (that's wrong_tax_rate)
                        is_wrong_rate = False
                        diff_signed = total_gst - expected_tax
                        for item in inv.line_items:
                            correct_rate = expected_gst_rate(item.hsn)
                            for slab in GST_SLABS:
                                if slab == correct_rate:
                                    continue
                                item_diff = (item.amount * (slab - correct_rate) / 100).quantize(Decimal('0.01'))
                                if abs(diff_signed - item_diff) < Decimal('5'):
                                    is_wrong_rate = True
                                    break
                            if is_wrong_rate:
                                break

                        if not is_wrong_rate:
                            expected_half = (expected_tax / 2).quantize(Decimal('0.01'))
                            findings.append(Finding(
                                category='arithmetic_error',
                                pages=inv.pages,
                                document_refs=[inv.doc_id],
                                description=f"CGST+SGST should be {format_amount(expected_tax)} (CGST={format_amount(expected_half)}, SGST={format_amount(expected_half)}), not {format_amount(total_gst)}",
                                reported_value=format_amount(total_gst),
                                correct_value=format_amount(expected_tax),
                            ))

        return findings
