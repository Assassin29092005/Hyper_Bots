# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Find 200 deliberate errors ("needles") hidden in a 1,000-page Accounts Payable PDF (`gauntlet.pdf`) for HyperAPI Technologies Pvt Ltd (FY 2025-2026). Output `submission.json`.

## Commands

```bash
# Setup
cd D:/HyperBots
source venv/Scripts/activate    # ALWAYS activate venv first

# Run pipeline
python -m src.main

# Output
# -> submission.json (findings JSON)
```

## Architecture

```
src/
  main.py                          # Orchestrator: extract -> index -> detect -> output
  models.py                        # Dataclasses: Invoice, PO, LineItem, Vendor, etc.
  index.py                         # Cross-document lookups (invoices_by_po, vendor_by_gstin, etc.)
  extract/
    pdf_reader.py                  # PyMuPDF: read pages, group by doc ID (footer), classify type
    parsers/
      vendor_master.py             # Pages 3-4: 35 vendors with name, gstin, state, bank, ifsc
      invoice.py                   # TAX INVOICE parser (multi-page, value-before-label totals)
      purchase_order.py            # PURCHASE ORDER parser (value-after-label totals)
      expense_report.py            # EXPENSE REPORT parser (6-line entry pattern)
      bank_statement.py            # BANK STATEMENT parser (7-line transaction pattern)
      credit_debit_note.py         # CREDIT NOTE / DEBIT NOTE parser
  detectors/
    base.py                        # BaseDetector ABC
    arithmetic_error.py            # Easy: qty*rate, subtotal, grand total checks
    billing_typo.py                # Easy: 0.15 hrs -> should be 0.25
    duplicate_line_item.py         # Easy: identical line items within one invoice
    invalid_date.py                # Easy: Feb 31, Sep 31, day 00/32, Feb 29 non-leap
    wrong_tax_rate.py              # Easy: GST rate vs HSN code [NEEDS TUNING]
    po_invoice_mismatch.py         # Medium: invoice rate != PO rate [NEEDS TUNING]
    vendor_name_typo.py            # Medium: fuzzy match vs vendor master
    double_payment.py              # Medium: same payment in 2 bank statements
    ifsc_mismatch.py               # Medium: invoice IFSC != vendor master IFSC
    duplicate_expense.py           # Medium: same expense in 2 reports
    date_cascade.py                # Medium: invoice date before PO date [NEEDS TUNING]
    gstin_state_mismatch.py        # Medium: GSTIN state code != address state
    quantity_accumulation.py       # Evil: sum invoice qty > 120% of PO qty [NEEDS TUNING]
    price_escalation.py            # Evil: all invoices exceed PO rate [NEEDS TUNING]
    balance_drift.py               # Evil: opening != prev closing
    circular_reference.py          # Evil: CN/DN chain loops
    triple_expense_claim.py        # Evil: same expense in 3+ reports
    employee_id_collision.py       # Evil: same ID, different names
    fake_vendor.py                 # Evil: vendor not in master
    phantom_po_reference.py        # Evil: PO doesn't exist
  utils/
    money.py                       # Parse "I1,23,456.78" -> Decimal
    dates.py                       # DD/MM/YYYY validation
    hsn_gst.py                     # HSN -> expected GST rate [NEEDS REWORK]
    gstin.py                       # GSTIN state code mapping

output/                            # (empty, for future use)
```

## PDF Structure (gauntlet.pdf, 1000 pages)

- **Page 1**: Cover
- **Page 2**: Submission format & scoring
- **Pages 3-4**: VENDOR MASTER (35 vendors) - ground truth
- **Pages 5-1000**: ~460 documents grouped by footer doc ID

Actual document counts (from extraction):
- 270 invoices (INV-2025-XXXXX), 65 POs (PO-2025-XXXXX)
- 64 expense reports (EXP-2025-XXXXX), 36 bank statements (BS-2025-XXXXX)
- 16 credit notes (CN-2025-XXXXX), 8 debit notes (DN-2025-XXXXX)
- 42 delivery notes, 24 quotations, 19 receipts (not needle-bearing)

## Key Data Patterns

### Document grouping
Pages are grouped by the document ID on the last non-empty line (footer). Pages with "(Continued)" in the first line are additional pages of the same document.

### Text extraction quirks (PyMuPDF)
- **Invoice totals use value-BEFORE-label**: `[subtotal_value]\nSubtotal:\n[cgst_value]\nCGST:\n...`
- **PO totals use value-AFTER-label**: `Subtotal:\n[value]\nGST:\n[value]\nTOTAL:\n[value]`
- **Line items**: 7-line pattern: `#, description, hsn, qty, unit, rate, amount`
- **Expense entries**: 6-line pattern: `#, date, category, description, city, amount`
- **Bank transactions**: 7-line pattern: `date, description, type, ref, debit, credit, balance`
- **Currency**: `I` prefix = Rupee, lakhs commas: `I1,23,456.78` = 123456.78

### Invoice structure
- ~200 non-PO invoices + ~70 invoices with PO references
- Invoices with same PO ref share identical line items (same descriptions, HSN, rates)
- Multiple invoices per PO represent partial deliveries (different quantities)

### HSN/GST Rates (derived from data via least-squares)
Per-HSN rates in this dataset cluster into standard GST slabs:
- **5%**: 49011010, 995411, 996331, 998511, 998512
- **12%**: 48201010, 85171210, 996311, 998599
- **18%**: 997212, 996312, 997331, 998311-998314, 998411-998412, 998521, 998611, 84713010, 84714110
- **28%**: 84433100, 85044090, 94036000
- **~0%**: 999210

## Needle Categories (20 types, 3 tiers, 200 total, 920 max pts)

### Easy (40 needles, 1 pt each)
| Category | Expected | Detection |
|---|---|---|
| `arithmetic_error` | 12 | qty*rate!=amount, subtotal!=sum, grand_total!=subtotal+cgst+sgst |
| `billing_typo` | 4 | qty=0.15/0.30/0.45 hrs (should be 0.25/0.50/0.75) |
| `duplicate_line_item` | 4 | Identical line item tuple within one invoice |
| `invalid_date` | 10 | Impossible calendar dates in DD/MM/YYYY |
| `wrong_tax_rate` | 10 | Per-item GST rate doesn't match HSN code |

### Medium (60 needles, 3 pts each)
| Category | Expected | Detection |
|---|---|---|
| `po_invoice_mismatch` | 15 | Invoice rate differs from PO rate for matched items |
| `vendor_name_typo` | 10 | Fuzzy match 70-99% vs vendor master |
| `double_payment` | 10 | Same (ref, amount) in 2 different bank statements |
| `ifsc_mismatch` | 5 | Invoice IFSC != vendor master IFSC (match by GSTIN) |
| `duplicate_expense` | 10 | Same (date, description, amount) in 2 expense reports |
| `date_cascade` | 5 | Invoice date < PO date |
| `gstin_state_mismatch` | 5 | GSTIN first 2 digits != address state |

### Evil (100 needles, 7 pts each)
| Category | Expected | Detection |
|---|---|---|
| `quantity_accumulation` | 35 | Sum of invoice qtys per PO line > 120% of PO qty |
| `price_escalation` | 10 | All 4+ invoices for a PO line exceed PO rate |
| `balance_drift` | 15 | Opening balance != previous closing balance |
| `circular_reference` | 8 | CN/DN chain forms a loop |
| `triple_expense_claim` | 10 | Same expense in 3+ reports |
| `employee_id_collision` | 7 | Same employee ID, different names |
| `fake_vendor` | 10 | Vendor not in master (fuzzy <70%) |
| `phantom_po_reference` | 5 | PO ref doesn't exist |

## Scoring
- Match = same category + >=50% document_refs overlap
- Score = weight * (0.4*detection + 0.3*localization + 0.3*diagnosis)
- Pages: +/-1 tolerance; values: 5% numeric tolerance
- False positive penalty: -0.5 per unmatched finding (capped at 20% of earned score)

## Submission Format
```json
{
  "team_id": "HyperBots",
  "findings": [{
    "finding_id": "F-001",
    "category": "arithmetic_error",
    "pages": [47],
    "document_refs": ["INV-2025-00042"],
    "description": "Line item 1 total should be 6000, not 6500.",
    "reported_value": "6500",
    "correct_value": "6000"
  }]
}
```
