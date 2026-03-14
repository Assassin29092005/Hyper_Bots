"""Detect employee ID collisions — same ID, different names."""
from collections import defaultdict
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector


class EmployeeIDCollisionDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # Map employee_id -> set of (name, doc_id, pages)
        emp_map = defaultdict(list)
        for exp in index.expense_reports:
            if exp.employee_id and exp.employee:
                emp_map[exp.employee_id].append((exp.employee, exp.doc_id, exp.pages))

        for emp_id, entries in emp_map.items():
            # Get distinct names
            names = set()
            for name, _, _ in entries:
                names.add(name)

            if len(names) >= 2:
                all_pages = []
                all_refs = []
                for _, doc_id, pages in entries:
                    all_pages.extend(pages)
                    all_refs.append(doc_id)

                name_list = sorted(names)
                findings.append(Finding(
                    category='employee_id_collision',
                    pages=all_pages,
                    document_refs=list(set(all_refs)),
                    description=f"Employee ID {emp_id} used by multiple people: {', '.join(name_list)}",
                    reported_value=f"{emp_id}: {', '.join(name_list)}",
                    correct_value=f"{emp_id} should map to a single employee",
                ))

        return findings
