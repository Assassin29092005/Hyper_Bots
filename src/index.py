"""Cross-document index for efficient lookups."""
from collections import defaultdict
from dataclasses import dataclass, field
from src.models import (
    Vendor, Invoice, PurchaseOrder, ExpenseReport,
    BankStatement, CreditNote, DebitNote,
)


@dataclass
class DocumentIndex:
    vendors: list[Vendor] = field(default_factory=list)
    vendor_by_name: dict[str, Vendor] = field(default_factory=dict)
    vendor_by_gstin: dict[str, Vendor] = field(default_factory=dict)
    vendor_names: list[str] = field(default_factory=list)

    invoices: list[Invoice] = field(default_factory=list)
    invoices_by_id: dict[str, Invoice] = field(default_factory=dict)
    invoices_by_po: dict[str, list[Invoice]] = field(default_factory=dict)

    purchase_orders: list[PurchaseOrder] = field(default_factory=list)
    po_by_id: dict[str, PurchaseOrder] = field(default_factory=dict)

    expense_reports: list[ExpenseReport] = field(default_factory=list)

    bank_statements: list[BankStatement] = field(default_factory=list)

    credit_notes: list[CreditNote] = field(default_factory=list)
    debit_notes: list[DebitNote] = field(default_factory=list)
    cn_dn_by_id: dict[str, CreditNote | DebitNote] = field(default_factory=dict)

    all_po_ids: set[str] = field(default_factory=set)
    all_invoice_ids: set[str] = field(default_factory=set)


def build_index(
    vendors: list[Vendor],
    invoices: list[Invoice],
    purchase_orders: list[PurchaseOrder],
    expense_reports: list[ExpenseReport],
    bank_statements: list[BankStatement],
    credit_notes: list[CreditNote],
    debit_notes: list[DebitNote],
) -> DocumentIndex:
    idx = DocumentIndex()

    # Vendors
    idx.vendors = vendors
    idx.vendor_names = [v.name for v in vendors]
    for v in vendors:
        idx.vendor_by_name[v.name.lower()] = v
        idx.vendor_by_gstin[v.gstin] = v

    # Invoices
    idx.invoices = invoices
    inv_by_po = defaultdict(list)
    for inv in invoices:
        idx.invoices_by_id[inv.doc_id] = inv
        idx.all_invoice_ids.add(inv.doc_id)
        if inv.po_reference:
            inv_by_po[inv.po_reference].append(inv)
    idx.invoices_by_po = dict(inv_by_po)

    # Purchase Orders
    idx.purchase_orders = purchase_orders
    for po in purchase_orders:
        idx.po_by_id[po.doc_id] = po
        idx.all_po_ids.add(po.doc_id)

    # Expense Reports
    idx.expense_reports = expense_reports

    # Bank Statements
    idx.bank_statements = bank_statements

    # Credit & Debit Notes
    idx.credit_notes = credit_notes
    idx.debit_notes = debit_notes
    for cn in credit_notes:
        idx.cn_dn_by_id[cn.doc_id] = cn
    for dn in debit_notes:
        idx.cn_dn_by_id[dn.doc_id] = dn

    return idx
