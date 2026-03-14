"""Parse TAX INVOICE documents."""
import re
from decimal import Decimal
from src.models import Invoice, LineItem
from src.utils.money import parse_amount


def _find_value_after_label(lines: list[str], label: str) -> str:
    """Find a label line and return the next line's value."""
    for i, line in enumerate(lines):
        if line.strip() == label and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ''


def _parse_line_items_from_lines(lines: list[str], start_idx: int) -> tuple[list[LineItem], int]:
    """Parse line items starting from start_idx.

    Line items follow a 7-line pattern:
      item_number, description, hsn, qty, unit, rate, amount

    Returns (line_items, end_index).
    """
    items = []
    i = start_idx

    while i + 6 < len(lines):
        # Item number should be a digit
        num_line = lines[i].strip()
        if not re.match(r'^\d+$', num_line):
            break

        line_no = int(num_line)
        description = lines[i + 1].strip()
        hsn = lines[i + 2].strip()
        qty_str = lines[i + 3].strip()
        unit = lines[i + 4].strip()
        rate_str = lines[i + 5].strip()
        amount_str = lines[i + 6].strip()

        # Validate: rate and amount should start with 'I' (rupee)
        if not rate_str.startswith('I') and not rate_str.startswith('-'):
            break

        items.append(LineItem(
            line_no=line_no,
            description=description,
            hsn=hsn,
            qty=Decimal(qty_str) if qty_str else Decimal('0'),
            unit=unit,
            rate=parse_amount(rate_str),
            amount=parse_amount(amount_str),
        ))
        i += 7

    return items, i


def parse_invoice(pages: list[str], doc_id: str, page_indices: list[int]) -> Invoice:
    """Parse a TAX INVOICE from one or more pages."""
    all_lines = []
    for idx in page_indices:
        all_lines.append(pages[idx].split('\n'))

    first_page_lines = all_lines[0]

    # Extract header fields from first page
    date = _find_value_after_label(first_page_lines, 'Date:')
    po_ref = _find_value_after_label(first_page_lines, 'PO Reference:')
    if not po_ref or po_ref in ('VENDOR DETAILS', 'Name:'):
        po_ref = None

    vendor_name = ''
    gstin = ''
    pan = ''
    address = ''

    # Parse vendor details section
    in_vendor = False
    for i, line in enumerate(first_page_lines):
        ls = line.strip()
        if ls == 'VENDOR DETAILS':
            in_vendor = True
            continue
        if ls == 'BILL TO':
            break
        if in_vendor:
            if ls == 'Name:' and i + 1 < len(first_page_lines):
                vendor_name = first_page_lines[i + 1].strip()
            elif ls == 'GSTIN:' and i + 1 < len(first_page_lines):
                gstin = first_page_lines[i + 1].strip()
            elif ls == 'PAN:' and i + 1 < len(first_page_lines):
                pan = first_page_lines[i + 1].strip()
            elif ls == 'Address:' and i + 1 < len(first_page_lines):
                address = first_page_lines[i + 1].strip()

    # Parse line items from all pages
    all_line_items = []
    subtotal = Decimal('0')
    cgst = Decimal('0')
    sgst = Decimal('0')
    grand_total = Decimal('0')
    bank = ''
    ifsc = ''
    account = ''

    for page_lines in all_lines:
        # Find start of line items (after header row "Amount")
        start = None
        for i, line in enumerate(page_lines):
            if line.strip() == 'Amount' and i > 0:
                # Check if previous lines are the header row
                start = i + 1
                break

        if start is not None:
            items, end_idx = _parse_line_items_from_lines(page_lines, start)
            all_line_items.extend(items)

        # Parse totals section (invoice uses value-before-label pattern)
        # Pattern: [value]\nSubtotal:\n[value]\nCGST:\n[value]\nSGST:\n[value]\nGRAND TOTAL:
        for i, line in enumerate(page_lines):
            ls = line.strip()
            if ls == 'Subtotal:' and i >= 1:
                subtotal = parse_amount(page_lines[i - 1].strip())
            elif ls == 'CGST:' and i >= 1:
                cgst = parse_amount(page_lines[i - 1].strip())
            elif ls == 'SGST:' and i >= 1:
                sgst = parse_amount(page_lines[i - 1].strip())
            elif ls == 'GRAND TOTAL:' and i >= 1:
                grand_total = parse_amount(page_lines[i - 1].strip())

        # Parse bank details
        for i, line in enumerate(page_lines):
            ls = line.strip()
            if ls == 'BANK DETAILS FOR PAYMENT':
                # Next lines: Bank: <val>, IFSC: <val>, Account: <val>
                for j in range(i + 1, min(i + 10, len(page_lines))):
                    jl = page_lines[j].strip()
                    if jl == 'Bank:' and j + 1 < len(page_lines):
                        bank = page_lines[j + 1].strip()
                    elif jl == 'IFSC:' and j + 1 < len(page_lines):
                        ifsc = page_lines[j + 1].strip()
                    elif jl == 'Account:' and j + 1 < len(page_lines):
                        account = page_lines[j + 1].strip()
                break

    return Invoice(
        doc_id=doc_id,
        pages=[idx + 1 for idx in page_indices],  # 1-based
        date=date,
        po_reference=po_ref,
        vendor_name=vendor_name,
        gstin=gstin,
        pan=pan,
        address=address,
        line_items=all_line_items,
        subtotal=subtotal,
        cgst=cgst,
        sgst=sgst,
        grand_total=grand_total,
        bank=bank,
        ifsc=ifsc,
        account=account,
    )
