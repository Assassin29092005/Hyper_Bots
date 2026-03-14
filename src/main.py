"""Main pipeline orchestrator."""
import json
import sys
import time
from pathlib import Path

from src.extract.pdf_reader import read_all_pages, group_pages, classify_groups
from src.extract.parsers.vendor_master import parse_vendor_master
from src.extract.parsers.invoice import parse_invoice
from src.extract.parsers.purchase_order import parse_purchase_order
from src.extract.parsers.expense_report import parse_expense_report
from src.extract.parsers.bank_statement import parse_bank_statement
from src.extract.parsers.credit_debit_note import parse_credit_note, parse_debit_note
from src.index import build_index

# Detectors — Easy
from src.detectors.arithmetic_error import ArithmeticErrorDetector
from src.detectors.billing_typo import BillingTypoDetector
from src.detectors.duplicate_line_item import DuplicateLineItemDetector
from src.detectors.invalid_date import InvalidDateDetector
from src.detectors.wrong_tax_rate import WrongTaxRateDetector

# Detectors — Medium
from src.detectors.po_invoice_mismatch import POInvoiceMismatchDetector
from src.detectors.vendor_name_typo import VendorNameTypoDetector
from src.detectors.double_payment import DoublePaymentDetector
from src.detectors.ifsc_mismatch import IFSCMismatchDetector
from src.detectors.duplicate_expense import DuplicateExpenseDetector
from src.detectors.date_cascade import DateCascadeDetector
from src.detectors.gstin_state_mismatch import GSTINStateMismatchDetector

# Detectors — Evil
from src.detectors.quantity_accumulation import QuantityAccumulationDetector
from src.detectors.price_escalation import PriceEscalationDetector
from src.detectors.balance_drift import BalanceDriftDetector
from src.detectors.circular_reference import CircularReferenceDetector
from src.detectors.triple_expense_claim import TripleExpenseClaimDetector
from src.detectors.employee_id_collision import EmployeeIDCollisionDetector
from src.detectors.fake_vendor import FakeVendorDetector
from src.detectors.phantom_po_reference import PhantomPOReferenceDetector


def main():
    pdf_path = "gauntlet.pdf"
    output_path = "submission.json"
    team_id = "HyperBots"

    t0 = time.time()

    # ── Stage 1: Extract ──────────────────────────────────────────
    print("[1/4] Reading PDF...")
    pages = read_all_pages(pdf_path)
    print(f"  Read {len(pages)} pages in {time.time()-t0:.1f}s")

    print("[1/4] Parsing vendor master...")
    vendors = parse_vendor_master(pages)
    print(f"  Found {len(vendors)} vendors")

    print("[1/4] Grouping pages by document ID...")
    groups = group_pages(pages)
    classified = classify_groups(pages, groups)

    for doc_type, docs in sorted(classified.items()):
        print(f"  {doc_type}: {len(docs)} documents")

    # ── Stage 2: Parse documents ──────────────────────────────────
    print("\n[2/4] Parsing documents...")
    t1 = time.time()

    invoices = []
    for doc in classified.get('invoice', []):
        try:
            inv = parse_invoice(pages, doc['doc_id'], doc['page_indices'])
            invoices.append(inv)
        except Exception as e:
            print(f"  WARNING: Failed to parse invoice {doc['doc_id']}: {e}")

    purchase_orders = []
    for doc in classified.get('purchase_order', []):
        try:
            po = parse_purchase_order(pages, doc['doc_id'], doc['page_indices'])
            purchase_orders.append(po)
        except Exception as e:
            print(f"  WARNING: Failed to parse PO {doc['doc_id']}: {e}")

    expense_reports = []
    for doc in classified.get('expense_report', []):
        try:
            exp = parse_expense_report(pages, doc['doc_id'], doc['page_indices'])
            expense_reports.append(exp)
        except Exception as e:
            print(f"  WARNING: Failed to parse expense report {doc['doc_id']}: {e}")

    bank_statements = []
    for doc in classified.get('bank_statement', []):
        try:
            bs = parse_bank_statement(pages, doc['doc_id'], doc['page_indices'])
            bank_statements.append(bs)
        except Exception as e:
            print(f"  WARNING: Failed to parse bank statement {doc['doc_id']}: {e}")

    credit_notes = []
    for doc in classified.get('credit_note', []):
        try:
            cn = parse_credit_note(pages, doc['doc_id'], doc['page_indices'])
            credit_notes.append(cn)
        except Exception as e:
            print(f"  WARNING: Failed to parse credit note {doc['doc_id']}: {e}")

    debit_notes = []
    for doc in classified.get('debit_note', []):
        try:
            dn = parse_debit_note(pages, doc['doc_id'], doc['page_indices'])
            debit_notes.append(dn)
        except Exception as e:
            print(f"  WARNING: Failed to parse debit note {doc['doc_id']}: {e}")

    print(f"  Parsed: {len(invoices)} invoices, {len(purchase_orders)} POs, "
          f"{len(expense_reports)} expense reports, {len(bank_statements)} bank statements, "
          f"{len(credit_notes)} credit notes, {len(debit_notes)} debit notes")
    print(f"  Parsing took {time.time()-t1:.1f}s")

    # ── Stage 3: Build Index ──────────────────────────────────────
    print("\n[3/4] Building cross-document index...")
    index = build_index(vendors, invoices, purchase_orders, expense_reports,
                        bank_statements, credit_notes, debit_notes)
    print(f"  Invoices with PO refs: {len(index.invoices_by_po)}")
    print(f"  Total PO IDs: {len(index.all_po_ids)}")

    # ── Stage 4: Detect Needles ───────────────────────────────────
    print("\n[4/4] Running detectors...")
    t2 = time.time()

    detectors = [
        # Easy (40 pts)
        ("arithmetic_error", ArithmeticErrorDetector()),
        ("billing_typo", BillingTypoDetector()),
        ("duplicate_line_item", DuplicateLineItemDetector()),
        ("invalid_date", InvalidDateDetector()),
        ("wrong_tax_rate", WrongTaxRateDetector()),
        # Medium (180 pts)
        ("po_invoice_mismatch", POInvoiceMismatchDetector()),
        ("vendor_name_typo", VendorNameTypoDetector()),
        ("double_payment", DoublePaymentDetector()),
        ("ifsc_mismatch", IFSCMismatchDetector()),
        ("duplicate_expense", DuplicateExpenseDetector()),
        ("date_cascade", DateCascadeDetector()),
        ("gstin_state_mismatch", GSTINStateMismatchDetector()),
        # Evil (700 pts)
        ("quantity_accumulation", QuantityAccumulationDetector()),
        ("price_escalation", PriceEscalationDetector()),
        ("balance_drift", BalanceDriftDetector()),
        ("circular_reference", CircularReferenceDetector()),
        ("triple_expense_claim", TripleExpenseClaimDetector()),
        ("employee_id_collision", EmployeeIDCollisionDetector()),
        ("fake_vendor", FakeVendorDetector()),
        ("phantom_po_reference", PhantomPOReferenceDetector()),
    ]

    all_findings = []
    for name, detector in detectors:
        try:
            results = detector.detect(index)
            print(f"  {name}: {len(results)} findings")
            all_findings.extend(results)
        except Exception as e:
            print(f"  ERROR in {name}: {e}")
            import traceback
            traceback.print_exc()

    print(f"\n  Detection took {time.time()-t2:.1f}s")
    print(f"  Total findings: {len(all_findings)}")

    # ── Stage 5: Output ──────────────────────────────────────────
    submission = {
        "team_id": team_id,
        "findings": []
    }

    for i, f in enumerate(all_findings, 1):
        submission["findings"].append({
            "finding_id": f"F-{i:03d}",
            "category": f.category,
            "pages": f.pages,
            "document_refs": f.document_refs,
            "description": f.description,
            "reported_value": f.reported_value,
            "correct_value": f.correct_value,
        })

    with open(output_path, 'w') as fp:
        json.dump(submission, fp, indent=2)

    print(f"\nDone! {len(all_findings)} findings written to {output_path}")

    # Summary by category
    from collections import Counter
    cats = Counter(f.category for f in all_findings)
    print("\n-- Summary by category --")
    tier_weights = {
        'arithmetic_error': 1, 'billing_typo': 1, 'duplicate_line_item': 1,
        'invalid_date': 1, 'wrong_tax_rate': 1,
        'po_invoice_mismatch': 3, 'vendor_name_typo': 3, 'double_payment': 3,
        'ifsc_mismatch': 3, 'duplicate_expense': 3, 'date_cascade': 3,
        'gstin_state_mismatch': 3,
        'quantity_accumulation': 7, 'price_escalation': 7, 'balance_drift': 7,
        'circular_reference': 7, 'triple_expense_claim': 7, 'employee_id_collision': 7,
        'fake_vendor': 7, 'phantom_po_reference': 7,
    }
    total_potential = 0
    for cat, count in sorted(cats.items()):
        weight = tier_weights.get(cat, 1)
        potential = count * weight
        total_potential += potential
        print(f"  {cat}: {count} findings (max {potential} pts)")
    print(f"\n  Total potential score: {total_potential} pts (max 920)")
    print(f"  Total time: {time.time()-t0:.1f}s")


if __name__ == '__main__':
    main()
