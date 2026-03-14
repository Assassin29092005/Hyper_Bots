"""Parse PURCHASE ORDER documents."""
import re
from decimal import Decimal
from src.models import PurchaseOrder, LineItem
from src.utils.money import parse_amount


def _find_value_after_label(lines: list[str], label: str) -> str:
    for i, line in enumerate(lines):
        if line.strip() == label and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ''


def _parse_line_items(lines: list[str], start_idx: int) -> tuple[list[LineItem], int]:
    """Parse PO line items (same 7-line pattern as invoices)."""
    items = []
    i = start_idx
    while i + 6 < len(lines):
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


def parse_purchase_order(pages: list[str], doc_id: str, page_indices: list[int]) -> PurchaseOrder:
    """Parse a PURCHASE ORDER from one or more pages."""
    all_lines = []
    for idx in page_indices:
        all_lines.append(pages[idx].split('\n'))

    first_page = all_lines[0]

    date = _find_value_after_label(first_page, 'Date:')
    delivery_date = _find_value_after_label(first_page, 'Delivery Date:')
    vendor_name = ''
    gstin = ''

    # Parse vendor section
    in_vendor = False
    for i, line in enumerate(first_page):
        ls = line.strip()
        if ls == 'VENDOR':
            in_vendor = True
            continue
        if ls == 'SHIP TO':
            break
        if in_vendor:
            if ls == 'Name:' and i + 1 < len(first_page):
                vendor_name = first_page[i + 1].strip()
            elif ls == 'GSTIN:' and i + 1 < len(first_page):
                gstin = first_page[i + 1].strip()

    # Parse line items from all pages
    all_items = []
    subtotal = Decimal('0')
    gst = Decimal('0')
    total = Decimal('0')

    for page_lines in all_lines:
        # Find "Amount" header end
        start = None
        for i, line in enumerate(page_lines):
            if line.strip() == 'Amount' and i > 0:
                start = i + 1
                break
        if start is not None:
            items, _ = _parse_line_items(page_lines, start)
            all_items.extend(items)

        # PO totals use value-AFTER-label pattern:
        # Subtotal:\n<value>\nGST:\n<value>\nTOTAL:\n<value>
        for i, line in enumerate(page_lines):
            ls = line.strip()
            if ls == 'Subtotal:' and i + 1 < len(page_lines):
                subtotal = parse_amount(page_lines[i + 1].strip())
            elif ls == 'GST:' and i + 1 < len(page_lines):
                gst = parse_amount(page_lines[i + 1].strip())
            elif ls == 'TOTAL:' and i + 1 < len(page_lines):
                total = parse_amount(page_lines[i + 1].strip())

    return PurchaseOrder(
        doc_id=doc_id,
        pages=[idx + 1 for idx in page_indices],
        date=date,
        delivery_date=delivery_date,
        vendor_name=vendor_name,
        gstin=gstin,
        line_items=all_items,
        subtotal=subtotal,
        gst=gst,
        total=total,
    )
