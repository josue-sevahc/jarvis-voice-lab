import unicodedata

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


def tokenizer():
    return Tokenizer.from_file("models/chatterbox-onnx-q4/tokenizer.json")


def test_pt_language_prefix_and_accented_words_are_tokenized_without_unknowns():
    t = tokenizer()

    for word in WORDS:
        prepared = tokenize_text(t, word)

        assert prepared["original_text"] == word
        assert prepared["normalized_text"] == unicodedata.normalize("NFC", word)
        assert prepared["language_id"] == "pt"
        assert prepared["model_text"] == "[pt]" + prepared["normalized_text"]
        assert prepared["tokens"].count("[pt]") == 1
        assert prepared["unknown_token_ids"] == []


def test_nfd_is_normalized_for_model_but_original_is_retained():
    t = tokenizer()
    nfc = tokenize_text(t, "operação")
    nfd_input = unicodedata.normalize("NFD", "operação")
    nfd = tokenize_text(t, nfd_input)

    assert nfd["original_text"] == nfd_input
    assert nfd["normalized_text"] == "operação"
    assert nfd["model_text"] == nfc["model_text"]
    assert nfd["ids"] == nfc["ids"]
    assert nfd["tokens"] == nfc["tokens"]


def test_language_prefix_is_applied_to_each_independent_segment():
    t = tokenizer()
    segments = ["Não há falhas.", "A conexão está disponível."]

    prepared = [tokenize_text(t, segment) for segment in segments]

    assert all(item["language_id"] == "pt" for item in prepared)
    assert all(item["model_text"].startswith("[pt]") for item in prepared)
    assert all(item["tokens"].count("[pt]") == 1 for item in prepared)
