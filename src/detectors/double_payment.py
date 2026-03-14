"""Detect double payments across bank statements."""
from collections import defaultdict
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount


class DoublePaymentDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # Group all debit transactions by (ref, amount) across all bank statements
        ref_index = defaultdict(list)

        for bs in index.bank_statements:
            for txn in bs.transactions:
                if txn.debit is not None and txn.ref:
                    ref_key = (txn.ref.strip(), str(txn.debit))
                    ref_index[ref_key].append((bs, txn))

        seen = set()

        for key, occurrences in ref_index.items():
            if len(occurrences) < 2:
                continue

            # Find pairs in different bank statements
            for i in range(len(occurrences)):
                for j in range(i + 1, len(occurrences)):
                    bs1, txn1 = occurrences[i]
                    bs2, txn2 = occurrences[j]
                    if bs1.doc_id == bs2.doc_id:
                        continue

                    pair_key = tuple(sorted([bs1.doc_id, bs2.doc_id]))
                    dedup_key = (pair_key, txn1.ref.strip(), str(txn1.debit))
                    if dedup_key in seen:
                        continue
                    seen.add(dedup_key)

                    findings.append(Finding(
                        category='double_payment',
                        pages=bs1.pages + bs2.pages,
                        document_refs=[bs1.doc_id, bs2.doc_id],
                        description=f"Payment ref {txn1.ref} amount {format_amount(txn1.debit)} to '{txn1.description}' appears in both {bs1.doc_id} and {bs2.doc_id}",
                        reported_value=f"{format_amount(txn1.debit)} x 2",
                        correct_value=format_amount(txn1.debit),
                    ))

        return findings
