from language import tr, preferences
"""Train only LoRA adapters on a local 4-bit checkpoint."""
import argparse
import documents
import json
import os
from time import perf_counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "models" / "Qwen3-1.7B-training"


def load_unsloth_model(base, adapter, *, short_run):
    if short_run:
        # Compilation can take longer than a short job with a few examples.
        os.environ.setdefault("UNSLOTH_COMPILE_DISABLE", "1")
    try:
        from unsloth import FastLanguageModel, FastVisionModel
    except ImportError as error:
        raise RuntimeError(tr("설치에서 Unsloth 4비트 가속 환경을 준비하세요.")) from error
    from peft import PeftModel

    config = json.loads((base / "config.json").read_text(encoding="utf-8"))
    vision = bool(config.get("vision_config"))
    loader = FastVisionModel if vision else FastLanguageModel
    checkpointing = False if short_run else "unsloth"
    model, processor = loader.from_pretrained(model_name=str(base), load_in_4bit=True,
        max_seq_length=512, local_files_only=True, trust_remote_code=False,
        use_gradient_checkpointing=checkpointing)
    if not getattr(model, "is_loaded_in_4bit", False):
        raise RuntimeError(tr("Unsloth의 4비트 로딩을 확인하지 못했습니다."))
    if (adapter / "adapter_config.json").is_file():
        model = PeftModel.from_pretrained(model, str(adapter), is_trainable=True)
        print(tr("기존 LoRA 어댑터를 불러왔습니다."), flush=True)
    else:
        common = dict(r=8, lora_alpha=16, lora_dropout=0, bias="none",
                      use_gradient_checkpointing=checkpointing, random_state=42)
        if vision:
            model = loader.get_peft_model(model, finetune_vision_layers=False,
                                          finetune_language_layers=True, **common)
        else:
            names = {name.rsplit(".", 1)[-1] for name, _ in model.named_modules()}
            targets = [name for name in ("q_proj", "v_proj", "qkv_proj", "query_key_value", "Wqkv", "c_attn", "qkv", "in_proj", "wq", "wv") if name in names]
            if not targets:
                raise RuntimeError(tr("이 모델에서 학습할 언어 어텐션 층을 찾지 못했습니다."))
            model = loader.get_peft_model(model, target_modules=targets, **common)
    if short_run:
        model.gradient_checkpointing_disable()
    else:
        loader.for_training(model)
    model.config.use_cache = False
    return model, processor, vision


def load_4bit_model(base, adapter):
    import torch
    from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForImageTextToText, AutoProcessor, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise RuntimeError(tr("4비트 학습에는 CUDA 지원 GPU가 필요합니다."))
    config = AutoConfig.from_pretrained(base, local_files_only=True)
    vision = getattr(config, "vision_config", None) is not None
    loader = AutoModelForImageTextToText if vision else AutoModelForCausalLM
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    quantization = getattr(config, "quantization_config", None)
    if quantization:
        if quantization.get("quant_method") != "bitsandbytes" or not quantization.get("load_in_4bit", quantization.get("_load_in_4bit", False)):
            raise ValueError(tr("저장된 모델 가중치가 bitsandbytes 4비트 형식이 아닙니다."))
        quantization = BitsAndBytesConfig.from_dict(dict(quantization, bnb_4bit_compute_dtype=dtype))
        # The saved quantization layout must stay intact for prequantized weights.
        config.quantization_config = quantization.to_dict()
        quantization = None
    else:
        quantization = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                           bnb_4bit_compute_dtype=dtype, bnb_4bit_use_double_quant=True)
    model = loader.from_pretrained(base, config=config, quantization_config=quantization,
                                   local_files_only=True, trust_remote_code=False,
                                   device_map={"": 0}, dtype=dtype)
    if not getattr(model, "is_loaded_in_4bit", False):
        raise RuntimeError(tr("4비트 로딩을 확인하지 못했습니다. 학습을 시작하지 않았습니다."))
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True,
                                            gradient_checkpointing_kwargs={"use_reentrant": False})
    if (adapter / "adapter_config.json").is_file():
        model = PeftModel.from_pretrained(model, str(adapter), is_trainable=True)
        print(tr("기존 LoRA 어댑터를 불러왔습니다."), flush=True)
    else:
        # Train attention projections in the language decoder only. Phi uses a fused QKV projection.
        candidates = {"q_proj", "v_proj", "qkv_proj", "query_key_value", "Wqkv", "c_attn", "qkv", "in_proj", "wq", "wv"}
        targets = [name for name, layer in model.named_modules()
                   if name.rsplit(".", 1)[-1] in candidates
                   and not any(piece in name.lower() for piece in ("vision", "visual", "audio", "projector"))]
        if not targets:
            raise RuntimeError(tr("이 모델에서 학습할 언어 어텐션 층을 찾지 못했습니다."))
        model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, lora_dropout=0,
                                                bias="none", task_type="CAUSAL_LM", target_modules=targets))
    processor = (AutoProcessor if vision else AutoTokenizer).from_pretrained(base, local_files_only=True)
    return model, processor, vision


import sys
import gc
from collections import OrderedDict
from hashlib import sha256

_loaded = None
_cache = OrderedDict()


def small_job(base, engine, examples):
    config = json.loads((base / "config.json").read_text(encoding="utf-8"))
    return (engine == "unsloth" and config.get("model_type") == "qwen3"
            and config.get("hidden_size", 0) <= 1024 and len(examples) <= 8
            and all("text" not in row and len(row["question"]) + len(row["answer"]) <= 250 for row in examples))


def step(name, done=0, total=0):
    print("MSS_STEP " + json.dumps([name, done, total]), flush=True)


def main(argv=None):
    global _loaded
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "train.jsonl")
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--adapter", type=Path, default=ROOT / "adapter")
    parser.add_argument("--output", type=Path, default=ROOT / "adapter")
    parser.add_argument("--engine", choices=("standard", "unsloth"), default="unsloth")
    options = parser.parse_args(argv)
    with options.data.open(encoding="utf-8-sig") as source:
        examples = [json.loads(line) for line in source if line.strip()]
    if not examples:
        raise SystemExit(tr("학습 데이터가 비어 있습니다."))
    short_run = small_job(options.base, options.engine, examples)
    print(f"{tr('4비트 학습 · ')}{options.engine} · {f"{tr('짧은 작업 최적화')}" if short_run else f"{tr('일반 메모리 절약 모드')}"}", flush=True)

    started = perf_counter()
    # Parent restarts this worker when base, adapter or optimization settings change.
    if _loaded is None:
        step(tr("4비트 모델 로딩"))
        if options.engine == "unsloth":
            _loaded = load_unsloth_model(options.base, options.adapter, short_run=short_run)
        else:
            _loaded = load_4bit_model(options.base, options.adapter)
    else:
        print(tr("학습 모델 재사용"), flush=True)
    model, processor, vision = _loaded
    model.zero_grad(set_to_none=True)
    model.train()
    print(f"{tr('모델 준비 · ')}{perf_counter() - started:.2f}{tr('초')}", flush=True)
    import torch
    from transformers import Trainer, TrainingArguments

    if not any(parameter.requires_grad for parameter in model.parameters()):
        raise RuntimeError(tr("학습 가능한 LoRA 어댑터가 없습니다."))
    tokenizer = getattr(processor, "tokenizer", processor)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    if tokenizer.pad_token_id is None:
        raise ValueError(tr("학습 모델의 패딩 토큰을 찾을 수 없습니다."))

    def content(value):
        return [{"type": "text", "text": value}] if vision else value

    rows = []
    truncated = 0
    # Cache is local to the loaded model and tokenizer, bounded and never written to disk.
    prefix = json.dumps([str(options.base), str(getattr(processor, "chat_template", "")),
                         str(tokenizer.chat_template), vision, 512, False, "v1"]).encode()
    digest = sha256(prefix)
    keys, missing = [], {}
    step(tr("토큰 캐시 확인"), 0, len(examples))
    for n, item in enumerate(examples, 1):
        h = digest.copy()
        payload=["raw", item["text"]] if "text" in item else [item["question"],item["answer"]]
        h.update(json.dumps(payload,ensure_ascii=False).encode())
        key = h.digest()
        keys.append(key)
        if key in _cache:
            _cache.move_to_end(key)
        else:
            missing[key] = item
        if n == len(examples) or n % 128 == 0:
            step(tr("토큰 캐시 확인"), n, len(examples))
    print(f"{tr('토큰 캐시 적중 ')}{sum(k in _cache for k in keys)}/{len(keys)}", flush=True)
    fresh = {}
    if missing:
        step(tr("토큰화"), 0, len(missing))
    for n, (key, item) in enumerate(missing.items(), 1):
        if "text" in item:
            fresh[key]=(documents.raw_windows(tokenizer,item["text"]),False)
            if n==len(missing) or n%8==0:
                step(tr("토큰화"),n,len(missing))
            continue
        messages = [{"role": "user", "content": content(item["question"])},
                    {"role": "assistant", "content": content(item["answer"])}]
        if getattr(processor,"chat_template",None) or tokenizer.chat_template:
            text = processor.apply_chat_template(messages, tokenize=False,
                        add_generation_prompt=False, enable_thinking=False)
        else:
            text = "Question: "+item["question"]+"\nAnswer: "+item["answer"]+(tokenizer.eos_token or "")
        tokens = tokenizer(text, add_special_tokens=False)["input_ids"]
        fresh[key] = (tokens[-512:], len(tokens) > 512)
        if n == len(missing) or n % 8 == 0:
            step(tr("토큰화"), n, len(missing))
    step(tr("토큰 캐싱"), 0, len(keys))
    for n, key in enumerate(keys, 1):
        tokens, clipped = fresh[key] if key in fresh else _cache[key]
        truncated += clipped
        if "text" in examples[n-1]:
            rows.extend(tokens)
        elif tokens:
            rows.append(tokens)
        if n % 128 == 0:
            step(tr("토큰 캐싱"), n, len(keys))
    _cache.update(fresh)
    while len(_cache) > 4096:
        _cache.popitem(last=False)
    step(tr("토큰 캐싱"), len(keys), len(keys))
    if not rows:
        raise SystemExit(tr("학습 데이터가 비어 있습니다."))

    def collate(batch):
        length = max(map(len, batch))
        ids = [row + [tokenizer.pad_token_id] * (length - len(row)) for row in batch]
        masks = [[1] * len(row) + [0] * (length - len(row)) for row in batch]
        labels = [row + [-100] * (length - len(row)) for row in batch]
        return {"input_ids": torch.tensor(ids), "attention_mask": torch.tensor(masks),
                "labels": torch.tensor(labels)}

    options.output.parent.mkdir(parents=True, exist_ok=True)
    bf16 = torch.cuda.is_bf16_supported()
    # A tiny batch reduces Python and GPU launch overhead for short 0.6B jobs.
    free_gb = torch.cuda.mem_get_info()[0] / 1024**3
    target = 4 if free_gb >= 12 else 2 if free_gb >= 6 else 1
    if max(map(len, rows)) > 256 or vision:
        target = 1
    batch_size = min(target, len(rows))
    from warm_worker import signature
    identity = [str(options.base), signature(options.base), signature(options.adapter),
                options.engine, keys and [key.hex() for key in keys], bf16, "v25"]
    key = sha256(json.dumps(identity).encode()).hexdigest()
    folder = ROOT / "checkpoints" / key
    folder.mkdir(parents=True, exist_ok=True)
    checkpoints = sorted((p for p in folder.glob("checkpoint-*") if (p/"complete.txt").is_file()),
                         key=lambda p:int(p.name.split("-")[-1]))
    resume = checkpoints[-1] if checkpoints else None
    if resume:
        batch_size = int((resume/"complete.txt").read_text())
        print("Resuming", resume.name, flush=True)
    accumulation = min(max(1,4//batch_size), (len(rows)+batch_size-1)//batch_size)
    print(f"Auto VRAM {free_gb:.1f} GB / batch {batch_size}",flush=True)
    print(f"{tr('학습 데이터 ')}{len(rows)}{tr('건 · 미니배치 ')}{batch_size}{tr(' · 누적 ')}{accumulation}", flush=True)
    from transformers import TrainerCallback

    class Progress(TrainerCallback):
        def on_save(self, args, state, control, **kwargs):
            marker = folder/f"checkpoint-{state.global_step}"/"complete.txt"
            marker.write_text(str(batch_size))

        def on_train_begin(self, args, state, control, **kwargs):
            step(tr("추가 학습"), 0, state.max_steps)

        def on_step_end(self, args, state, control, **kwargs):
            step(tr("추가 학습"), state.global_step, state.max_steps)

    step(tr("학습 준비"))
    args = TrainingArguments(disable_tqdm=True, output_dir=str(folder),
                             per_device_train_batch_size=batch_size, gradient_accumulation_steps=accumulation,
                             num_train_epochs=1, learning_rate=2e-4, remove_unused_columns=False,
                             bf16=bf16, fp16=not bf16, optim="adamw_torch", logging_steps=1,
                             save_strategy="steps", save_steps=max(1,min(25,len(rows)//20)), save_total_limit=2, report_to="none")
    if truncated:
        print(f"{tr('긴 대화 ')}{truncated}{tr('개는 답변 쪽 마지막 512토큰만 사용합니다.')}", flush=True)
    started = perf_counter()
    trainer=Trainer(model=model,args=args,train_dataset=rows,data_collator=collate,callbacks=[Progress()])
    trainer.train(resume_from_checkpoint=str(resume) if resume else None)
    duration=perf_counter()-started
    print(f"{tr('실제 학습 · ')}{perf_counter() - started:.1f}{tr('초')}", flush=True)
    step(tr("어댑터 저장"))
    model.save_pretrained(options.output)
    metrics=dict(engine=options.engine,examples=len(rows),steps=trainer.state.global_step,
                 seconds=round(duration,2),peak_mib=round(torch.cuda.max_memory_allocated()/2**20),
                 loss=[[int(point["step"]),float(point["loss"])] for point in trainer.state.log_history
                       if "loss" in point and "step" in point])
    (options.output/"run-metrics.json").write_text(json.dumps(metrics),encoding="utf8")
    if any("text" in item or item.get("document_qa") for item in examples):
        step("문서 학습 평가" if preferences["ui"]=="ko" else "Evaluation",0,min(3,len(examples)))
        documents.evaluate(model,tokenizer,processor,vision,examples,options.output,
            lambda n,total:step("문서 학습 평가" if preferences["ui"]=="ko" else "Evaluation",n,total))
    (options.output.parent/"completed-key").write_text(key)
    model.zero_grad(set_to_none=True)
    gc.collect()
    torch.cuda.empty_cache()
    print(f"{tr('PyTorch VRAM · 현재 ')}{torch.cuda.memory_allocated()/2**20:.0f}{tr(' MiB · 최대 ')}{torch.cuda.max_memory_allocated()/2**20:.0f} MiB", flush=True)
    torch.cuda.reset_peak_memory_stats()
    print(tr("학습한 LoRA 어댑터를 저장했습니다."), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        for request in sys.stdin:
            main(json.loads(request))
            print("MSS_COMMIT", flush=True)
    else:
        main()
