from src.embedding.pipeline import run_embedding
from src.embedding.settings import EMBED_DIM, MODEL_NAME


def main() -> None:
    by_slug = run_embedding()
    total = sum(len(records) for records in by_slug.values())
    print(
        f"Wrote {total} vectors (dim {EMBED_DIM}) across "
        f"{len(by_slug)} fund files in data/embeddings/"
    )
    print(f"Model: {MODEL_NAME}")
    for slug, records in by_slug.items():
        print(f"  {slug}: {len(records)} vectors")


if __name__ == "__main__":
    main()