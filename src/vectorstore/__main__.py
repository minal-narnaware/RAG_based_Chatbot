from src.vectorstore.pipeline import run_build
from src.vectorstore.settings import COLLECTION_NAME
from src.vectorstore.store import collection_count


def main() -> None:
    count = run_build()
    print(
        f"Indexed {count} chunks into Chroma collection "
        f"'{COLLECTION_NAME}' at data/chroma/"
    )
    print(f"Collection count confirms: {collection_count()}")


if __name__ == "__main__":
    main()