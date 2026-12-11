"""Run the bounded, inference-free Chatterbox PT-BR tokenization diagnosis."""

import argparse
import json
import unicodedata
from pathlib import Path

from tokenizers import Tokenizer

from voice_lab.adapters.chatterbox_onnx import tokenize_text


WORDS = [
    "não",
    "estão",
    "operação",
    "conexão",
    "execução",
    "precisão",
    "instruções",
    "informações",
    "manhã",
    "amanhã",
    "concluída",
    "disponível",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="reports/JVL-01R5A_PTBR_TOKENIZATION.json",
        help="JSON report path relative to the laboratory root",
    )
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    tokenizer_path = root / "models/chatterbox-onnx-q4/tokenizer.json"
    tokenizer = Tokenizer.from_file(str(tokenizer_path))

    rows = []
    for word in WORDS:
        nfc = tokenize_text(tokenizer, unicodedata.normalize("NFC", word))
        nfd = tokenize_text(tokenizer, unicodedata.normalize("NFD", word))
        rows.append(
            {
                "word": word,
                "nfc": nfc,
                "nfd": nfd,
                "nfd_matches_nfc_model_input": nfd["model_text"] == nfc["model_text"],
                "nfd_matches_nfc_ids": nfd["ids"] == nfc["ids"],
            }
        )

    vocab = tokenizer.get_vocab()
    report = {
        "scope": "inference-free static tokenization",
        "model_id": "chatterbox-onnx-q4",
        "tokenizer": str(tokenizer_path.relative_to(root)),
        "tokenizer_sha256": __import__("hashlib").sha256(tokenizer_path.read_bytes()).hexdigest(),
        "language_id": "pt",
        "language_token_id": vocab.get("[pt]"),
        "special_token_ids": {
            "[pt]": vocab.get("[pt]"),
            "[UNK]": vocab.get("[UNK]"),
            "EXAGGERATION": 6563,
            "BOS": 255,
            "EOS": 0,
            "START_SPEECH": 6561,
            "STOP_SPEECH": 6562,
        },
        "tokenizer_normalizer": "Replace spaces with [SPACE]; NFC is supplied by adapter",
        "words": rows,
        "all_nfc_without_unknowns": all(not row["nfc"]["unknown_token_ids"] for row in rows),
        "all_nfd_normalized_to_same_model_input": all(row["nfd_matches_nfc_ids"] for row in rows),
    }
    output = root / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(output.relative_to(root)), "words": len(rows), "unknowns": sum(len(row["nfc"]["unknown_token_ids"]) for row in rows)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
