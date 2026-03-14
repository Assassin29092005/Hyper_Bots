"""Base detector interface."""
from abc import ABC, abstractmethod
from src.models import Finding
from src.index import DocumentIndex


class BaseDetector(ABC):
    @abstractmethod
    def detect(self, index: DocumentIndex) -> list[Finding]:
        ...
