"""Detect balance drift — bank statement opening != previous closing."""
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount
from src.utils.dates import parse_date, date_to_sortable


class BalanceDriftDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # Group bank statements by account
        by_account = {}
        for bs in index.bank_statements:
            acct = bs.account_name or bs.account_no
            if acct not in by_account:
                by_account[acct] = []
            by_account[acct].append(bs)

        for acct, statements in by_account.items():
            # Sort by period start date
            def sort_key(bs):
                pd = parse_date(bs.period_start)
                if pd:
                    return date_to_sortable(pd)
                return (0, 0, 0)

            statements.sort(key=sort_key)

            # Compare consecutive statements
            for i in range(1, len(statements)):
                prev = statements[i - 1]
                curr = statements[i]

                if prev.closing_balance != curr.opening_balance:
                    findings.append(Finding(
                        category='balance_drift',
                        pages=prev.pages + curr.pages,
                        document_refs=[prev.doc_id, curr.doc_id],
                        description=f"Closing balance of {prev.doc_id} ({format_amount(prev.closing_balance)}) != opening balance of {curr.doc_id} ({format_amount(curr.opening_balance)})",
                        reported_value=format_amount(curr.opening_balance),
                        correct_value=format_amount(prev.closing_balance),
                    ))

        return findings
