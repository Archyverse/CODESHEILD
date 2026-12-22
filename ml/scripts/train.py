"""Fine-tune a pretrained encoder on prepared code snippets."""

import argparse
import json
from collections import Counter
from pathlib import Path

from common import LABELS, ROOT, metrics, text


def main():
    import numpy as np
    import torch
    from datasets import Dataset
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        EarlyStoppingCallback,
        Trainer,
        TrainingArguments,
        set_seed,
    )

    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(ROOT / "data/prepared"))
    parser.add_argument("--task", choices=["multiclass", "binary"], default="multiclass")
    parser.add_argument("--preset", choices=["bert-tiny", "distilbert", "codebert"], default="codebert")
    parser.add_argument("--backbone", help="Optional local checkpoint or explicit model ID")
    parser.add_argument(
        "--revision", default="main", help="Pin a Hugging Face commit for repeatable training"
    )
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument(
        "--freeze-encoder", action="store_true", help="Train just the classification head as an ablation"
    )
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--output", help="Defaults to ml/artifacts/<preset>")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=4)
    args = parser.parse_args()
    labels = ["SAFE", "VULNERABLE"] if args.task == "binary" else LABELS
    preset = json.loads((ROOT / "configs/transformers.json").read_text())[args.preset]
    args.backbone = args.backbone or preset["backbone"]
    args.output = args.output or str(ROOT / "artifacts" / args.preset)
    set_seed(42)
    tokenizer = AutoTokenizer.from_pretrained(args.backbone, revision=args.revision)
    data = Path(args.data)
    from experiments import dataset_summary, load_splits

    splits = load_splits(data, labels)
    raw = {split: splits[split] for split in ("train", "validation")}
    present = {r["label"] for r in raw["train"]}
    if set(labels) - present:
        raise ValueError(f"Training split lacks labels: {set(labels) - present}. Add independent examples.")
    counts = Counter(row["label"] for row in raw["train"])
    weights = torch.tensor([len(raw["train"]) / (len(labels) * counts[label]) for label in labels])

    def encode(rows):
        dataset = Dataset.from_list([{"text": text(r), "labels": labels.index(r["label"])} for r in rows])
        return dataset.map(
            lambda batch: tokenizer(batch["text"], truncation=True, max_length=256),
            batched=True,
            remove_columns=["text"],
        )

    class WeightedTrainer(Trainer):
        def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
            labels = inputs.pop("labels")
            outputs = model(**inputs)
            loss = torch.nn.functional.cross_entropy(
                outputs.logits, labels, weight=weights.to(outputs.logits.device)
            )
            return (loss, outputs) if return_outputs else loss

    model = AutoModelForSequenceClassification.from_pretrained(
        args.backbone,
        revision=args.revision,
        num_labels=len(labels),
        id2label=dict(enumerate(labels)),
        label2id={label: i for i, label in enumerate(labels)},
    )

    if args.freeze_encoder:
        for parameter in model.base_model.parameters():
            parameter.requires_grad = False

    def compute_metrics(prediction):
        logits, actual = prediction
        label_order = labels
        report = metrics(
            [label_order[int(i)] for i in actual],
            [label_order[int(i)] for i in np.argmax(logits, axis=1)],
            label_order,
        )
        return {"accuracy": report["accuracy"], "macro_f1": report["macro_f1"]}

    trainer = WeightedTrainer(
        model=model,
        processing_class=tokenizer,
        args=TrainingArguments(
            output_dir=args.output,
            num_train_epochs=args.epochs,
            per_device_train_batch_size=args.batch_size,
            per_device_eval_batch_size=args.batch_size,
            learning_rate=args.learning_rate,
            use_cpu=args.cpu,
            dataloader_pin_memory=not args.cpu,
            weight_decay=0.01,
            eval_strategy="epoch",
            save_strategy="epoch",
            load_best_model_at_end=True,
            metric_for_best_model="macro_f1",
            greater_is_better=True,
            save_total_limit=2,
            seed=42,
            data_seed=42,
            report_to="none",
            dataloader_num_workers=0,
        ),
        train_dataset=encode(raw["train"]),
        eval_dataset=encode(raw["validation"]),
        data_collator=DataCollatorWithPadding(tokenizer),
        compute_metrics=compute_metrics,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
    )
    trainer.model_accepts_loss_kwargs = False
    trainer.train()
    trainer.save_model(args.output)
    (Path(args.output) / "training_history.json").write_text(json.dumps(trainer.state.log_history, indent=2))
    tokenizer.save_pretrained(args.output)
    (Path(args.output) / "metadata.json").write_text(
        json.dumps(
            {
                "model_version": "TEST-ONLY-tiny"
                if Path(args.backbone).name == "tiny-checkpoint"
                else f"{args.preset}-v1",
                "model_name": preset["name"],
                "dataset": dataset_summary(splits),
                "encoder_frozen": args.freeze_encoder,
                "learning_rate": args.learning_rate,
                "parameter_count": sum(p.numel() for p in model.parameters()),
                "trainable_parameters": sum(p.numel() for p in model.parameters() if p.requires_grad),
                "resolved_revision": getattr(model.config, "_commit_hash", None),
                "labels": labels,
                "label_map_version": "binary-1.0" if args.task == "binary" else "1.0",
                "backbone": args.backbone,
                "max_tokens": 256,
                "seed": 42,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
