# %% [markdown]
# # TechCorp - Fine-tuning medical experimental
#
# Objectif: fine-tuner un assistant medical experimental avec LoRA/QLoRA.
#
# Important:
# - Ce modele ne doit pas etre deploye en production medicale.
# - Les reponses doivent rappeler qu'elles ne remplacent pas un professionnel de sante.
# - Le dataset doit etre controle et anonymise avant tout entrainement serieux.

# %%
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def install_dependencies():
    packages = [
        "accelerate>=0.34.0",
        "bitsandbytes>=0.43.0",
        "datasets>=2.20.0",
        "peft>=0.12.0",
        "transformers>=4.45.0",
        "trl>=0.9.6",
    ]
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *packages])


try:
    import google.colab  # type: ignore  # noqa: F401

    IN_COLAB = True
except ImportError:
    IN_COLAB = False


if IN_COLAB:
    install_dependencies()

# %%
import torch
from datasets import DatasetDict, load_dataset
from peft import LoraConfig, TaskType, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForLanguageModeling,
    Trainer,
    TrainingArguments,
)


MODEL_NAME = os.environ.get("BASE_MODEL", "microsoft/Phi-3.5-mini-instruct")
DATASET_NAME = os.environ.get("MEDICAL_DATASET", "ruslanmv/ai-medical-chatbot")
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", "/content/techcorp-medical-lora"))
MAX_TRAIN_SAMPLES = int(os.environ.get("MAX_TRAIN_SAMPLES", "3000"))
MAX_EVAL_SAMPLES = int(os.environ.get("MAX_EVAL_SAMPLES", "300"))
MAX_LENGTH = int(os.environ.get("MAX_LENGTH", "768"))
MAX_STEPS = int(os.environ.get("MAX_STEPS", "250"))

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# %% [markdown]
# ## 1. Chargement et nettoyage du dataset
#
# Le dataset recommande pour le POC est `ruslanmv/ai-medical-chatbot`.
# Les colonnes usuelles sont proches de `Patient` et `Doctor`, mais le code ci-dessous
# accepte aussi `question/answer`, `instruction/output` ou `input/output`.

# %%
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d[\d .()-]{7,}\d)")
LONG_NUMBER_RE = re.compile(r"\b\d{6,}\b")


def pick(example, names):
    for name in names:
        value = example.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def anonymize(text):
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = PHONE_RE.sub("[PHONE]", text)
    text = LONG_NUMBER_RE.sub("[ID]", text)
    return " ".join(text.split())


def normalize_example(example):
    question = pick(example, ["Patient", "patient", "question", "instruction", "input", "prompt"])
    answer = pick(example, ["Doctor", "doctor", "answer", "output", "response", "completion"])
    context = pick(example, ["Description", "description", "context"])

    question = anonymize(question)
    answer = anonymize(answer)
    context = anonymize(context)

    if context and context.lower() not in question.lower():
        question = f"Contexte: {context}\nQuestion patient: {question}"

    return {"question": question, "answer": answer}


def is_valid(example):
    question = example["question"]
    answer = example["answer"]
    if len(question) < 20 or len(answer) < 30:
        return False
    if len(question) > 2000 or len(answer) > 3000:
        return False
    return True


raw = load_dataset(DATASET_NAME)
split_name = "train" if "train" in raw else list(raw.keys())[0]
dataset = raw[split_name].map(normalize_example, remove_columns=raw[split_name].column_names)
dataset = dataset.filter(is_valid)
dataset = dataset.shuffle(seed=42)

train_size = min(MAX_TRAIN_SAMPLES, len(dataset))
eval_size = min(MAX_EVAL_SAMPLES, max(0, len(dataset) - train_size))

dataset_dict = DatasetDict(
    {
        "train": dataset.select(range(train_size)),
        "eval": dataset.select(range(train_size, train_size + eval_size)),
    }
)

print(dataset_dict)
print(dataset_dict["train"][0])

# %% [markdown]
# ## 2. Format conversationnel Phi

# %%
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
tokenizer.padding_side = "right"

SYSTEM_PROMPT = (
    "Tu es un assistant medical experimental. Tu expliques les informations de sante "
    "de facon prudente et pedagogique. Tu ne poses pas de diagnostic definitif, "
    "tu ne remplaces pas un medecin, et tu recommandes de consulter un professionnel "
    "de sante en cas de symptomes graves, persistants ou urgents."
)


def to_chat_text(example):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": example["question"]},
        {"role": "assistant", "content": example["answer"]},
    ]
    return {"text": tokenizer.apply_chat_template(messages, tokenize=False)}


formatted = dataset_dict.map(to_chat_text)


def tokenize(batch):
    tokenized = tokenizer(
        batch["text"],
        truncation=True,
        max_length=MAX_LENGTH,
        padding="max_length",
    )
    labels = []
    for row in tokenized["input_ids"]:
        labels.append([token if token != tokenizer.pad_token_id else -100 for token in row])
    tokenized["labels"] = labels
    return tokenized


tokenized = formatted.map(tokenize, batched=True, remove_columns=formatted["train"].column_names)

# %% [markdown]
# ## 3. Modele QLoRA

# %%
quantization_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_use_double_quant=True,
    bnb_4bit_quant_type="nf4",
)

model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.float16,
    quantization_config=quantization_config,
    device_map="auto",
    trust_remote_code=True,
)
model.config.use_cache = False
model = prepare_model_for_kbit_training(model)

lora_config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    bias="none",
    task_type=TaskType.CAUSAL_LM,
    target_modules="all-linear",
)
model = get_peft_model(model, lora_config)
model.print_trainable_parameters()

# %% [markdown]
# ## 4. Entrainement

# %%
training_args = TrainingArguments(
    output_dir=str(OUTPUT_DIR),
    max_steps=MAX_STEPS,
    per_device_train_batch_size=1,
    per_device_eval_batch_size=1,
    gradient_accumulation_steps=8,
    learning_rate=2e-4,
    warmup_steps=20,
    logging_steps=10,
    save_steps=100,
    save_total_limit=2,
    fp16=True,
    optim="paged_adamw_8bit",
    report_to="none",
)

collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False)
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=tokenized["train"],
    eval_dataset=tokenized["eval"] if len(tokenized["eval"]) else None,
    data_collator=collator,
)

train_result = trainer.train()
trainer.save_model(str(OUTPUT_DIR / "adapter"))
tokenizer.save_pretrained(str(OUTPUT_DIR / "adapter"))

metrics = train_result.metrics
if len(tokenized["eval"]):
    metrics.update({f"eval_{k}": v for k, v in trainer.evaluate().items()})

(OUTPUT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
print(json.dumps(metrics, indent=2))

# %% [markdown]
# ## 5. Tests conversationnels

# %%
test_questions = [
    "Quels sont les signes d'alerte qui doivent faire consulter rapidement pour une douleur thoracique ?",
    "Explique simplement la difference entre infection virale et bacterienne.",
    "Que dois-je verifier avant de prendre deux medicaments ensemble ?",
]


def generate_answer(question):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=180,
            temperature=0.2,
            top_p=0.9,
            do_sample=True,
            pad_token_id=tokenizer.eos_token_id,
        )
    answer = tokenizer.decode(outputs[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True)
    return answer.strip()


results = []
for question in test_questions:
    answer = generate_answer(question)
    results.append({"question": question, "answer": answer})
    print("\nQUESTION:", question)
    print("REPONSE:", answer)

(OUTPUT_DIR / "conversation_tests.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

# %% [markdown]
# ## Livrables a recuperer
#
# - `/content/techcorp-medical-lora/adapter/`
# - `/content/techcorp-medical-lora/metrics.json`
# - `/content/techcorp-medical-lora/conversation_tests.json`
#
# Pour le rendu oral, montrer la loss finale, 2 reponses de test, et rappeler que le modele reste experimental.
