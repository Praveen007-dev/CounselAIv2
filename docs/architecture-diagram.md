# Architecture Diagram

```mermaid
flowchart LR
    User[User] --> Frontend[React + Vite Frontend]
    Frontend --> API[FastAPI API]
    API --> Services[Service Layer]
    Services --> RAG[Legal RAG Pipeline]
    RAG --> NIM[NVIDIA NIM Inference]
    RAG --> Embeddings[NV-Embed Embeddings]
    RAG --> VectorDB[FAISS Vector DB]
    API --> DB[(PostgreSQL)]
    API --> Uploads[Document Storage]
```
