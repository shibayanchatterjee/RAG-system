import os
import tempfile
from pathlib import Path
from langchain_community.document_loaders import (TextLoader)


from importlib.metadata import version

from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

def load_text_file():
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as temp_file:
        temp_file.write(b"Hello, this is a sample text file.")
        temp_file_path = Path(temp_file.name)

    try:
        loader = TextLoader(temp_file_path)
        documents = loader.load()

        print(f"Loaded {len(documents)} document(s)")
        print(f"Document metadata: {documents[0].metadata}")
        print(f"Document content: {documents[0].page_content[:100]}...")

        # for doc in documents:
        #     print(f"Document content: {doc.page_content}")

    finally:
        os.remove(temp_file_path)


def main():
    print("Hello, World!")
    print(f"langchain-core version: {version('langchain-core')}")
    print(f"langgraph version: {version('langgraph')}")

    # Test local Ollama LLM
    llm = ChatOllama(model="phi3", temperature=0)
    response = llm.invoke("Say hello in one sentence")
    print(f"Response: {response.content}")

    load_text_file()


if __name__ == "__main__":
    main()
