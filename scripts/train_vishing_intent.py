import os
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer,
    DataCollatorWithPadding
)
from datasets import Dataset
import numpy as np
from sklearn.metrics import f1_score, precision_recall_fscore_support

# Classes matching nlp_model.py
THREAT_CLASSES = {
    0: "SAFE",
    1: "OTP_REQUEST",
    2: "PIN_PASSWORD_ASK",
    3: "URGENCY_INJECTION",
    4: "AUTHORITY_IMPERSONATION",
    5: "REMOTE_ACCESS_REQUEST",
    6: "MONEY_TRANSFER_REQUEST",
    7: "SECRECY_INSTRUCTION",
    8: "PERSONAL_INFO_HARVEST",
}

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=-1)
    precision, recall, f1, _ = precision_recall_fscore_support(labels, predictions, average='weighted')
    return {
        'f1': f1,
        'precision': precision,
        'recall': recall
    }

def train_vishing_model(
    model_name: str, 
    train_data: list, 
    val_data: list,
    output_dir: str
):
    """
    Fine-tunes a transformer model for vishing intent classification.
    model_name: "google/muril-base-cased" or "xlm-roberta-large"
    """
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_name, 
        num_labels=len(THREAT_CLASSES)
    )

    def tokenize_function(examples):
        return tokenizer(examples["text"], truncation=True, padding="max_length", max_length=512)

    train_dataset = Dataset.from_list(train_data).map(tokenize_function, batched=True)
    val_dataset = Dataset.from_list(val_data).map(tokenize_function, batched=True)

    training_args = TrainingArguments(
        output_dir=output_dir,
        num_train_epochs=5,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        warmup_steps=500,
        weight_decay=0.01,
        logging_dir='./logs',
        logging_steps=10,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        fp16=torch.cuda.is_available(),
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics,
        data_collator=DataCollatorWithPadding(tokenizer=tokenizer),
    )

    print(f"Starting training for {model_name}...")
    trainer.train()
    
    # Save the best model
    model.save_pretrained(os.path.join(output_dir, "final_model"))
    tokenizer.save_pretrained(os.path.join(output_dir, "final_model"))
    print(f"Model saved to {output_dir}/final_model")

if __name__ == "__main__":
    # Mock data for demonstration
    mock_train = [
        {"text": "Please share the OTP you received for verification.", "label": 1},
        {"text": "Your account will be blocked if you don't act now.", "label": 3},
        {"text": "I am calling from the RBI department regarding your loan.", "label": 4},
        {"text": "Hello, how are you doing today?", "label": 0},
    ] * 20 # Duplicate to show intent
    
    # In a real scenario, load from JSONL as suggested in the prompt
    # train_vishing_model("google/muril-base-cased", mock_train, mock_train, "./models/muril-vishing")
