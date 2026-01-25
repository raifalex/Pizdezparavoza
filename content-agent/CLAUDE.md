# Pinecone Python SDK Guide

This comprehensive guide covers Python-specific patterns for the Pinecone SDK, with mandatory rules that must be followed to avoid runtime errors.

## Critical Rules to Follow

1. **Namespaces are mandatory** - Every operation requires namespace specification
2. **Wait 10+ seconds** - Essential delay after upserting before searching
3. **Field names must match** - Records must align with the field_map configuration
4. **Respect batch limits** - Text: 96 max, Vectors: 1000 max per batch
5. **Flat metadata only** - No nested objects permitted
6. **Use correct package** - Install `pinecone`, not deprecated `pinecone-client`
7. **Verify before installing** - Check for existing SDK/CLI installations

## Setup Process

### Installation
```bash
pip install pinecone
```

### Initialize Client
```python
from pinecone import Pinecone

pc = Pinecone(api_key="YOUR_API_KEY")
```

### Create Serverless Index
```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key="YOUR_API_KEY")

pc.create_index(
    name="my-index",
    dimension=384,  # Match your embedding model
    metric="cosine",
    spec=ServerlessSpec(
        cloud="aws",
        region="us-east-1"
    )
)
```

## Core Operations

### Connect to Index
```python
index = pc.Index("my-index")
```

### Upsert Vectors
```python
index.upsert(
    vectors=[
        {
            "id": "vec1",
            "values": [0.1, 0.2, 0.3, ...],  # 384 dimensions
            "metadata": {"category": "tech", "source": "blog"}
        }
    ],
    namespace="my-namespace"  # REQUIRED
)
```

### Query/Search
```python
import time

# CRITICAL: Wait after upsert before querying
time.sleep(10)

results = index.query(
    vector=[0.1, 0.2, 0.3, ...],
    namespace="my-namespace",  # REQUIRED
    top_k=5,
    include_metadata=True
)

for match in results.matches:
    print(f"ID: {match.id}, Score: {match.score}")
    print(f"Metadata: {match.metadata}")
```

### Query with Metadata Filter
```python
results = index.query(
    vector=query_embedding,
    namespace="my-namespace",
    top_k=10,
    include_metadata=True,
    filter={
        "category": {"$eq": "security"},
        "date": {"$gte": "2024-01-01"}
    }
)
```

### Delete Vectors
```python
# Delete by ID
index.delete(ids=["vec1", "vec2"], namespace="my-namespace")

# Delete all in namespace
index.delete(delete_all=True, namespace="my-namespace")
```

### Get Index Stats
```python
stats = index.describe_index_stats()
print(f"Total vectors: {stats.total_vector_count}")
print(f"Namespaces: {stats.namespaces}")
```

## Batch Operations

### Batch Upsert with Retry
```python
import time

def batch_upsert(index, vectors, namespace, batch_size=100):
    """Upsert vectors in batches with retry logic."""
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i:i + batch_size]
        for attempt in range(3):
            try:
                index.upsert(vectors=batch, namespace=namespace)
                break
            except Exception as e:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)  # Exponential backoff
```

## Metadata Rules

- **Flat only**: No nested objects
- **Supported types**: string, number, boolean, list of strings
- **Max metadata size**: 40KB per vector

```python
# CORRECT
metadata = {
    "title": "Security Best Practices",
    "category": "professional",
    "tags": ["security", "CISO", "compliance"],
    "relevance_score": 0.95
}

# WRONG - nested object
metadata = {
    "author": {
        "name": "Alex",
        "role": "CISO"
    }
}
```

## Embedding Integration

### With Sentence Transformers
```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer('all-MiniLM-L6-v2')

text = "Zero Trust Architecture implementation"
embedding = model.encode(text).tolist()

index.upsert(
    vectors=[{
        "id": "doc1",
        "values": embedding,
        "metadata": {"content": text[:1000]}
    }],
    namespace="documents"
)
```

## Production Patterns

### RAG with Namespace Isolation
```python
def query_knowledge_base(query: str, namespace: str, top_k: int = 5):
    """Query knowledge base with namespace isolation."""
    embedding = model.encode(query).tolist()
    
    results = index.query(
        vector=embedding,
        namespace=namespace,
        top_k=top_k,
        include_metadata=True
    )
    
    context = []
    for match in results.matches:
        if match.score > 0.7:  # Relevance threshold
            context.append(match.metadata.get('content', ''))
    
    return context
```

### Multi-Tenant Implementation
```python
# Each tenant gets their own namespace
def add_content(tenant_id: str, content: str, metadata: dict):
    namespace = f"tenant_{tenant_id}"
    embedding = model.encode(content).tolist()
    
    index.upsert(
        vectors=[{
            "id": generate_id(content),
            "values": embedding,
            "metadata": {**metadata, "content": content[:1000]}
        }],
        namespace=namespace
    )
```

## Error Handling

```python
from pinecone.exceptions import PineconeException

try:
    results = index.query(vector=embedding, namespace="ns", top_k=5)
except PineconeException as e:
    logger.error(f"Pinecone error: {e}")
    # Handle gracefully
```

## Sources
- [Pinecone Docs](https://docs.pinecone.io)
- [Pinecone Python Client](https://github.com/pinecone-io/pinecone-python-client)
- [Pinecone Agents Reference](https://github.com/pinecone-io/pinecone-agents-ref)
