"""Detect triple expense claims — same expense in 3+ reports."""
from collections import defaultdict
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount
from rapidfuzz import fuzz


class TripleExpenseClaimDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # Group expense entries by (description, amount) — ignoring date,
        # since the same expense is submitted to different reports possibly 
        # with different dates
        expense_groups = defaultdict(list)
        for exp in index.expense_reports:
            for entry in exp.entries:
                key = (entry.description.strip().lower(), str(entry.amount))
                expense_groups[key].append((exp, entry))

        for key, occurrences in expense_groups.items():
            # Get distinct report IDs
            reports = {}
            for exp, entry in occurrences:
                if exp.doc_id not in reports:
                    reports[exp.doc_id] = (exp, entry)

            if len(reports) >= 3:
                all_pages = []
                all_refs = []
                for doc_id, (exp, entry) in reports.items():
                    all_pages.extend(exp.pages)
                    all_refs.append(doc_id)

                entry = list(reports.values())[0][1]
                findings.append(Finding(
                    category='triple_expense_claim',
                    pages=all_pages,
                    document_refs=all_refs,
                    description=f"Expense '{entry.description}' for {format_amount(entry.amount)} claimed in {len(reports)} reports: {', '.join(all_refs)}",
                    reported_value=f"{format_amount(entry.amount)} x {len(reports)}",
                    correct_value=format_amount(entry.amount),
                ))

        # Also try fuzzy matching within same-amount groups
        amt_groups = defaultdict(list)
        for exp in index.expense_reports:
            for entry in exp.entries:
                amt_groups[str(entry.amount)].append((exp, entry))

        reported_keys = set(k for k in expense_groups.keys()
                           if len(set(e[0].doc_id for e in expense_groups[k])) >= 3)

        for amt, group in amt_groups.items():
            if len(group) < 3:
                continue
            used = set()
            for i in range(len(group)):
                if i in used:
                    continue
                cluster = [group[i]]
                used.add(i)
                for j in range(i + 1, len(group)):
                    if j in used:
                        continue
                    if fuzz.ratio(
                        group[i][1].description.lower(),
                        group[j][1].description.lower()
                    ) >= 80:
                        cluster.append(group[j])
                        used.add(j)

                distinct_reports = {}
                for exp, entry in cluster:
                    if exp.doc_id not in distinct_reports:
                        distinct_reports[exp.doc_id] = (exp, entry)

                if len(distinct_reports) < 3:
                    continue

                # Check if this cluster was already found by exact matching
                base_key = (cluster[0][1].description.strip().lower(), amt)
                if base_key in reported_keys:
                    continue

                all_pages = []
                all_refs = []
                for doc_id, (exp, entry) in distinct_reports.items():
                    all_pages.extend(exp.pages)
                    all_refs.append(doc_id)

                entry = list(distinct_reports.values())[0][1]
                findings.append(Finding(
                    category='triple_expense_claim',
                    pages=all_pages,
                    document_refs=all_refs,
                    description=f"Expense '{entry.description}' for {format_amount(entry.amount)} claimed in {len(distinct_reports)} reports: {', '.join(all_refs)}",
                    reported_value=f"{format_amount(entry.amount)} x {len(distinct_reports)}",
                    correct_value=format_amount(entry.amount),
                ))

        return findings
