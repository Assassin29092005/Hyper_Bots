"""Detect invalid/impossible dates."""
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.dates import parse_date


class InvalidDateDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []
        seen = set()

        # Check invoice dates
        for inv in index.invoices:
            self._check_date(inv.date, inv.doc_id, inv.pages, findings, seen)
            for item in inv.line_items:
                # Line items don't typically have dates, skip
                pass

        # Check PO dates
        for po in index.purchase_orders:
            self._check_date(po.date, po.doc_id, po.pages, findings, seen)
            self._check_date(po.delivery_date, po.doc_id, po.pages, findings, seen)

        # Check expense report dates
        for exp in index.expense_reports:
            self._check_date(exp.date, exp.doc_id, exp.pages, findings, seen)
            for entry in exp.entries:
                self._check_date(entry.date, exp.doc_id, exp.pages, findings, seen)

        # Check bank statement dates
        for bs in index.bank_statements:
            for txn in bs.transactions:
                self._check_date(txn.date, bs.doc_id, bs.pages, findings, seen)

        # Check credit/debit note dates
        for cn in index.credit_notes:
            self._check_date(cn.date, cn.doc_id, cn.pages, findings, seen)
        for dn in index.debit_notes:
            self._check_date(dn.date, dn.doc_id, dn.pages, findings, seen)

        return findings

    def _check_date(self, date_str: str, doc_id: str, pages: list[int],
                    findings: list[Finding], seen: set):
        if not date_str:
            return
        parsed = parse_date(date_str)
        if parsed and not parsed.valid:
            key = (doc_id, date_str)
            if key in seen:
                return
            seen.add(key)
            findings.append(Finding(
                category='invalid_date',
                pages=pages,
                document_refs=[doc_id],
                description=f"Invalid date {date_str}: {parsed.reason}",
                reported_value=date_str,
                correct_value=f"Valid date needed ({parsed.reason})",
            ))
