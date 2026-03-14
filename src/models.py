"""Data models for all document types."""
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class Vendor:
    number: int
    name: str
    gstin: str
    state: str
    bank: str
    ifsc: str


@dataclass
class LineItem:
    line_no: int
    description: str
    hsn: str
    qty: Decimal
    unit: str
    rate: Decimal
    amount: Decimal


@dataclass
class Invoice:
    doc_id: str
    pages: list[int]
    date: str
    po_reference: str | None
    vendor_name: str
    gstin: str
    pan: str
    address: str
    line_items: list[LineItem] = field(default_factory=list)
    subtotal: Decimal = Decimal('0')
    cgst: Decimal = Decimal('0')
    sgst: Decimal = Decimal('0')
    grand_total: Decimal = Decimal('0')
    bank: str = ''
    ifsc: str = ''
    account: str = ''


@dataclass
class PurchaseOrder:
    doc_id: str
    pages: list[int]
    date: str
    delivery_date: str
    vendor_name: str
    gstin: str
    line_items: list[LineItem] = field(default_factory=list)
    subtotal: Decimal = Decimal('0')
    gst: Decimal = Decimal('0')
    total: Decimal = Decimal('0')


@dataclass
class ExpenseEntry:
    entry_no: int
    date: str
    category: str
    description: str
    city: str
    amount: Decimal


@dataclass
class ExpenseReport:
    doc_id: str
    pages: list[int]
    date: str
    employee: str
    employee_id: str
    department: str
    purpose: str
    city: str
    entries: list[ExpenseEntry] = field(default_factory=list)
    total_claimed: Decimal = Decimal('0')


@dataclass
class BankTransaction:
    date: str
    description: str
    type: str
    ref: str
    debit: Decimal | None
    credit: Decimal | None
    balance: Decimal


@dataclass
class BankStatement:
    doc_id: str
    pages: list[int]
    account_name: str
    account_no: str
    bank: str
    ifsc: str
    period_start: str
    period_end: str
    opening_balance: Decimal
    transactions: list[BankTransaction] = field(default_factory=list)
    total_debit: Decimal = Decimal('0')
    total_credit: Decimal = Decimal('0')
    closing_balance: Decimal = Decimal('0')


@dataclass
class CreditNote:
    doc_id: str
    pages: list[int]
    date: str
    vendor: str
    gstin: str
    original_ref: str
    reason: str
    amount: Decimal


@dataclass
class DebitNote:
    doc_id: str
    pages: list[int]
    date: str
    vendor: str
    gstin: str
    original_ref: str
    reason: str
    amount: Decimal


@dataclass
class Finding:
    category: str
    pages: list[int]
    document_refs: list[str]
    description: str
    reported_value: str
    correct_value: str
