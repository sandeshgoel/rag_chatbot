# Chiranjiv GPT - Backend Design

This document provides an overview of the backend architecture, data ingestion flow, and the RAG (Retrieval-Augmented Generation) pipeline used in the Chiranjiv GPT project.

## Technologies Used

- **Framework**: LangGraph for workflow orchestration.
- **Vector Database**: ChromaDB for efficient document storage and retrieval.
- **Embeddings**: Nomic Embeddings (`nomic-embed-text-v1.5`) running locally.
- **LLMs**: Supports Multiple providers including Google Gemini, OpenAI GPT, Groq (Llama), and local Ollama.
- **Memory**: SQLite-based persistence for conversation history.
- **Processing**: LangChain for document loading and splitting.

---

## 🏗️ Vector DB Creation Flow

The ingestion process converts raw documents (PDFs and Text files) into searchable vector embeddings.

```mermaid
graph TD
    A[Raw Documents: .pdf, .txt] --> B{Document Loader}
    B -- PDF --> C[PyPDFLoader]
    B -- TXT --> D[TextLoader]
    C --> E[Document List]
    D --> E
    E --> F[RecursiveCharacterTextSplitter]
    F --> G[Text Chunks: 512 tokens, 100 overlap]
    G --> H[Nomic Embeddings: local]
    H --> I[(ChromaDB)]
    I --> J[rag-chroma Collection]
```

### Key Components:
- **`create_db.py`**: The script responsible for reading documents from a directory, splitting them into manageable chunks, and populating the Chroma vector store.
- **Nomic Embeddings**: Used in local inference mode for privacy and speed.

---

## PostgreSQL Initialization

The LangGraph checkpointer now uses PostgreSQL. While the application initializes the tables automatically on the first request, you can explicitly set up the database using the provided script:

1. **Create the Database**: 
   Ensure you have a database created in PostgreSQL (e.g., `lifeos_engine`).
   ```bash
   createdb lifeos_engine
   ```

2. **Configure `.env`**:
   Update `backend/.env` with your connection string:
   ```bash
   export POSTGRES_URL="postgresql://username:password@localhost:5432/lifeos_engine"
   ```

3. **Run Initialization**:
   ```bash
   python initialize_db.py
   ```

---

## 🧠 RAG Pipeline (LangGraph)

The chat system uses a state-driven graph approach to handle user queries, ensuring context-aware responses and efficient memory management.

```mermaid
graph TD
    START((START)) --> RSQ[rewrite_short_query]
    RSQ --> RET[retrieve]
    RET --> GEN[generate]
    GEN --> COND{Should Summarize?}
    
    COND -- Yes /msgs >= 10/ --> SUM[summarize_conversation]
    COND -- No --> END((END))
    
    SUM --> END
```

### Workflow Nodes:

1.  **`rewrite_short_query`**: If a query is very short (e.g., "Tell me more"), it uses the previous AI message to expand the query into a descriptive search term.
2.  **`retrieve`**: Performs a similarity search in ChromaDB to find the top `MAX_RESULT_DOCS` (currently 3) most relevant document chunks.
3.  **`generate`**: Combines the retrieved context, conversation summary, and recent message history to generate a concise answer via the selected LLM.
4.  **`summarize_conversation`**: Triggered periodically (every 10 messages) to condense long histories into a new summary, keeping the token count manageable for the LLM.

### Persistence:
The pipeline uses `SqliteSaver` to store checkpoints of the graph state, allowing the system to resume conversations across different threads efficiently.
