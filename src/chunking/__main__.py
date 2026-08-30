from src.chunking.pipeline import run_chunking


def main() -> None:
    by_slug = run_chunking()
    total = sum(len(chunks) for chunks in by_slug.values())
    print(f"Wrote {total} chunks across {len(by_slug)} fund files in data/chunks/")
    for slug, chunks in by_slug.items():
        print(f"  {slug}: {len(chunks)} chunks")


if __name__ == "__main__":
    main()
