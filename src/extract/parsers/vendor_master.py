"""Parse Vendor Master from pages 3-4."""
import re
from src.models import Vendor


def parse_vendor_master(pages: list[str]) -> list[Vendor]:
    """Parse vendor master from pages 3 and 4 (0-indexed: 2 and 3)."""
    vendors = []
    # Combine text from both pages
    text = pages[2] + '\n' + pages[3]
    lines = text.split('\n')

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        # Look for a line that is just a number (vendor number)
        if re.match(r'^\d{1,2}$', line):
            num = int(line)
            # Next lines: name, gstin, state, bank, ifsc
            if i + 5 < len(lines):
                name = lines[i + 1].strip()
                gstin = lines[i + 2].strip()
                state = lines[i + 3].strip()
                bank = lines[i + 4].strip()
                ifsc = lines[i + 5].strip()
                vendors.append(Vendor(
                    number=num,
                    name=name,
                    gstin=gstin,
                    state=state,
                    bank=bank,
                    ifsc=ifsc,
                ))
                i += 6
                continue
        i += 1

    return vendors
