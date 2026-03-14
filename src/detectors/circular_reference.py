"""Detect circular references in credit/debit note chains."""
from src.models import Finding
from src.index import DocumentIndex
from src.detectors.base import BaseDetector


class CircularReferenceDetector(BaseDetector):
    def detect(self, index: DocumentIndex) -> list[Finding]:
        findings = []

        # Build a graph: each CN/DN points to its original_ref
        graph = {}
        for cn in index.credit_notes:
            graph[cn.doc_id] = cn.original_ref
        for dn in index.debit_notes:
            graph[dn.doc_id] = dn.original_ref

        # For each CN/DN, follow the chain to see if it loops or ends at a real invoice
        reported_cycles = set()

        for start_id in graph:
            visited = []
            visited_set = set()
            current = start_id

            while current:
                if current in visited_set:
                    # Found a cycle
                    cycle_start = visited.index(current)
                    cycle = visited[cycle_start:] + [current]
                    cycle_key = tuple(sorted(set(cycle)))

                    if cycle_key not in reported_cycles:
                        reported_cycles.add(cycle_key)

                        # Collect pages and refs
                        pages = []
                        refs = []
                        for node_id in set(cycle):
                            note = index.cn_dn_by_id.get(node_id)
                            if note:
                                pages.extend(note.pages)
                                refs.append(node_id)

                        findings.append(Finding(
                            category='circular_reference',
                            pages=pages,
                            document_refs=refs,
                            description=f"Circular reference chain: {' -> '.join(cycle)}",
                            reported_value=' -> '.join(cycle),
                            correct_value='Should trace back to a real invoice (INV-)',
                        ))
                    break

                visited.append(current)
                visited_set.add(current)

                # Follow the chain
                if current in graph:
                    current = graph[current]
                elif current.startswith('INV-'):
                    # Reached a real invoice — no cycle
                    break
                else:
                    # Reached a dead-end that's not an invoice
                    break

        return findings
