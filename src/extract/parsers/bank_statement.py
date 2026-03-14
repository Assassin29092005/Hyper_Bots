"""Parse BANK STATEMENT documents."""
import re
from decimal import Decimal
from src.models import BankStatement, BankTransaction
from src.utils.money import parse_amount
from src.utils.dates import DATE_PATTERN


def _find_value_after_label(lines: list[str], label: str) -> str:
    for i, line in enumerate(lines):
        if line.strip() == label and i + 1 < len(lines):
            return lines[i + 1].strip()
    return ''


def _parse_transactions(lines: list[str], start_idx: int) -> list[BankTransaction]:
    """Parse bank transactions. Normal = 7-line pattern; EMI/LOAN = 6-line (type+ref merged)."""
    txns = []
    i = start_idx
    while i < len(lines):
        date_line = lines[i].strip()
        if not DATE_PATTERN.match(date_line):
            break

        description = lines[i + 1].strip() if i + 1 < len(lines) else ''
        type_line = lines[i + 2].strip() if i + 2 < len(lines) else ''

        # EMI/LOAN transactions merge type and ref on one line (6-line pattern)
        if type_line.startswith('EMI/LOAN'):
            if i + 5 >= len(lines):
                break
            txn_type = 'EMI/LOAN'
            ref = type_line.split(None, 1)[1] if ' ' in type_line else type_line
            debit_str = lines[i + 3].strip()
            credit_str = lines[i + 4].strip()
            balance_str = lines[i + 5].strip()
            step = 6
        else:
            if i + 6 >= len(lines):
                break
            txn_type = type_line
            ref = lines[i + 3].strip()
            debit_str = lines[i + 4].strip()
            credit_str = lines[i + 5].strip()
            balance_str = lines[i + 6].strip()
            step = 7

        debit = None if debit_str == '-' else parse_amount(debit_str)
        credit = None if credit_str == '-' else parse_amount(credit_str)
        balance = parse_amount(balance_str)

        txns.append(BankTransaction(
            date=date_line,
            description=description,
            type=txn_type,
            ref=ref,
            debit=debit,
            credit=credit,
            balance=balance,
        ))
        i += step
    return txns


def parse_bank_statement(pages: list[str], doc_id: str, page_indices: list[int]) -> BankStatement:
    """Parse a BANK STATEMENT from one or more pages."""
    all_lines = []
    for idx in page_indices:
        all_lines.append(pages[idx].split('\n'))

    first_page = all_lines[0]

    account_name = _find_value_after_label(first_page, 'Account:')
    account_no = _find_value_after_label(first_page, 'Account No:')
    bank = _find_value_after_label(first_page, 'Bank:')
    ifsc = _find_value_after_label(first_page, 'IFSC:')
    period = _find_value_after_label(first_page, 'Period:')
    opening_balance = parse_amount(_find_value_after_label(first_page, 'Opening Balance:'))

    # Parse period into start/end
    period_start = ''
    period_end = ''
    if ' to ' in period:
        parts = period.split(' to ')
        period_start = parts[0].strip()
        period_end = parts[1].strip()

    all_txns = []
    total_debit = Decimal('0')
    total_credit = Decimal('0')
    closing_balance = Decimal('0')

    for page_lines in all_lines:
        # Find start after "Balance" header
        start = None
        for i, line in enumerate(page_lines):
            if line.strip() == 'Balance' and i > 0:
                start = i + 1
                break
        if start is not None:
            txns = _parse_transactions(page_lines, start)
            all_txns.extend(txns)

        # Parse summary totals
        for i, line in enumerate(page_lines):
            ls = line.strip()
            if ls == 'Total Debit:' and i + 1 < len(page_lines):
                total_debit = parse_amount(page_lines[i + 1].strip())
            elif ls == 'Total Credit:' and i + 1 < len(page_lines):
                total_credit = parse_amount(page_lines[i + 1].strip())
            elif ls == 'Closing Balance:' and i + 1 < len(page_lines):
                closing_balance = parse_amount(page_lines[i + 1].strip())

    return BankStatement(
        doc_id=doc_id,
        pages=[idx + 1 for idx in page_indices],
        account_name=account_name,
        account_no=account_no,
        bank=bank,
        ifsc=ifsc,
        period_start=period_start,
        period_end=period_end,
        opening_balance=opening_balance,
        transactions=all_txns,
        total_debit=total_debit,
        total_credit=total_credit,
        closing_balance=closing_balance,
    )
