import pandas as pd
import json
import re
from pathlib import Path
import os

# Ensure data/text exists
os.makedirs("data/text", exist_ok=True)
output_file = "data/text/scam_transcripts.jsonl"

print("Loading dataset metadata...")
try:
    df = pd.read_csv("data/robocall/metadata.csv")
except Exception as e:
    print(f"Error loading metadata.csv: {e}")
    exit(1)

def assign_label(text):
    text_lower = str(text).lower()
    
    # Financial Pressure heuristics
    if any(k in text_lower for k in ["gift card", "bank account", "transfer money", "credit card", "payment", "wire", "pay"]):
        return "FINANCIAL_PRESSURE"
        
    # Impersonation heuristics
    if any(k in text_lower for k in ["police", "cbi", "amazon", "apple", "microsoft", "social security", "irs", "customs", "fedex", "dhl"]):
        return "IMPERSONATION"
        
    # OTP/Auth heuristics
    if any(k in text_lower for k in ["otp", "password", "pin", "verification code", "press 1", "press 2", "press one", "authorize", "social security number"]):
        return "OTP_REQUEST"
        
    # Urgency heuristics
    if any(k in text_lower for k in ["immediately", "emergency", "arrest", "warrant", "suspend", "cancel", "legal action", "urgent"]):
        return "URGENCY"
        
    # Default to safe if no keywords match (many robocalls might just be spam/telemarketing, which we could label as SAFE or add a SPAM category, 
    # but the instructions say they are mostly malicious, let's fall back to URGENCY if it's a known robocall and doesn't match above)
    return "URGENCY"

print("Processing transcripts...")
processed = 0
added = 0

with open(output_file, "a", encoding="utf-8") as f:
    for idx, row in df.iterrows():
        text = row.get("transcript")
        if pd.isna(text) or not text.strip():
            continue
            
        label = assign_label(text)
        
        entry = {
            "text": text.strip(),
            "label": label,
            "source": "robocall-dataset"
        }
        
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        added += 1
        processed += 1

print(f"Processed {processed} transcripts.")
print(f"Appended {added} new labeled transcripts to {output_file}.")
