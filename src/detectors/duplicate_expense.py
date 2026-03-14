"""Detect duplicate expense entries across expense reports."""
from collections import defaultdict
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount


class DuplicateExpenseDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # Group expense entries by (date, description, amount)
        expense_index = defaultdict(list)
        for exp in index.expense_reports:
            for entry in exp.entries:
                key = (entry.date, entry.description, str(entry.amount))
                expense_index[key].append((exp, entry))

        # Find entries appearing in exactly 2 different reports
        seen = set()
        for key, occurrences in expense_index.items():
            if len(occurrences) < 2:
                continue

            # Get distinct report IDs
            report_ids = set()
            for exp, entry in occurrences:
                report_ids.add(exp.doc_id)

            if len(report_ids) >= 2:
                reports = []
                seen_rids = set()
                for exp, entry in occurrences:
                    if exp.doc_id not in seen_rids:
                        reports.append((exp, entry))
                        seen_rids.add(exp.doc_id)

                # Only report as duplicate_expense if exactly 2 reports
                # (3+ will be caught by triple_expense_claim)
                if len(reports) == 2:
                    exp1, entry1 = reports[0]
                    exp2, entry2 = reports[1]
                    pair_key = (tuple(sorted([exp1.doc_id, exp2.doc_id])), key)
                    if pair_key in seen:
                        continue
                    seen.add(pair_key)

                    findings.append(Finding(
                        category='duplicate_expense',
                        pages=exp1.pages + exp2.pages,
                        document_refs=[exp1.doc_id, exp2.doc_id],
                        description=f"Expense '{entry1.description}' on {entry1.date} for {format_amount(entry1.amount)} claimed in both {exp1.doc_id} and {exp2.doc_id}",
                        reported_value=f"{format_amount(entry1.amount)} x 2",
                        correct_value=format_amount(entry1.amount),
                    ))

        return findings
