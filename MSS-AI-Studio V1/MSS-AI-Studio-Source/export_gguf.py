import sys
from pathlib import Path
from unsloth import FastModel

root=Path(__file__).resolve().parent
adapter=root/"adapter"
if not (adapter/"adapter_config.json").is_file():
    raise SystemExit("학습된 adapter가 없습니다.")
dest=Path(sys.argv[1]).resolve()
quant=sys.argv[2]
if quant not in ("q4_k_m","q8_0","f16"): raise SystemExit("지원하지 않는 크기입니다.")
if dest.exists() and any(dest.iterdir()): raise SystemExit("빈 출력 폴더가 필요합니다.")
dest.mkdir(parents=True,exist_ok=True)
model,tokenizer=FastModel.from_pretrained(model_name=str(adapter),max_seq_length=512,load_in_4bit=True)
model.save_pretrained_gguf(str(dest),tokenizer,quantization_method=quant)
if not any(dest.rglob("*.gguf")): raise RuntimeError("GGUF 출력 파일을 찾을 수 없습니다.")
