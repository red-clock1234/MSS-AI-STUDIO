"""Unsloth QLoRA supervised training for Qwen3 1.7B."""
import json
from pathlib import Path

from unsloth import FastModel
import torch
from transformers import Trainer, TrainingArguments

ROOT = Path(__file__).resolve().parent
BASE = "unsloth/Qwen3-1.7B-bnb-4bit"


def main():
    if not torch.cuda.is_available():
        raise SystemExit("CUDA GPU를 찾지 못했습니다. CUDA 지원 PyTorch를 설치하세요.")
    adapter = ROOT / "adapter"
    existing = (adapter / "adapter_config.json").exists()
    model, tokenizer = FastModel.from_pretrained(
        model_name=str(adapter) if existing else BASE,
        max_seq_length=512, load_in_4bit=True)
    if not existing:
        model = FastModel.get_peft_model(
            model, r=8, lora_alpha=16, lora_dropout=0, bias="none",
            target_modules=["q_proj","k_proj","v_proj","o_proj"],
            use_gradient_checkpointing="unsloth", random_state=42)
    else:
        print("기존 LoRA 어댑터에서 이어서 학습합니다.")
    FastModel.for_training(model)
    if not any(p.requires_grad for p in model.parameters()):
        raise RuntimeError("학습 가능한 어댑터가 없습니다. 기존 adapter를 백업하고 확인하세요.")
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    rows = []
    with (ROOT / "data" / "train.jsonl").open(encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            item = json.loads(line)
            messages = [{"role": "user", "content": item["question"]},
                        {"role": "assistant", "content": item["answer"]}]
            rows.append(tokenizer.apply_chat_template(messages, tokenize=True,
                        enable_thinking=False, truncation=True, max_length=512))
    if not rows:
        raise SystemExit("학습 데이터가 비어 있습니다.")

    def collate(batch):
        length = max(map(len, batch))
        ids = [row + [tokenizer.pad_token_id] * (length - len(row)) for row in batch]
        masks = [[1] * len(row) + [0] * (length - len(row)) for row in batch]
        labels = [row + [-100] * (length - len(row)) for row in batch]
        return {"input_ids": torch.tensor(ids), "attention_mask": torch.tensor(masks),
                "labels": torch.tensor(labels)}

    args = TrainingArguments(output_dir=str(ROOT / "checkpoints"),
                             per_device_train_batch_size=1, gradient_accumulation_steps=8,
                             num_train_epochs=1, learning_rate=2e-4,
                             bf16=torch.cuda.is_bf16_supported(),
                             fp16=not torch.cuda.is_bf16_supported(),
                             optim="adamw_torch",
                             logging_steps=1, save_strategy="no", report_to="none")
    trainer = Trainer(model=model, args=args, train_dataset=rows, data_collator=collate)
    trainer.train()
    model.save_pretrained(ROOT / "adapter")
    tokenizer.save_pretrained(ROOT / "adapter")
    print("완료. adapter 폴더가 생성되었습니다.")


if __name__ == "__main__":
    main()
