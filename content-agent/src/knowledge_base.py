"""
Knowledge Base for the Autonomous Thought Leadership Engine.

Uses ChromaDB for vector storage with multiple collections for different
content types, styles, and sources.
"""

import os
import json
import random
from datetime import datetime
from typing import Optional, List, Dict, Any

import chromadb
from chromadb.config import Settings

from .config import STYLE_RULES, FOCUS_AREAS
from .utils import (
    setup_logging,
    chunk_text,
    generate_content_id,
    clean_text,
    format_timestamp
)

logger = setup_logging(__name__)


class KnowledgeBase:
    """
    Multi-collection vector database for content knowledge management.

    Collections:
    - my_professional: Alex's CISO posts, technical articles
    - my_cultural: Personal stories, immigrant experiences
    - my_educational: Teaching content, career advice
    - discovered_professional: AI security news, breaches, compliance updates
    - discovered_cultural: Israeli news, parenting insights, travel content
    - discovered_educational: Career tips, teaching methods
    - writing_style: Style guide rules, tone examples
    - viral_hooks: Effective opening lines from viral posts
    - viral_templates: Full viral post structures
    - authority_frameworks: Alex's signature mental models
    - engagement_patterns: What drives comments/shares
    """

    COLLECTIONS = [
        'my_professional',
        'my_cultural',
        'my_educational',
        'discovered_professional',
        'discovered_cultural',
        'discovered_educational',
        'writing_style',
        'viral_hooks',
        'viral_templates',
        'authority_frameworks',
        'engagement_patterns'
    ]

    def __init__(self, persist_directory: str):
        """
        Initialize the knowledge base with ChromaDB.

        Args:
            persist_directory: Path to store the ChromaDB data
        """
        self.persist_directory = persist_directory
        os.makedirs(persist_directory, exist_ok=True)

        # Initialize ChromaDB client with persistence
        self.client = chromadb.Client(Settings(
            chroma_db_impl="duckdb+parquet",
            persist_directory=persist_directory,
            anonymized_telemetry=False
        ))

        # Initialize all collections
        self.collections = {}
        for collection_name in self.COLLECTIONS:
            self.collections[collection_name] = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )

        logger.info(f"Knowledge base initialized at {persist_directory}")
        self._initialize_style_guides()

    def _initialize_style_guides(self):
        """Initialize style guide collection if empty."""
        style_collection = self.collections['writing_style']
        if style_collection.count() == 0:
            logger.info("Initializing style guides...")
            for stream, rules in STYLE_RULES.items():
                doc_id = f"style_{stream}"
                style_text = json.dumps(rules, indent=2)
                style_collection.add(
                    ids=[doc_id],
                    documents=[style_text],
                    metadatas=[{
                        "stream": stream,
                        "type": "style_guide",
                        "date": format_timestamp()
                    }]
                )
            logger.info("Style guides initialized")

    def _get_collection_for_content(
        self,
        stream: str,
        source_type: str = 'original'
    ) -> str:
        """
        Get the appropriate collection name for content.

        Args:
            stream: Content stream (professional, cultural, educational)
            source_type: Either 'original' (my content) or 'discovered'

        Returns:
            Collection name string
        """
        if source_type == 'original':
            return f"my_{stream}"
        else:
            return f"discovered_{stream}"

    def load_original_content(
        self,
        stream: str,
        directory_path: str
    ) -> Dict[str, int]:
        """
        Load original content from files into the knowledge base.

        Supports .txt, .md, and .json files.

        Args:
            stream: The content stream (professional, cultural, educational)
            directory_path: Path to directory containing content files

        Returns:
            Dict with counts of loaded documents
        """
        collection_name = f"my_{stream}"
        collection = self.collections.get(collection_name)
        if not collection:
            raise ValueError(f"Unknown stream: {stream}")

        if not os.path.exists(directory_path):
            logger.warning(f"Directory not found: {directory_path}")
            return {"loaded": 0, "skipped": 0}

        loaded = 0
        skipped = 0

        for filename in os.listdir(directory_path):
            filepath = os.path.join(directory_path, filename)
            if not os.path.isfile(filepath):
                continue

            try:
                content = None
                metadata = {
                    "stream": stream,
                    "source_type": "original",
                    "date": format_timestamp(),
                    "platform": "unknown",
                    "filename": filename
                }

                if filename.endswith('.txt') or filename.endswith('.md'):
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()

                elif filename.endswith('.json'):
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        content = data.get('content', data.get('text', ''))
                        # Extract metadata from JSON
                        if 'platform' in data:
                            metadata['platform'] = data['platform']
                        if 'date' in data:
                            metadata['date'] = data['date']
                        if 'topic' in data:
                            metadata['topic'] = data['topic']

                if content:
                    content = clean_text(content)
                    # Chunk long content
                    chunks = chunk_text(content)

                    for i, chunk in enumerate(chunks):
                        doc_id = generate_content_id(chunk, stream)
                        chunk_metadata = metadata.copy()
                        chunk_metadata['chunk_index'] = i
                        chunk_metadata['total_chunks'] = len(chunks)
                        chunk_metadata['full_content'] = content[:2000]  # Store truncated full content

                        collection.add(
                            ids=[doc_id],
                            documents=[chunk],
                            metadatas=[chunk_metadata]
                        )

                    loaded += 1
                    logger.debug(f"Loaded {filename} ({len(chunks)} chunks)")

            except Exception as e:
                logger.error(f"Error loading {filename}: {e}")
                skipped += 1

        logger.info(f"Loaded {loaded} documents to {collection_name}, skipped {skipped}")
        return {"loaded": loaded, "skipped": skipped}

    def add_discovery(
        self,
        content: str,
        stream: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add discovered content to the knowledge base.

        Args:
            content: The content text
            stream: Content stream (professional, cultural, educational)
            metadata: Optional metadata dict

        Returns:
            The generated document ID
        """
        collection_name = f"discovered_{stream}"
        collection = self.collections.get(collection_name)
        if not collection:
            raise ValueError(f"Unknown stream: {stream}")

        content = clean_text(content)
        doc_id = generate_content_id(content, stream)

        # Build metadata
        doc_metadata = {
            "stream": stream,
            "source_type": "discovered",
            "date": format_timestamp(),
            "platform": "article",
            "topic": "",
            "engagement_score": 0,
            "relevance_score": 0,
            "source_url": "",
            "source_domain": ""
        }
        if metadata:
            doc_metadata.update(metadata)

        # Chunk if needed
        chunks = chunk_text(content)

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_{i}" if i > 0 else doc_id
            chunk_metadata = doc_metadata.copy()
            chunk_metadata['chunk_index'] = i
            chunk_metadata['total_chunks'] = len(chunks)

            collection.add(
                ids=[chunk_id],
                documents=[chunk],
                metadatas=[chunk_metadata]
            )

        logger.debug(f"Added discovery to {collection_name}: {doc_id}")
        return doc_id

    def query_similar(
        self,
        query: str,
        stream: str,
        source_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Find similar content using semantic search.

        Args:
            query: The query text
            stream: Content stream to search
            source_type: Filter by 'original' or 'discovered' (optional)
            top_k: Number of results to return

        Returns:
            List of result dicts with content and metadata
        """
        if source_type:
            collection_name = self._get_collection_for_content(stream, source_type)
            collections_to_search = [self.collections.get(collection_name)]
        else:
            # Search both original and discovered
            collections_to_search = [
                self.collections.get(f"my_{stream}"),
                self.collections.get(f"discovered_{stream}")
            ]

        results = []
        for collection in collections_to_search:
            if not collection:
                continue

            try:
                query_result = collection.query(
                    query_texts=[query],
                    n_results=top_k
                )

                if query_result['documents'] and query_result['documents'][0]:
                    for i, doc in enumerate(query_result['documents'][0]):
                        result = {
                            'content': doc,
                            'metadata': query_result['metadatas'][0][i] if query_result['metadatas'] else {},
                            'distance': query_result['distances'][0][i] if query_result['distances'] else 0
                        }
                        results.append(result)

            except Exception as e:
                logger.error(f"Query error in {collection.name}: {e}")

        # Sort by distance (lower is better) and return top_k
        results.sort(key=lambda x: x.get('distance', 999))
        return results[:top_k]

    def get_examples(self, stream: str, n: int = 3) -> List[Dict[str, Any]]:
        """
        Get random examples from original content for variety.

        Args:
            stream: Content stream
            n: Number of examples to return

        Returns:
            List of content examples with metadata
        """
        collection = self.collections.get(f"my_{stream}")
        if not collection or collection.count() == 0:
            return []

        # Get all items (limited for efficiency)
        try:
            all_items = collection.get(limit=100)
            if not all_items['documents']:
                return []

            indices = list(range(len(all_items['documents'])))
            random.shuffle(indices)
            selected = indices[:n]

            results = []
            for i in selected:
                results.append({
                    'content': all_items['documents'][i],
                    'metadata': all_items['metadatas'][i] if all_items['metadatas'] else {}
                })

            return results

        except Exception as e:
            logger.error(f"Error getting examples from {stream}: {e}")
            return []

    def get_style_guide(self, stream: str) -> Dict[str, Any]:
        """
        Get the writing style rules for a stream.

        Args:
            stream: Content stream

        Returns:
            Style guide dict
        """
        # First try to get from collection
        collection = self.collections.get('writing_style')
        if collection:
            try:
                result = collection.get(ids=[f"style_{stream}"])
                if result['documents'] and result['documents'][0]:
                    return json.loads(result['documents'][0])
            except Exception:
                pass

        # Fallback to config
        return STYLE_RULES.get(stream, {})

    def add_viral_hook(
        self,
        hook: str,
        platform: str,
        topic: str,
        engagement_score: float
    ) -> str:
        """
        Add an effective hook to the viral_hooks collection.

        Args:
            hook: The opening line/hook text
            platform: Source platform
            topic: Topic category
            engagement_score: Effectiveness score (0-10)

        Returns:
            Document ID
        """
        collection = self.collections.get('viral_hooks')
        doc_id = generate_content_id(hook, 'viral_hook')

        collection.add(
            ids=[doc_id],
            documents=[hook],
            metadatas=[{
                "platform": platform,
                "topic": topic,
                "engagement_score": engagement_score,
                "date": format_timestamp()
            }]
        )

        logger.debug(f"Added viral hook: {hook[:50]}...")
        return doc_id

    def add_viral_template(
        self,
        template: Dict[str, Any],
        topic: str,
        engagement_score: float
    ) -> str:
        """
        Add a viral post template to the collection.

        Args:
            template: Template structure dict
            topic: Topic category
            engagement_score: Effectiveness score

        Returns:
            Document ID
        """
        collection = self.collections.get('viral_templates')
        doc_id = generate_content_id(json.dumps(template), 'viral_template')

        collection.add(
            ids=[doc_id],
            documents=[json.dumps(template)],
            metadatas=[{
                "topic": topic,
                "engagement_score": engagement_score,
                "date": format_timestamp()
            }]
        )

        return doc_id

    def add_authority_framework(
        self,
        name: str,
        description: str,
        components: List[str]
    ) -> str:
        """
        Add a signature framework to the collection.

        Args:
            name: Framework name (e.g., "Assume Breach Parenting")
            description: What this framework does
            components: Key components/steps

        Returns:
            Document ID
        """
        collection = self.collections.get('authority_frameworks')
        framework = {
            "name": name,
            "description": description,
            "components": components
        }
        doc_id = generate_content_id(name, 'framework')

        collection.add(
            ids=[doc_id],
            documents=[json.dumps(framework)],
            metadatas=[{
                "framework_name": name,
                "date": format_timestamp()
            }]
        )

        logger.info(f"Added authority framework: {name}")
        return doc_id

    def get_viral_hooks(
        self,
        topic: Optional[str] = None,
        platform: Optional[str] = None,
        top_k: int = 5
    ) -> List[str]:
        """
        Get effective hooks, optionally filtered by topic/platform.

        Args:
            topic: Filter by topic (optional)
            platform: Filter by platform (optional)
            top_k: Number of hooks to return

        Returns:
            List of hook strings
        """
        collection = self.collections.get('viral_hooks')
        if not collection or collection.count() == 0:
            return []

        try:
            if topic:
                results = collection.query(
                    query_texts=[topic],
                    n_results=top_k
                )
            else:
                results = collection.get(limit=top_k)

            if results.get('documents'):
                docs = results['documents']
                if isinstance(docs[0], list):
                    return docs[0][:top_k]
                return docs[:top_k]

        except Exception as e:
            logger.error(f"Error getting viral hooks: {e}")

        return []

    def get_authority_framework(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific authority framework by name.

        Args:
            name: Framework name

        Returns:
            Framework dict or None
        """
        collection = self.collections.get('authority_frameworks')
        if not collection:
            return None

        try:
            results = collection.query(
                query_texts=[name],
                n_results=1
            )

            if results['documents'] and results['documents'][0]:
                return json.loads(results['documents'][0][0])

        except Exception as e:
            logger.error(f"Error getting framework: {e}")

        return None

    def get_stats(self) -> Dict[str, int]:
        """
        Get statistics about collection sizes.

        Returns:
            Dict mapping collection names to document counts
        """
        stats = {}
        for name, collection in self.collections.items():
            try:
                stats[name] = collection.count()
            except Exception:
                stats[name] = 0

        return stats

    def persist(self):
        """Persist the database to disk."""
        try:
            self.client.persist()
            logger.debug("Knowledge base persisted")
        except Exception as e:
            logger.error(f"Error persisting knowledge base: {e}")

    def clear_collection(self, collection_name: str):
        """
        Clear all documents from a collection.

        Args:
            collection_name: Name of collection to clear
        """
        if collection_name in self.collections:
            self.client.delete_collection(collection_name)
            self.collections[collection_name] = self.client.get_or_create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"Cleared collection: {collection_name}")
