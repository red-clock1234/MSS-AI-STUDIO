from language import tr, preferences
"""Export a model's LoRA adapter using its matching local base checkpoint."""
import argparse
from pathlib import Path
from train_lora import BASE, ROOT
import json


def load_local_model(base, adapter, *, trainable):
    try:
        from unsloth import FastLanguageModel, FastVisionModel
    except ImportError as error:
        raise SystemExit(tr("기존 방식의 GGUF 내보내기에만 Unsloth가 필요합니다. 4비트 학습에는 필요하지 않습니다.")) from error

    config = json.loads((base / "config.json").read_text(encoding="utf-8"))
    vision = bool(config.get("vision_config"))
    loader = FastVisionModel if vision else FastLanguageModel
    model, processor = loader.from_pretrained(
        model_name=str(base), max_seq_length=512, load_in_4bit=True,
        local_files_only=True, trust_remote_code=False,
    )
    if (adapter / "adapter_config.json").is_file():
        from peft import PeftModel
        model = PeftModel.from_pretrained(model, str(adapter), is_trainable=trainable)
        print(tr("기존 LoRA 어댑터를 불러왔습니다."), flush=True)
    elif trainable:
        common = dict(r=8, lora_alpha=16, lora_dropout=0, bias="none",
                      use_gradient_checkpointing="unsloth", random_state=42)
        if vision:
            model = loader.get_peft_model(model, finetune_vision_layers=False,
                                          finetune_language_layers=True, **common)
        else:
            # all-linear also covers Phi's fused QKV and MLP projections.
            model = loader.get_peft_model(model, target_modules="all-linear", **common)
    if trainable:
        loader.for_training(model)
    return model, processor, vision


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    parser.add_argument("quantization", choices=("q4_k_m", "q8_0", "f16"))
    parser.add_argument("--adapter", type=Path, default=ROOT / "adapter")
    parser.add_argument("--base", type=Path, default=BASE)
    args = parser.parse_args()
    if not (args.adapter / "adapter_config.json").is_file():
        raise SystemExit(tr("선택한 모델의 학습된 어댑터가 없습니다."))
    if args.destination.exists() and any(args.destination.iterdir()):
        raise SystemExit(tr("빈 출력 폴더가 필요합니다."))
    args.destination.mkdir(parents=True, exist_ok=True)
    model, processor, _ = load_local_model(args.base, args.adapter, trainable=False)
    model.save_pretrained_gguf(str(args.destination), processor, quantization_method=args.quantization)
    if not any(args.destination.rglob("*.gguf")):
        raise RuntimeError(tr("GGUF 출력 파일을 찾을 수 없습니다."))


if __name__ == "__main__":
    main()
