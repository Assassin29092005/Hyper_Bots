"""Parse EXPENSE REPORT documents."""
import re
from decimal import Decimal
from src.models import ExpenseReport, ExpenseEntry
from src.utils.money import parse_amount


def _find_value_after_label(lines: list[str], label: str) -> str:
    for i, line in enumerate(lines):
        if line.strip() == label and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ''


def _parse_expense_entries(lines: list[str], start_idx: int) -> list[ExpenseEntry]:
    """Parse expense entries (6-line pattern: #, date, category, description, city, amount)."""
    entries = []
    i = start_idx
    while i + 5 < len(lines):
        num_line = lines[i].strip()
        if not re.match(r'^\d+$', num_line):
            break
        entry_no = int(num_line)
        date = lines[i + 1].strip()
        category = lines[i + 2].strip()
        description = lines[i + 3].strip()
        city = lines[i + 4].strip()
        amount_str = lines[i + 5].strip()
        if not amount_str.startswith('I'):
            break
        entries.append(ExpenseEntry(
            entry_no=entry_no,
            date=date,
            category=category,
            description=description,
            city=city,
            amount=parse_amount(amount_str),
        ))
        i += 6
    return entries


def parse_expense_report(pages: list[str], doc_id: str, page_indices: list[int]) -> ExpenseReport:
    """Parse an EXPENSE REPORT from one or more pages."""
    all_lines = []
    for idx in page_indices:
        all_lines.append(pages[idx].split('\n'))

    first_page = all_lines[0]

    date = _find_value_after_label(first_page, 'Date:')
    employee = _find_value_after_label(first_page, 'Employee:')
    employee_id = _find_value_after_label(first_page, 'Employee ID:')
    department = _find_value_after_label(first_page, 'Department:')
    purpose = _find_value_after_label(first_page, 'Purpose:')
    city = _find_value_after_label(first_page, 'City:')

    all_entries = []
    total_claimed = Decimal('0')

    for page_lines in all_lines:
        # Find start after "Amount" header
        start = None
        for i, line in enumerate(page_lines):
            if line.strip() == 'Amount' and i > 0:
                start = i + 1
                break
        if start is not None:
            entries = _parse_expense_entries(page_lines, start)
            all_entries.extend(entries)

        # Find total claimed
        for i, line in enumerate(page_lines):
            if line.strip() == 'TOTAL CLAIMED:' and i + 1 < len(page_lines):
                total_claimed = parse_amount(page_lines[i + 1].strip())

    return ExpenseReport(
        doc_id=doc_id,
        pages=[idx + 1 for idx in page_indices],
        date=date,
        employee=employee,
        employee_id=employee_id,
        department=department,
        purpose=purpose,
        city=city,
        entries=all_entries,
        total_claimed=total_claimed,
    )
