"""HyperAPI client wrapper for Hyperbots Financial Document Intelligence."""
import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(Path(__file__).resolve().parents[2] / '.env')

HYPER_API_KEY = os.getenv('HYPER_API_KEY', '')
BASE_URL = 'http://hyperapi-production-12097051.us-east-1.elb.amazonaws.com'


def _headers():
    return {
        'Authorization': f'Bearer {HYPER_API_KEY}',
        'Content-Type': 'application/json',
    }


def extract_document(file_path: str, doc_type: str = 'auto') -> dict | None:
    """
    Extract structured data from a financial document using HyperAPI.
    
    Args:
        file_path: Path to the PDF file
        doc_type: Document type hint ('invoice', 'purchase_order', 'expense_report', 
                  'bank_statement', 'credit_note', 'debit_note', 'auto')
    
    Returns:
        Extracted structured data dict, or None if API unavailable
    """
    if not HYPER_API_KEY:
        return None

    try:
        with open(file_path, 'rb') as f:
            files = {'file': (Path(file_path).name, f, 'application/pdf')}
            data = {'document_type': doc_type}
            resp = requests.post(
                f'{BASE_URL}/extract',
                headers={'Authorization': f'Bearer {HYPER_API_KEY}'},
                files=files,
                data=data,
                timeout=60,
            )
            resp.raise_for_status()
            return resp.json()
    except Exception as e:
        print(f"  HyperAPI extract failed: {e}")
        return None


def validate_document(document_data: dict) -> dict | None:
    """
    Validate a parsed document using HyperAPI validation endpoint.
    
    Args:
        document_data: Structured document data dict
    
    Returns:
        Validation results dict, or None if API unavailable
    """
    if not HYPER_API_KEY:
        return None

    try:
        resp = requests.post(
            f'{BASE_URL}/validate',
            headers=_headers(),
            json=document_data,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"  HyperAPI validate failed: {e}")
        return None


def classify_document(file_path: str) -> str | None:
    """
    Classify a financial document type using HyperAPI.
    
    Args:
        file_path: Path to the PDF file
    
    Returns:
        Document type string, or None if API unavailable
    """
    if not HYPER_API_KEY:
        return None

    try:
        with open(file_path, 'rb') as f:
            files = {'file': (Path(file_path).name, f, 'application/pdf')}
            resp = requests.post(
                f'{BASE_URL}/classify',
                headers={'Authorization': f'Bearer {HYPER_API_KEY}'},
                files=files,
                timeout=30,
            )
            resp.raise_for_status()
            result = resp.json()
            return result.get('document_type')
    except Exception as e:
        print(f"  HyperAPI classify failed: {e}")
        return None
