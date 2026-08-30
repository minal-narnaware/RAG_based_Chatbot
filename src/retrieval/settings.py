"""Phase 5/6 retrieval settings. Only chunk size/overlap and k are tunable."""

import os

# Retrieved final context size.
TOP_K = 8

# Extra hits fetched so allowlist / fund-preference filtering has room.
FETCH_K = 20

# If no fund is named, answer (not clarify) when this share of top hits
# comes from one fund page ("answer only if context implies one fund").
DOMINANCE_SHARE = 0.6

# Mistral (phase 5.3). Set MISTRAL_API_KEY in the environment.
MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")
MISTRAL_MODEL = os.environ.get("MISTRAL_MODEL", "mistral-small-latest")
MISTRAL_API_URL = "https://api.mistral.ai/v1/chat/completions"
MISTRAL_MAX_TOKENS = 300