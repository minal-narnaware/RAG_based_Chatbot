"""Lazy shared all-MiniLM-L6-v2 encoder via the model's official ONNX export.

Same Hugging Face repo as before (locked by PRD); we load its `onnx/model.onnx`
with onnxruntime instead of PyTorch. Output matches sentence-transformers to
~1e-7 (mean pooling + L2 normalize), at ~175 MB RSS instead of ~1 GB, which is
what lets the app fit Render's 512 MB instances.
"""

from functools import lru_cache

import numpy as np

from src.embedding.settings import EMBED_DIM, MODEL_NAME

MAX_SEQ_LENGTH = 256  # sentence-transformers config for this model
ONNX_FILE = "onnx/model.onnx"
TOKENIZER_FILE = "tokenizer.json"


class MiniLMEncoder:
    def __init__(self, onnx_path: str, tokenizer_path: str) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self._tokenizer = Tokenizer.from_file(tokenizer_path)
        self._tokenizer.enable_truncation(MAX_SEQ_LENGTH)
        self._tokenizer.enable_padding()
        self._session = ort.InferenceSession(
            onnx_path, providers=["CPUExecutionProvider"]
        )
        self._input_names = {i.name for i in self._session.get_inputs()}

    def encode(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Return L2-normalized (len(texts), EMBED_DIM) float32 vectors."""
        out: list[np.ndarray] = []
        for start in range(0, len(texts), batch_size):
            out.append(self._encode_batch(texts[start : start + batch_size]))
        return np.concatenate(out, axis=0) if out else np.zeros((0, EMBED_DIM), np.float32)

    def _encode_batch(self, texts: list[str]) -> np.ndarray:
        encoded = self._tokenizer.encode_batch(texts)
        input_ids = np.array([e.ids for e in encoded], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        feeds = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in self._input_names:
            feeds["token_type_ids"] = np.zeros_like(input_ids)

        hidden = self._session.run(None, feeds)[0]  # (batch, tokens, EMBED_DIM)

        mask = attention_mask[..., None].astype(np.float32)
        pooled = (hidden * mask).sum(axis=1) / np.clip(mask.sum(axis=1), 1e-9, None)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return (pooled / np.clip(norms, 1e-12, None)).astype(np.float32)


@lru_cache(maxsize=1)
def get_model() -> MiniLMEncoder:
    # hf_hub_download honors HF_TOKEN, HF_HOME and HF_HUB_OFFLINE and retries 429s.
    from huggingface_hub import hf_hub_download

    return MiniLMEncoder(
        onnx_path=hf_hub_download(MODEL_NAME, ONNX_FILE),
        tokenizer_path=hf_hub_download(MODEL_NAME, TOKENIZER_FILE),
    )
