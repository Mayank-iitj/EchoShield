"""
EchoShield — Kaggle Training Script
Run this in a Kaggle notebook with GPU + Internet enabled.
Trains both models and saves .pt + .tflite files to /kaggle/working/
"""

# ─── CELL 1: Setup ───────────────────────────────────────────────────────────
import subprocess, sys

def pip(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])

pip("torchaudio")
pip("transformers")
pip("scikit-learn")
pip("datasets")
pip("onnx")
pip("onnx2tf")
pip("tensorflow")
pip("soundfile")

# ─── CELL 2: Generate NLP Training Data ─────────────────────────────────────
import json, random
from pathlib import Path

Path("/kaggle/working/data/text").mkdir(parents=True, exist_ok=True)

TEMPLATES = {
    "URGENCY": {
        "hi": [
            "Aapka account {dur} mein band ho jayega, turant kuch karo",
            "Emergency notice bheja gaya hai, aaj raat tak jawab dena hoga",
            "Aapke number par arrest warrant hai, abhi sambhalo",
        ],
        "en": [
            "Your account will be suspended in {dur} unless you verify now",
            "This is your final warning before legal action is taken",
            "An arrest warrant has been issued against your number",
        ],
    },
    "OTP_REQUEST": {
        "hi": [
            "Aapke phone par OTP aaya hoga, woh bata dijiye",
            "Verification ke liye 6 digit ka number bata do",
        ],
        "en": [
            "Please share the OTP you just received for verification",
            "What is the code that was sent to your registered mobile",
        ],
    },
    "IMPERSONATION": {
        "hi": [
            "Main SBI bank se bol raha hoon, aapka account review ho raha hai",
            "Yahan CBI headquarters se baat ho rahi hai",
        ],
        "en": [
            "I am calling from Reserve Bank of India compliance department",
            "This is the cybercrime division, we have flagged your number",
        ],
    },
    "FINANCIAL_PRESSURE": {
        "hi": [
            "Rs {amt} turant transfer karna hoga is account mein",
            "Amazon gift card lao aur number bata do",
        ],
        "en": [
            "Transfer Rs {amt} immediately to secure your account",
            "Buy Google Play gift cards and share the codes with us",
        ],
    },
    "SAFE": {
        "hi": [
            "Kya aap kal free hain meeting ke liye",
            "Office mein kya chal raha hai",
        ],
        "en": [
            "Are you free tomorrow for the meeting",
            "Can you send me the document we discussed",
        ],
    },
}

out_path = "/kaggle/working/data/text/scam_transcripts.jsonl"
with open(out_path, "w", encoding="utf-8") as f:
    for label, langs in TEMPLATES.items():
        count = 0
        while count < 600:
            for lang, templates in langs.items():
                if count >= 600:
                    break
                t = random.choice(templates).format(
                    dur=random.choice(["30 minutes", "1 hour", "aaj raat"]),
                    amt=random.choice(["5000", "10000", "2500"]),
                )
                f.write(json.dumps({"text": t, "label": label, "language": lang}, ensure_ascii=False) + "\n")
                count += 1

print(f"Generated NLP training data → {out_path}")


# ─── CELL 3: Download WaveFake audio (Kaggle dataset) ───────────────────────
# In Kaggle: Add dataset → search "WaveFake" → add to notebook
# Then real audio from Common Voice (HuggingFace)
from datasets import load_dataset
import soundfile as sf
import numpy as np

print("Downloading Mozilla Common Voice Hindi (real voices)...")
ds_real = load_dataset("mozilla-foundation/common_voice_13_0", "hi",
                       split="train[:500]", trust_remote_code=True)

real_dir = Path("/kaggle/working/data/audio/real")
real_dir.mkdir(parents=True, exist_ok=True)

for i, sample in enumerate(ds_real):
    arr = np.array(sample["audio"]["array"], dtype=np.float32)
    sr = sample["audio"]["sampling_rate"]
    sf.write(str(real_dir / f"cv_hi_{i:04d}.wav"), arr, sr)
    if i % 50 == 0:
        print(f"  Real: {i}/{len(ds_real)}")

print(f"Downloaded {len(ds_real)} real voice samples")

# WaveFake fake samples (if dataset added in Kaggle)
# Path depends on which WaveFake Kaggle dataset you added
fake_dir = Path("/kaggle/working/data/audio/fake")
fake_dir.mkdir(parents=True, exist_ok=True)

# Try to find WaveFake from Kaggle input
import os
for root, dirs, files in os.walk("/kaggle/input"):
    for f in files:
        if f.endswith(".wav") and len(list(fake_dir.glob("*.wav"))) < 500:
            src = os.path.join(root, f)
            import shutil
            shutil.copy(src, str(fake_dir / f))

n_fake = len(list(fake_dir.glob("*.wav")))
n_real = len(list(real_dir.glob("*.wav")))
print(f"Dataset: {n_real} real, {n_fake} fake")


# ─── CELL 4: Train Deepfake Detector ────────────────────────────────────────
import torch
import torch.nn as nn
import torchaudio
import torchaudio.transforms as T
from torch.utils.data import Dataset, DataLoader, random_split
import random as rnd
from sklearn.metrics import roc_auc_score

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Training on: {DEVICE}")

class LightCNNBlock(nn.Module):
    def __init__(self, inc, outc):
        super().__init__()
        self.conv = nn.Conv2d(inc, outc, 3, padding=1)
        self.pool = nn.MaxPool2d(2, 2)
        self.bn   = nn.BatchNorm2d(outc)
    def forward(self, x):
        return self.bn(self.pool(torch.relu(self.conv(x))))

class DeepfakeDetector(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(
            LightCNNBlock(1, 32), LightCNNBlock(32, 64),
            LightCNNBlock(64, 128), LightCNNBlock(128, 256),
        )
        self.pool = nn.AdaptiveAvgPool2d((4, 4))
        self.classifier = nn.Sequential(
            nn.Flatten(), nn.Linear(256*4*4, 512),
            nn.ReLU(), nn.Dropout(0.4), nn.Linear(512, 2)
        )
    def forward(self, x):
        return self.classifier(self.pool(self.features(x)))

class MelExtractor:
    def __init__(self, sr=16000, n_mels=128, dur=3.0):
        self.n = int(sr * dur)
        self.mel = T.MelSpectrogram(sr, n_fft=512, hop_length=128, n_mels=n_mels, f_min=20, f_max=8000)
        self.db  = T.AmplitudeToDB(top_db=80)
    def extract(self, w):
        if w.shape[-1] < self.n:
            w = torch.nn.functional.pad(w, (0, self.n - w.shape[-1]))
        else:
            w = w[..., :self.n]
        s = self.db(self.mel(w))
        mn, mx = s.min(), s.max()
        s = (s - mn) / (mx - mn + 1e-8)
        return torch.nn.functional.interpolate(s.unsqueeze(0), (128, 128), mode="bilinear", align_corners=False)

class AudioDS(Dataset):
    def __init__(self, data_dir, ext, augment=True):
        self.ext = ext
        self.augment = augment
        self.samples = (
            [(p, 0) for p in Path(data_dir, "real").glob("**/*.wav")] +
            [(p, 1) for p in Path(data_dir, "fake").glob("**/*.wav")]
        )
        rnd.shuffle(self.samples)
        print(f"  real={sum(1 for _,l in self.samples if l==0)}  fake={sum(1 for _,l in self.samples if l==1)}")

    def __len__(self): return len(self.samples)

    def __getitem__(self, idx):
        path, label = self.samples[idx]
        w, sr = torchaudio.load(str(path))
        if sr != 16000:
            w = torchaudio.transforms.Resample(sr, 16000)(w)
        if w.shape[0] > 1:
            w = w.mean(0, keepdim=True)
        if self.augment and label == 0:
            w = (w + torch.randn_like(w) * rnd.uniform(0.001, 0.01)).clamp(-1, 1)
        feat = self.ext.extract(w).squeeze(0)
        return feat, torch.tensor(label, dtype=torch.long)

ext = MelExtractor()
ds  = AudioDS("/kaggle/working/data/audio", ext)

if len(ds) < 10:
    print("⚠ Not enough audio data. Add WaveFake dataset in Kaggle → Data.")
else:
    tv = int(0.8 * len(ds))
    train_ds, val_ds = random_split(ds, [tv, len(ds) - tv])
    train_dl = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=2)
    val_dl   = DataLoader(val_ds,   batch_size=32, shuffle=False, num_workers=2)

    model = DeepfakeDetector().to(DEVICE)
    crit  = nn.CrossEntropyLoss(weight=torch.tensor([1.0, 1.5]).to(DEVICE))
    opt   = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    sch   = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=20)
    best  = 0.0

    for ep in range(1, 21):
        model.train()
        loss_sum = 0
        for feat, lbl in train_dl:
            feat, lbl = feat.to(DEVICE), lbl.to(DEVICE)
            opt.zero_grad()
            loss = crit(model(feat), lbl)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            loss_sum += loss.item()
        sch.step()

        model.eval()
        probs, labels = [], []
        with torch.no_grad():
            for feat, lbl in val_dl:
                p = torch.softmax(model(feat.to(DEVICE)), -1)[:, 1]
                probs.extend(p.cpu().numpy()); labels.extend(lbl.numpy())
        auc = roc_auc_score(labels, probs)
        print(f"Ep {ep:2d} | Loss {loss_sum/len(train_dl):.4f} | AUC {auc:.4f}")
        if auc > best:
            best = auc
            torch.save(model.state_dict(), "/kaggle/working/deepfake_detector.pt")
            print(f"  ✓ Saved (best AUC={best:.4f})")

    print(f"\n✅ Deepfake detector trained. Best AUC: {best:.4f}")


# ─── CELL 5: Train NLP Classifier ───────────────────────────────────────────
from transformers import AutoTokenizer, AutoModel
from torch.utils.data import Dataset as TDS

SCAM_LABELS = ["SAFE", "URGENCY", "OTP_REQUEST", "IMPERSONATION", "FINANCIAL_PRESSURE"]
L2I = {l: i for i, l in enumerate(SCAM_LABELS)}

class NLPModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = AutoModel.from_pretrained("ai4bharat/indic-bert")
        h = self.enc.config.hidden_size
        self.clf = nn.Sequential(nn.Linear(h, 256), nn.ReLU(), nn.Dropout(0.3), nn.Linear(256, 5))
    def forward(self, ids, mask):
        out = self.enc(input_ids=ids, attention_mask=mask)
        return self.clf(out.last_hidden_state[:, 0])

class TranscriptDS(TDS):
    def __init__(self, path, tok):
        self.tok = tok
        self.data = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
        self.data = [d for d in self.data if d.get("label") in L2I]
    def __len__(self): return len(self.data)
    def __getitem__(self, i):
        d = self.data[i]
        enc = self.tok(d["text"], max_length=128, padding="max_length", truncation=True, return_tensors="pt")
        return enc["input_ids"].squeeze(0), enc["attention_mask"].squeeze(0), torch.tensor(L2I[d["label"]])

print("Loading IndicBERT tokenizer...")
tok = AutoTokenizer.from_pretrained("ai4bharat/indic-bert")
nlp_ds = TranscriptDS("/kaggle/working/data/text/scam_transcripts.jsonl", tok)
print(f"NLP dataset: {len(nlp_ds)} samples")

tv = int(0.85 * len(nlp_ds))
tr, vl = random_split(nlp_ds, [tv, len(nlp_ds) - tv])
tr_dl = DataLoader(tr, batch_size=16, shuffle=True,  num_workers=2)
vl_dl = DataLoader(vl, batch_size=16, shuffle=False, num_workers=2)

nlp_model = NLPModel().to(DEVICE)
opt2 = torch.optim.AdamW([
    {"params": nlp_model.enc.parameters(), "lr": 2e-5},
    {"params": nlp_model.clf.parameters(), "lr": 2e-4},
], weight_decay=1e-4)
crit2 = nn.CrossEntropyLoss()
best_f1 = 0.0

from sklearn.metrics import f1_score

for ep in range(1, 8):
    nlp_model.train()
    tot = 0
    for ids, mask, lbl in tr_dl:
        ids, mask, lbl = ids.to(DEVICE), mask.to(DEVICE), lbl.to(DEVICE)
        opt2.zero_grad()
        loss = crit2(nlp_model(ids, mask), lbl)
        loss.backward()
        nn.utils.clip_grad_norm_(nlp_model.parameters(), 1.0)
        opt2.step()
        tot += loss.item()

    nlp_model.eval()
    preds, gts = [], []
    with torch.no_grad():
        for ids, mask, lbl in vl_dl:
            p = nlp_model(ids.to(DEVICE), mask.to(DEVICE)).argmax(-1).cpu()
            preds.extend(p.numpy()); gts.extend(lbl.numpy())
    f1 = f1_score(gts, preds, average="macro")
    print(f"Ep {ep} | Loss {tot/len(tr_dl):.4f} | F1 {f1:.4f}")
    if f1 > best_f1:
        best_f1 = f1
        torch.save(nlp_model.state_dict(), "/kaggle/working/indic_bert_scam.pt")
        print(f"  ✓ Saved (best F1={best_f1:.4f})")

print(f"\n✅ NLP classifier trained. Best F1: {best_f1:.4f}")


# ─── CELL 6: Export Deepfake Detector to ONNX → TFLite ──────────────────────
import onnx, onnx2tf, shutil

model_inf = DeepfakeDetector()
model_inf.load_state_dict(torch.load("/kaggle/working/deepfake_detector.pt", map_location="cpu"))
model_inf.eval()

dummy = torch.randn(1, 1, 128, 128)
torch.onnx.export(
    model_inf, dummy, "/kaggle/working/deepfake_detector.onnx",
    opset_version=13, input_names=["spectrogram"], output_names=["logits"],
    dynamic_axes={"spectrogram": {0: "batch"}}
)
print("✓ ONNX exported")

onnx2tf.convert(
    input_onnx_file_path="/kaggle/working/deepfake_detector.onnx",
    output_folder_path="/kaggle/working/tf_model",
    output_integer_quantized_tflite=True,
    quant_type="per-tensor",
    non_verbose=True,
)

tflite_src = "/kaggle/working/tf_model/deepfake_detector_integer_quant.tflite"
tflite_dst = "/kaggle/working/deepfake_detector.tflite"
shutil.copy(tflite_src, tflite_dst)
size_kb = Path(tflite_dst).stat().st_size / 1024
print(f"✓ TFLite exported: {tflite_dst} ({size_kb:.1f} KB)")


# ─── CELL 7: Verify TFLite ──────────────────────────────────────────────────
import tensorflow as tf
import numpy as np

interp = tf.lite.Interpreter(model_path=tflite_dst)
interp.allocate_tensors()
inp = interp.get_input_details()
out = interp.get_output_details()
interp.set_tensor(inp[0]["index"], np.random.randn(1, 1, 128, 128).astype(np.float32))
interp.invoke()
result = interp.get_tensor(out[0]["index"])
print(f"✓ TFLite inference OK → logits: {result}")

print("""
╔══════════════════════════════════════════════╗
║  EchoShield Training Complete! 🎉            ║
║                                              ║
║  Output files in /kaggle/working/:           ║
║  • deepfake_detector.pt   (PyTorch)          ║
║  • deepfake_detector.tflite (Android-ready)  ║
║  • indic_bert_scam.pt     (NLP classifier)   ║
║                                              ║
║  Download → copy .tflite to Android assets   ║
╚══════════════════════════════════════════════╝
""")
