"""Detect billing typos — hours logged as decimal instead of time format."""
from decimal import Decimal
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector
from src.utils.money import format_amount

# Common time-to-decimal misinterpretations
# 0:15 = 0.25 hrs, written as 0.15
# 0:30 = 0.50 hrs, written as 0.30
# 0:45 = 0.75 hrs, written as 0.45
TIME_TYPOS = {
    Decimal('0.15'): Decimal('0.25'),
    Decimal('0.30'): Decimal('0.50'),
    Decimal('0.45'): Decimal('0.75'),
}

# All possible hour unit labels (case-insensitive comparison)
HOUR_UNITS = {'hrs', 'hours', 'hr', 'hour', 'hrs.', 'hr.'}


class BillingTypoDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        for inv in index.invoices:
            for item in inv.line_items:
                if item.unit.lower().strip().rstrip('.') in {'hrs', 'hours', 'hr', 'hour'}:
                    # Check fractional part for time-to-decimal typos
                    # Only for small quantities (<10 hrs) where this pattern is meaningful
                    if item.qty >= Decimal('10'):
                        continue
                    frac = item.qty % 1
                    if frac in TIME_TYPOS:
                        correct_qty = (item.qty - frac) + TIME_TYPOS[frac]
                        correct_amount = (correct_qty * item.rate).quantize(Decimal('0.01'))
                        mins = int(frac * 100)
                        findings.append(Finding(
                            category='billing_typo',
                            pages=inv.pages,
                            document_refs=[inv.doc_id],
                            description=f"Line item {item.line_no}: {item.qty} hours looks like time notation ({int(item.qty - frac)}:{mins:02d}), should be {correct_qty} hours. Amount should be {format_amount(correct_amount)}",
                            reported_value=str(item.qty),
                            correct_value=str(correct_qty),
                        ))

        return findings
