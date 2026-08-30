"""Loads .env before any submodule reads env vars."""

import src.env  # noqa: F401  (loads MISTRAL_API_KEY etc. from .env)