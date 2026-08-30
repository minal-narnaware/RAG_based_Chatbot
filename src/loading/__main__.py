from src.loading.pipeline import run_data_loading


def main() -> None:
    documents = run_data_loading()
    print(f"Ingested {len(documents)} allowlisted pages into data/raw/")
    for doc in documents:
        print(f"  {doc['category']}: {doc['fund_name']} ({len(doc['text'])} chars)")
    print(f"Last updated from sources: {documents[0]['ingested_at']}")


if __name__ == "__main__":
    main()
