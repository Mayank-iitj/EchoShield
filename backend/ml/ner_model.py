from transformers import pipeline
from typing import Dict, List

KNOWN_AUTHORITIES = [
    # Indian
    "RBI", "SBI", "HDFC", "ICICI", "Axis Bank", "Aadhaar", "UIDAI",
    "Income Tax Department", "CBI", "ED", "Police", "TRAI", "NPCI",
    # International
    "IRS", "FBI", "Europol", "Interpol", "Social Security",
    "HMRC", "NHS", "Medicare", "Visa", "Mastercard",
    # Tech (common impersonation targets)
    "Microsoft", "Apple", "Google", "Amazon", "PayPal"
]

class ImpersonationDetector:
    """
    Detects when a caller claims to be from a known authority using multilingual NER.
    """
    def __init__(self, device: str = "cpu"):
        self.device = 0 if device == "cuda" else -1
        self._ner_pipeline = None

    def _load_model(self):
        if self._ner_pipeline is not None:
            return
        try:
            from transformers import pipeline
            self._ner_pipeline = pipeline(
                "ner",
                model="Davlan/xlm-roberta-base-ner-hrl",
                aggregation_strategy="simple",
                device=self.device
            )
        except Exception as e:
            print(f"[ImpersonationDetector] Failed to load NER model: {e}")
            self._ner_pipeline = None

    def detect(self, transcript: str) -> Dict:
        """
        Returns impersonation detection results.
        """
        self._load_model()
        
        if self._ner_pipeline:
            entities = self._ner_pipeline(transcript)
            orgs = [e["word"] for e in entities if e["entity_group"] == "ORG"]
        else:
            orgs = []

        impersonation_detected = any(
            auth.lower() in transcript.lower()
            for auth in KNOWN_AUTHORITIES
        )

        return {
            "impersonation_detected": impersonation_detected,
            "claimed_orgs": orgs,
            "score": 0.9 if impersonation_detected else 0.1
        }
