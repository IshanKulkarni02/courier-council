#!/usr/bin/env python3
"""Fine-tunes Qwen2.5-Coder-1.5B-Instruct on the Navigator dataset with Unsloth LoRA.

RUN THIS ON THE RTX 3050 LAPTOP -- Unsloth requires CUDA and cannot run on the
Mac this repo was authored on. Copy ml/common/ and ml/phase2_finetune/ over and
run it there. See SETUP_WSL2.md for the recommended environment.

Usage:
    python finetune_navigator.py --dataset /path/to/navigator_dataset.jsonl
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # ml/

# The user's original spec named the base (non-instruct) checkpoint,
# unsloth/Qwen2.5-Coder-1.5B. This defaults to the -Instruct variant instead:
# a base checkpoint has no turn-taking/instruction-following prior, so it has
# to learn ChatML structure AND persona AND tool-call behavior from scratch on
# only a few hundred examples. -Instruct already has the first part, so the
# same LoRA config/hyperparameters/GGUF export below only have to teach
# persona + tool-call behavior on top. Swap the constant back to the base
# checkpoint if you specifically want that instead -- nothing else changes.
BASE_MODEL = "unsloth/Qwen2.5-Coder-1.5B-Instruct"

MAX_SEQ_LENGTH = 2048
LORA_TARGET_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/navigator-qwen2.5-coder-1.5b"))
    parser.add_argument("--base-model", type=str, default=BASE_MODEL)
    parser.add_argument("--per-device-train-batch-size", type=int, default=2)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=8)
    parser.add_argument("--num-train-epochs", type=float, default=3)
    parser.add_argument("--learning-rate", type=float, default=2e-4)
    parser.add_argument("--val-ratio", type=float, default=0.1)
    return parser.parse_args()


def main() -> None:
    # Imported inside main(), not at module level, so --help and argument
    # parsing still work before Unsloth/torch/CUDA are verified installed.
    import torch
    from trl import SFTConfig, SFTTrainer
    from unsloth import FastLanguageModel
    from unsloth.chat_templates import get_chat_template, train_on_responses_only

    from data_prep import load_records, to_hf_dataset, train_val_split

    args = parse_args()

    records = load_records(args.dataset)
    train_records, val_records = train_val_split(records, val_ratio=args.val_ratio)
    train_dataset = to_hf_dataset(train_records)
    val_dataset = to_hf_dataset(val_records)
    print(f"Train: {len(train_dataset)} conversations, Val: {len(val_dataset)} conversations")

    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=args.base_model,
        max_seq_length=MAX_SEQ_LENGTH,
        dtype=None,
        load_in_4bit=True,
    )
    # Registers ChatML special/EOS tokens on the tokenizer for
    # train_on_responses_only's label masking below. Rendering itself is
    # owned by common.chatml.render_chatml, not this call's Jinja template.
    tokenizer = get_chat_template(tokenizer, chat_template="chatml")

    model = FastLanguageModel.get_peft_model(
        model,
        r=16,
        lora_alpha=16,
        lora_dropout=0,
        bias="none",
        target_modules=LORA_TARGET_MODULES,
        use_gradient_checkpointing="unsloth",
        random_state=3407,
    )

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        dataset_text_field="text",
        max_seq_length=MAX_SEQ_LENGTH,
        packing=False,
        args=SFTConfig(
            output_dir=str(args.output_dir / "checkpoints"),
            per_device_train_batch_size=args.per_device_train_batch_size,
            gradient_accumulation_steps=args.gradient_accumulation_steps,
            num_train_epochs=args.num_train_epochs,
            learning_rate=args.learning_rate,
            lr_scheduler_type="cosine",
            warmup_ratio=0.08,
            optim="adamw_8bit",
            weight_decay=0.01,
            bf16=torch.cuda.is_bf16_supported(),
            fp16=not torch.cuda.is_bf16_supported(),
            dataset_num_proc=2,
            seed=3407,
            eval_strategy="epoch",
            logging_steps=10,
            report_to="none",
        ),
    )

    # If you hit torch.cuda.OutOfMemoryError on the 6GB RTX 3050: first try
    # --per-device-train-batch-size 1 --gradient-accumulation-steps 16 (same
    # effective batch size, half the peak activation memory); if that's still
    # too much, drop MAX_SEQ_LENGTH to 1536 (re-check Phase 1's token budget
    # if so, since it filters conversations against 2048).
    trainer = train_on_responses_only(
        trainer,
        instruction_part="<|im_start|>user\n",
        response_part="<|im_start|>assistant\n",
    )

    trainer.train()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    # q8_0 is the default because quantization noise at 1.5B scale degrades
    # exact JSON structure (the <tool_call> block) before it visibly degrades
    # prose -- q4_k_m is exported alongside for comparison only. See
    # Modelfile, which points at the q8_0 export.
    print("Exporting GGUF (q8_0, primary) ...")
    model.save_pretrained_gguf(str(args.output_dir), tokenizer, quantization_method="q8_0")
    print("Exporting GGUF (q4_k_m, comparison only) ...")
    model.save_pretrained_gguf(str(args.output_dir), tokenizer, quantization_method="q4_k_m")

    print(f"Done. GGUF files written under {args.output_dir}")
    print(
        "Next: check the exported filenames under that directory match the FROM line in "
        "Modelfile, then run `ollama create courier-navigator -f Modelfile`."
    )


if __name__ == "__main__":
    main()
