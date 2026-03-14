"""HSN/SAC code to expected GST rate mapping.

Rates derived from the gauntlet.pdf dataset via least-squares clustering
into standard GST slabs (0%, 5%, 12%, 18%, 28%).
"""
from decimal import Decimal

# Exact per-HSN/SAC code rates from the dataset
HSN_GST_RATES: dict[str, Decimal] = {
    # 5% GST
    '49011010': Decimal('5'),
    '995411':   Decimal('5'),
    '996331':   Decimal('5'),
    '998511':   Decimal('5'),
    '998512':   Decimal('5'),
    # 12% GST
    '48201010': Decimal('12'),
    '85171210': Decimal('12'),
    '996311':   Decimal('12'),
    '998599':   Decimal('12'),
    # 18% GST
    '997212':   Decimal('18'),
    '996312':   Decimal('18'),
    '997331':   Decimal('18'),
    '998311':   Decimal('18'),
    '998312':   Decimal('18'),
    '998313':   Decimal('18'),
    '998314':   Decimal('18'),
    '998411':   Decimal('18'),
    '998412':   Decimal('18'),
    '998521':   Decimal('18'),
    '998611':   Decimal('18'),
    '84713010': Decimal('18'),
    '84714110': Decimal('18'),
    # 28% GST
    '84433100': Decimal('28'),
    '85044090': Decimal('28'),
    '94036000': Decimal('28'),
    # ~0% GST
    '999210':   Decimal('0'),
}

# Fallback: if we see an HSN not in the exact map, use 18% default
DEFAULT_GST_RATE = Decimal('18')


def expected_gst_rate(hsn: str) -> Decimal:
    """Return expected total GST rate for an HSN/SAC code."""
    hsn = hsn.strip()
    # Try exact match first
    if hsn in HSN_GST_RATES:
        return HSN_GST_RATES[hsn]
    return DEFAULT_GST_RATE
