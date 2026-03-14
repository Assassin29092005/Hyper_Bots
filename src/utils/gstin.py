"""GSTIN validation and state code mapping."""

GSTIN_STATE_CODES = {
    '01': 'Jammu and Kashmir', '02': 'Himachal Pradesh', '03': 'Punjab',
    '04': 'Chandigarh', '05': 'Uttarakhand', '06': 'Haryana',
    '07': 'Delhi', '08': 'Rajasthan', '09': 'Uttar Pradesh', '10': 'Bihar',
    '11': 'Sikkim', '12': 'Arunachal Pradesh', '13': 'Nagaland',
    '14': 'Manipur', '15': 'Mizoram', '16': 'Tripura', '17': 'Meghalaya',
    '18': 'Assam', '19': 'West Bengal', '20': 'Jharkhand',
    '21': 'Odisha', '22': 'Chhattisgarh', '23': 'Madhya Pradesh',
    '24': 'Gujarat', '25': 'Daman and Diu', '26': 'Dadra and Nagar Haveli',
    '27': 'Maharashtra', '29': 'Karnataka', '30': 'Goa',
    '32': 'Kerala', '33': 'Tamil Nadu', '34': 'Puducherry',
    '36': 'Telangana', '37': 'Andhra Pradesh',
}

# Reverse mapping: state name (lowercase) -> state code
STATE_TO_CODE = {v.lower(): k for k, v in GSTIN_STATE_CODES.items()}

# Common abbreviations
STATE_ALIASES = {
    'jk': '01', 'hp': '02', 'pb': '03', 'ch': '04', 'uk': '05',
    'hr': '06', 'dl': '07', 'rj': '08', 'up': '09', 'br': '10',
    'sk': '11', 'ar': '12', 'nl': '13', 'mn': '14', 'mz': '15',
    'tr': '16', 'me': '17', 'as': '18', 'wb': '19', 'jh': '20',
    'or': '21', 'cg': '22', 'mp': '23', 'gj': '24', 'dd': '25',
    'dnh': '26', 'mh': '27', 'ka': '29', 'ga': '30',
    'kl': '32', 'tn': '33', 'py': '34', 'te': '36', 'ts': '36', 'ap': '37',
}


def gstin_state_code(gstin: str) -> str:
    """Extract state code (first 2 digits) from GSTIN."""
    return gstin[:2] if len(gstin) >= 2 else ''


def gstin_state_name(gstin: str) -> str:
    """Get state name from GSTIN."""
    code = gstin_state_code(gstin)
    return GSTIN_STATE_CODES.get(code, '')


def state_name_to_code(state: str) -> str:
    """Convert state name to GSTIN state code."""
    s = state.strip().lower()
    # Direct match
    if s in STATE_TO_CODE:
        return STATE_TO_CODE[s]
    # Partial match
    for name, code in STATE_TO_CODE.items():
        if s in name or name in s:
            return code
    # Abbreviation
    return STATE_ALIASES.get(s, '')
