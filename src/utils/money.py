"""Parse Indian currency format: I1,23,456.78 -> Decimal(123456.78)"""
from decimal import Decimal, InvalidOperation
import re


def parse_amount(s: str) -> Decimal:
    """Parse Indian rupee amount string to Decimal.

    Handles: I1,23,456.78, -I500.00, 1,234.56, plain numbers.
    The 'I' prefix represents the Rupee symbol in the PDF text.
    """
    if not s or s.strip() == '-':
        return Decimal('0')
    s = s.strip()
    negative = s.startswith('-')
    s = s.lstrip('-').strip()
    # Remove rupee symbol prefix
    if s.startswith('I'):
        s = s[1:]
    # Remove all commas (Indian lakhs format: 1,23,456.78)
    s = s.replace(',', '')
    try:
        val = Decimal(s)
    except InvalidOperation:
        return Decimal('0')
    return -val if negative else val


def format_amount(val: Decimal) -> str:
    """Format Decimal back to readable string."""
    return f"{val:.2f}"
