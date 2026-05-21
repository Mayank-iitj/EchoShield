import torch
import torch.nn as nn
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from typing import Dict

THREAT_CLASSES = {
    0: "SAFE",
    1: "OTP_REQUEST",           # "please share the OTP you received"
    2: "PIN_PASSWORD_ASK",      # "please verify your ATM PIN"
    3: "URGENCY_INJECTION",     # "your account will be blocked"
    4: "AUTHORITY_IMPERSONATION", # "calling from RBI / IRS / Europol"
    5: "REMOTE_ACCESS_REQUEST", # "please install AnyDesk / TeamViewer"
    6: "MONEY_TRANSFER_REQUEST",# "transfer ₹500 to verify your account"
    7: "SECRECY_INSTRUCTION",   # "don't tell anyone about this call"
    8: "PERSONAL_INFO_HARVEST", # asking for Aadhaar, SSN, DOB, address
}

INDIAN_LANGUAGE_CODES = {
    "hi", "bn", "te", "mr", "ta", "gu", "kn", "ml",
    "pa", "or", "as", "ur", "sa", "ne", "si"
}

class VishingIntentClassifier:
    """
    Multilingual intent classifier using MuRIL (Indian) and XLM-RoBERTa (Global).
    """
    def __init__(self, device: str = "cpu"):
        self.device = device
        self.models = {}
        self.tokenizers = {}
        
        # In a real setup, these paths would point to fine-tuned checkpoints
        # For now, we use the base models and map them
        self.model_paths = {
            "indian": "google/muril-base-cased",
            "global": "xlm-roberta-large"
        }

    def _get_model(self, model_type: str):
        if model_type not in self.models:
            path = self.model_paths[model_type]
            self.tokenizers[model_type] = AutoTokenizer.from_pretrained(path)
            self.models[model_type] = AutoModelForSequenceClassification.from_pretrained(
                path, num_labels=len(THREAT_CLASSES)
            ).to(self.device)
            self.models[model_type].eval()
        return self.models[model_type], self.tokenizers[model_type]

    def predict(self, transcript: str, detected_lang: str) -> Dict[str, float]:
        """Routes to appropriate model and returns threat probabilities."""
        lang_code = detected_lang[:2].lower()
        model_type = "indian" if lang_code in INDIAN_LANGUAGE_CODES or lang_code == "hi" else "global"
        
        model, tokenizer = self._get_model(model_type)
        
        inputs = tokenizer(
            transcript,
            padding="max_length",
            truncation=True,
            max_length=512,
            return_tensors="pt"
        ).to(self.device)
        
        with torch.no_grad():
            outputs = model(**inputs)
            probs = torch.softmax(outputs.logits, dim=-1)[0]
            
        return {THREAT_CLASSES[i]: round(probs[i].item(), 4) for i in range(len(THREAT_CLASSES))}
