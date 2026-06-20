"""
Script to build and query the vector store for recipes.
"""
import os
import json
from typing import List, Dict, Any, Optional
from langchain_core.documents import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

# Absolute paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECIPES_FILE = os.path.join(BASE_DIR, "data", "recipes.json")
PERSIST_DIR = os.path.join(BASE_DIR, "data", "chroma_db")

# Global cache for embeddings model
_embeddings = None


def get_embeddings_model() -> HuggingFaceEmbeddings:
    """
    Returns the HuggingFaceEmbeddings instance (lazy initialization).
    """
    global _embeddings
    if _embeddings is None:
        import warnings
        # Suppress deprecation warnings from langchain-community
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return _embeddings


def load_recipes(file_path: str = RECIPES_FILE) -> List[Dict[str, Any]]:
    """
    Loads JSON data from local recipes file.

    Args:
        file_path: Path to the JSON data file.

    Returns:
        List of dictionaries containing recipes.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Recipes file not found at: {file_path}")
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_vector_store() -> Chroma:
    """
    Loads recipes, generates text representations, computes embeddings, and persists in ChromaDB.
    """
    recipes = load_recipes()
    documents = []

    for recipe in recipes:
        # Create a detailed text representation for embedding similarity
        ingredients_str = ", ".join(recipe["ingredients"])
        veg_status = "Vegetarian" if recipe["vegetarian"] else "Non-Vegetarian"

        page_content = (
            f"Recipe Name: {recipe['name']}\n"
            f"Ingredients: {ingredients_str}\n"
            f"Cost Level: {recipe['cost_level']}\n"
            f"Protein Level: {recipe['protein_level']}\n"
            f"Dietary: {veg_status}"
        )

        # Metadata dictionary for structured filtering
        metadata = {
            "name": recipe["name"],
            "cost_level": recipe["cost_level"],
            "protein_level": recipe["protein_level"],
            "vegetarian": recipe["vegetarian"]
        }

        documents.append(Document(page_content=page_content, metadata=metadata))

    print(f"Embedding {len(documents)} recipes and saving to ChromaDB at: {PERSIST_DIR}...")

    # Initialize and persist Chroma vector store
    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=get_embeddings_model(),
        persist_directory=PERSIST_DIR
    )

    print("Vector store built and persisted successfully.")
    return vector_store


def get_vector_store() -> Chroma:
    """
    Loads and returns the existing persisted Chroma vector store.
    If it doesn't exist, builds it first.
    """
    if not os.path.exists(PERSIST_DIR) or not os.listdir(PERSIST_DIR):
        print("ChromaDB directory is empty or does not exist. Building vector store first...")
        return build_vector_store()

    return Chroma(
        persist_directory=PERSIST_DIR,
        embedding_function=get_embeddings_model()
    )


def query_recipes(query: str, k: int = 5, filter_dict: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Retrieves the top k most similar recipes matching the query.

    Args:
        query: Search string.
        k: Number of recipes to retrieve.
        filter_dict: Optional metadata dictionary filter for Chroma.
                     Example: {"vegetarian": True, "cost_level": "Low"}

    Returns:
        List of matching recipes with their structured details and metadata.
    """
    db = get_vector_store()

    # Format filter for Chroma to handle multiple keys using $and operator
    chroma_filter = None
    if filter_dict:
        if len(filter_dict) == 1:
            chroma_filter = filter_dict
        else:
            chroma_filter = {
                "$and": [{k: v} for k, v in filter_dict.items()]
            }

    # Run similarity search
    docs = db.similarity_search(query, k=k, filter=chroma_filter)

    retrieved_recipes = []
    for doc in docs:
        # Reconstruct list of ingredients from metadata/page content if available
        retrieved_recipes.append({
            "name": doc.metadata.get("name"),
            "cost_level": doc.metadata.get("cost_level"),
            "protein_level": doc.metadata.get("protein_level"),
            "vegetarian": doc.metadata.get("vegetarian"),
            "description": doc.page_content
        })

    return retrieved_recipes


def main() -> None:
    """Main execution function to build the vector database."""
    print("Building vector store...")
    build_vector_store()


if __name__ == "__main__":
    main()
