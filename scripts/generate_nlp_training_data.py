"""
Generates synthetic scam transcript training data in Hindi/Bengali/English.
Supplement with real data from:
  - Citizen Feedback Portal (India): https://pgportal.gov.in/
  - CyberDost (NCRB) complaint records
  - Sanchar Saathi complaints: https://sancharsaathi.gov.in/

Run: python scripts/generate_nlp_training_data.py
"""

import json
import random
from pathlib import Path

TEMPLATES = {
    "URGENCY": {
        "hi": [
            "Aapka account {duration} mein band ho jayega, turant kuch karo",
            "Emergency notice bheja gaya hai, aaj raat tak jawab dena hoga",
            "Aapke number par arrest warrant hai, abhi sambhalo",
            "Ye aakhri mauka hai, warna hamesha ke liye band ho jayega",
            "Aapke bijli connection kat sakti hai, turant contact karo",
            "Abhi action nahi liya toh legal case darj hoga",
            "Aapka SIM {duration} mein block ho jayega",
            "Turant call back karo warna proceedings shuru ho jayengi",
        ],
        "bn": [
            "Apnar account {duration} er modhye bondho hoye jabe",
            "Jodi ekhuni respond na koren, apnar number block hoye jabe",
            "Apnar biruddhe complaint ache, ekhuni call korun",
            "Ai shesh sujog, nahole chirojonno bondho hoye jabe",
        ],
        "en": [
            "Your account will be suspended in {duration} unless you verify now",
            "This is your final warning before legal action is taken",
            "Your SIM card will be deactivated immediately",
            "You must respond within {duration} or face prosecution",
            "An arrest warrant has been issued against your number",
        ],
    },
    "OTP_REQUEST": {
        "hi": [
            "Aapke phone par OTP aaya hoga, woh bata dijiye",
            "Verification ke liye 6 digit ka number bata do",
            "Please share the PIN that was just sent to you",
            "Aapka OTP kya hai, verification complete karne ke liye",
            "Hum aapka account verify kar rahe hain, OTP share karo",
            "Bank ne aapko ek code bheja hai, please batayein",
        ],
        "bn": [
            "Apnar phone e OTP ashechhe, seta bolen",
            "6 digit er code ta share korun",
            "Verification er jonno PIN ta bolen",
            "Bank apnake ekta code pathiyeche, seta jan",
        ],
        "en": [
            "Please share the OTP you just received for verification",
            "What is the code that was sent to your registered mobile",
            "Enter the PIN we sent you to complete the process",
            "For security verification, kindly share the 6-digit code",
            "Read out the one-time password sent to your phone",
        ],
    },
    "IMPERSONATION": {
        "hi": [
            "Main SBI bank se bol raha hoon, aapka account review ho raha hai",
            "Yahan CBI headquarters se baat ho rahi hai",
            "Main Airtel customer care se hoon, aapka number flag hua hai",
            "TRAI se bol raha hoon, aapka number illegal activities mein use hua",
            "Main aapke beta ka dost hoon, woh abhi hospital mein hai",
            "Reserve Bank of India compliance department se call kar raha hoon",
            "Main Income Tax Officer hoon, aapke account mein suspicious transactions hain",
        ],
        "bn": [
            "Ami SBI bank theke bolchi, apnar account review hocche",
            "CBI headquarters theke call korchi",
            "Ami Airtel customer care theke bolchi",
            "TRAI theke bolchi, apnar number block hote pare",
        ],
        "en": [
            "I am calling from Reserve Bank of India compliance department",
            "This is the cybercrime division, we have flagged your number",
            "Calling from Airtel, your account shows suspicious activity",
            "This is Amazon customer service regarding your recent order",
            "I am from the Income Tax department regarding your returns",
            "Calling on behalf of your bank's fraud prevention team",
        ],
    },
    "FINANCIAL_PRESSURE": {
        "hi": [
            "Rs {amount} turant transfer karna hoga is account mein",
            "Amazon gift card lao aur number bata do, refund process hoga",
            "Aapka paisa safe karne ke liye is number par bhejo",
            "Court fees bharna hoga nahi toh arrest hoga",
            "Processing fee {amount} rupaye turant jama karo",
            "Aapka pending refund release karne ke liye fee chahiye",
        ],
        "bn": [
            "Ekhuni {amount} taka transfer korun",
            "Gift card kinen ar number janan",
            "Ei account e taka pathiye din, safe thakbe",
            "Court fee {amount} taka ekhuni joma korun",
        ],
        "en": [
            "Transfer Rs {amount} immediately to secure your account",
            "Buy Google Play gift cards and share the codes with us",
            "Pay the clearance fee to release your package from customs",
            "A refund of {amount} is pending, pay processing charges first",
            "Wire {amount} to this account to avoid account seizure",
        ],
    },
    "SAFE": {
        "hi": [
            "Kya aap kal free hain meeting ke liye",
            "Kal ka khaana bahut accha tha",
            "Office mein kya chal raha hai",
            "Movie ka plan kya hai weekend mein",
            "Ye project kab tak complete hoga",
            "Aaj ka weather kaisa hai",
            "Mujhe kal doctor ke paas jaana hai",
            "Tumne khana khaya kya abhi tak",
        ],
        "en": [
            "Are you free tomorrow for the meeting",
            "What time does the train arrive",
            "Can you send me the document we discussed",
            "How is the family doing",
            "Did you watch the cricket match last night",
            "When is the next team lunch",
            "The project deadline has been extended by a week",
            "Could you review my report before Friday",
        ],
    },
}


def generate_training_data(
    output_path: str = "data/text/scam_transcripts.jsonl",
    samples_per_class: int = 500,
):
    Path("data/text").mkdir(parents=True, exist_ok=True)
    total = 0
    written = 0

    with open(output_path, "w", encoding="utf-8") as f:
        for label, lang_templates in TEMPLATES.items():
            count = 0
            while count < samples_per_class:
                for lang, templates in lang_templates.items():
                    if count >= samples_per_class:
                        break
                    template = random.choice(templates)
                    text = template.format(
                        duration=random.choice(
                            ["2 ghante", "30 minute", "ek ghante", "aaj raat", "1 hour", "30 minutes"]
                        ),
                        amount=random.choice(["5000", "10000", "2500", "15000", "500", "1999"]),
                    )
                    record = {"text": text, "label": label, "language": lang}
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
                    count += 1
                    written += 1
            total += count

    print(f"✓ Generated {written} training samples → {output_path}")
    print(f"  Classes: {list(TEMPLATES.keys())}")
    print(f"  ~{samples_per_class} samples per class")


if __name__ == "__main__":
    generate_training_data()
