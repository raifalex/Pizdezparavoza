"""
Knowledge Base for the Autonomous Thought Leadership Engine.

Uses Pinecone for vector storage with namespaces for different
content types, styles, and sources.
"""

import os
import json
import random
import hashlib
from datetime import datetime
from typing import Optional, List, Dict, Any

from pinecone import Pinecone, ServerlessSpec

from .config import (
    STYLE_RULES,
    FOCUS_AREAS,
    PINECONE_API_KEY,
    PINECONE_INDEX_NAME,
    PINECONE_DIMENSION
)
from .utils import (
    setup_logging,
    chunk_text,
    generate_content_id,
    clean_text,
    format_timestamp
)

logger = setup_logging(__name__)

# Try to import sentence-transformers for embeddings
try:
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False
    logger.warning("sentence-transformers not available, using fallback embeddings")


class KnowledgeBase:
    """
    Multi-namespace vector database for content knowledge management using Pinecone.

    Namespaces (equivalent to collections):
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

    NAMESPACES = [
        # Original content by stream
        'my_professional',
        'my_cultural',
        'my_educational',
        # Discovered/researched content
        'discovered_professional',
        'discovered_cultural',
        'discovered_educational',
        # Training data
        'training_files',      # Raw text files, PDFs, docs
        'training_podcasts',   # Podcast transcripts
        'training_articles',   # Web articles for training
        # Research data
        'research_sources',    # Source URLs and metadata
        'research_insights',   # Key insights extracted
        'research_trends',     # Trending topics
        # Style and patterns
        'writing_style',
        'viral_hooks',
        'viral_templates',
        'authority_frameworks',
        'engagement_patterns'
    ]

    def __init__(self, persist_directory: str = None):
        """
        Initialize the knowledge base with Pinecone.

        Args:
            persist_directory: Ignored for Pinecone (kept for compatibility)
        """
        self.persist_directory = persist_directory  # Kept for compatibility

        # Initialize Pinecone
        self.pc = Pinecone(api_key=PINECONE_API_KEY)

        # Create or connect to index
        self._ensure_index()
        self.index = self.pc.Index(PINECONE_INDEX_NAME)

        # Initialize embedding model
        if HAS_SENTENCE_TRANSFORMERS:
            self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
            self.dimension = 384  # MiniLM dimension
        else:
            self.embedding_model = None
            self.dimension = PINECONE_DIMENSION

        logger.info(f"Knowledge base initialized with Pinecone index: {PINECONE_INDEX_NAME}")
        self._initialize_style_guides()

    def _ensure_index(self):
        """Create Pinecone index if it doesn't exist."""
        existing_indexes = [idx.name for idx in self.pc.list_indexes()]

        if PINECONE_INDEX_NAME not in existing_indexes:
            logger.info(f"Creating Pinecone index: {PINECONE_INDEX_NAME}")
            self.pc.create_index(
                name=PINECONE_INDEX_NAME,
                dimension=384,  # MiniLM-L6-v2 dimension
                metric='cosine',
                spec=ServerlessSpec(
                    cloud='aws',
                    region='us-east-1'
                )
            )
            logger.info(f"Index {PINECONE_INDEX_NAME} created")
        else:
            logger.info(f"Using existing index: {PINECONE_INDEX_NAME}")

    def _get_embedding(self, text: str) -> List[float]:
        """
        Generate embedding vector for text.

        Args:
            text: Text to embed

        Returns:
            List of floats representing the embedding
        """
        if self.embedding_model:
            embedding = self.embedding_model.encode(text)
            return embedding.tolist()
        else:
            # Fallback: simple hash-based pseudo-embedding (not recommended for production)
            hash_obj = hashlib.sha256(text.encode())
            hash_bytes = hash_obj.digest()
            # Convert to list of floats between -1 and 1
            embedding = []
            for i in range(0, min(len(hash_bytes), self.dimension), 1):
                val = (hash_bytes[i % len(hash_bytes)] / 127.5) - 1.0
                embedding.append(val)
            # Pad if needed
            while len(embedding) < self.dimension:
                embedding.append(0.0)
            return embedding[:self.dimension]

    def _initialize_style_guides(self):
        """Initialize style guide namespace if empty."""
        try:
            # Check if style guides exist
            test_result = self.index.query(
                vector=self._get_embedding("style guide"),
                namespace='writing_style',
                top_k=1
            )

            if not test_result.matches:
                logger.info("Initializing style guides...")
                vectors = []
                for stream, rules in STYLE_RULES.items():
                    doc_id = f"style_{stream}"
                    style_text = json.dumps(rules, indent=2)
                    vectors.append({
                        'id': doc_id,
                        'values': self._get_embedding(style_text),
                        'metadata': {
                            'stream': stream,
                            'type': 'style_guide',
                            'date': format_timestamp(),
                            'content': style_text[:1000]  # Pinecone metadata limit
                        }
                    })

                if vectors:
                    self.index.upsert(vectors=vectors, namespace='writing_style')
                logger.info("Style guides initialized")

        except Exception as e:
            logger.warning(f"Could not initialize style guides: {e}")

    def _get_namespace_for_content(
        self,
        stream: str,
        source_type: str = 'original'
    ) -> str:
        """
        Get the appropriate namespace for content.

        Args:
            stream: Content stream (professional, cultural, educational)
            source_type: Either 'original' (my content) or 'discovered'

        Returns:
            Namespace string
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
        namespace = f"my_{stream}"

        if not os.path.exists(directory_path):
            logger.warning(f"Directory not found: {directory_path}")
            return {"loaded": 0, "skipped": 0}

        loaded = 0
        skipped = 0
        vectors = []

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
                        if 'platform' in data:
                            metadata['platform'] = data['platform']
                        if 'date' in data:
                            metadata['date'] = data['date']
                        if 'topic' in data:
                            metadata['topic'] = data['topic']

                if content:
                    content = clean_text(content)
                    chunks = chunk_text(content)

                    for i, chunk in enumerate(chunks):
                        doc_id = generate_content_id(chunk, stream)
                        chunk_metadata = metadata.copy()
                        chunk_metadata['chunk_index'] = i
                        chunk_metadata['total_chunks'] = len(chunks)
                        chunk_metadata['content'] = chunk[:1000]  # Store truncated content

                        vectors.append({
                            'id': doc_id,
                            'values': self._get_embedding(chunk),
                            'metadata': chunk_metadata
                        })

                    loaded += 1
                    logger.debug(f"Loaded {filename} ({len(chunks)} chunks)")

                    # Batch upsert every 100 vectors
                    if len(vectors) >= 100:
                        self.index.upsert(vectors=vectors, namespace=namespace)
                        vectors = []

            except Exception as e:
                logger.error(f"Error loading {filename}: {e}")
                skipped += 1

        # Upsert remaining vectors
        if vectors:
            self.index.upsert(vectors=vectors, namespace=namespace)

        logger.info(f"Loaded {loaded} documents to {namespace}, skipped {skipped}")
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
        namespace = f"discovered_{stream}"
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
            "source_domain": "",
            "content": content[:1000]  # Truncate for metadata limit
        }
        if metadata:
            for k, v in metadata.items():
                if isinstance(v, str):
                    doc_metadata[k] = v[:500]  # Limit string length
                elif isinstance(v, (int, float)):
                    doc_metadata[k] = v

        # Chunk if needed
        chunks = chunk_text(content)
        vectors = []

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_{i}" if i > 0 else doc_id
            chunk_metadata = doc_metadata.copy()
            chunk_metadata['chunk_index'] = i
            chunk_metadata['total_chunks'] = len(chunks)
            chunk_metadata['content'] = chunk[:1000]

            vectors.append({
                'id': chunk_id,
                'values': self._get_embedding(chunk),
                'metadata': chunk_metadata
            })

        self.index.upsert(vectors=vectors, namespace=namespace)
        logger.debug(f"Added discovery to {namespace}: {doc_id}")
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
        query_embedding = self._get_embedding(query)
        results = []

        if source_type:
            namespaces_to_search = [self._get_namespace_for_content(stream, source_type)]
        else:
            namespaces_to_search = [f"my_{stream}", f"discovered_{stream}"]

        for namespace in namespaces_to_search:
            try:
                query_result = self.index.query(
                    vector=query_embedding,
                    namespace=namespace,
                    top_k=top_k,
                    include_metadata=True
                )

                for match in query_result.matches:
                    result = {
                        'content': match.metadata.get('content', ''),
                        'metadata': match.metadata,
                        'distance': 1 - match.score  # Convert similarity to distance
                    }
                    results.append(result)

            except Exception as e:
                logger.error(f"Query error in namespace {namespace}: {e}")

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
        namespace = f"my_{stream}"

        try:
            # Query with a random vector to get diverse results
            random_embedding = [random.uniform(-1, 1) for _ in range(384)]
            query_result = self.index.query(
                vector=random_embedding,
                namespace=namespace,
                top_k=n * 2,  # Get more to allow for variety
                include_metadata=True
            )

            results = []
            for match in query_result.matches[:n]:
                results.append({
                    'content': match.metadata.get('content', ''),
                    'metadata': match.metadata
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
        try:
            query_result = self.index.query(
                vector=self._get_embedding(f"style guide for {stream}"),
                namespace='writing_style',
                top_k=1,
                include_metadata=True,
                filter={"stream": stream}
            )

            if query_result.matches:
                content = query_result.matches[0].metadata.get('content', '{}')
                return json.loads(content)

        except Exception as e:
            logger.error(f"Error getting style guide: {e}")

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
        Add an effective hook to the viral_hooks namespace.

        Args:
            hook: The opening line/hook text
            platform: Source platform
            topic: Topic category
            engagement_score: Effectiveness score (0-10)

        Returns:
            Document ID
        """
        doc_id = generate_content_id(hook, 'viral_hook')

        self.index.upsert(
            vectors=[{
                'id': doc_id,
                'values': self._get_embedding(hook),
                'metadata': {
                    'content': hook[:1000],
                    'platform': platform,
                    'topic': topic,
                    'engagement_score': engagement_score,
                    'date': format_timestamp()
                }
            }],
            namespace='viral_hooks'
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
        Add a viral post template to the namespace.

        Args:
            template: Template structure dict
            topic: Topic category
            engagement_score: Effectiveness score

        Returns:
            Document ID
        """
        template_str = json.dumps(template)
        doc_id = generate_content_id(template_str, 'viral_template')

        self.index.upsert(
            vectors=[{
                'id': doc_id,
                'values': self._get_embedding(template_str),
                'metadata': {
                    'content': template_str[:1000],
                    'topic': topic,
                    'engagement_score': engagement_score,
                    'date': format_timestamp()
                }
            }],
            namespace='viral_templates'
        )

        return doc_id

    def add_authority_framework(
        self,
        name: str,
        description: str,
        components: List[str]
    ) -> str:
        """
        Add a signature framework to the namespace.

        Args:
            name: Framework name (e.g., "Assume Breach Parenting")
            description: What this framework does
            components: Key components/steps

        Returns:
            Document ID
        """
        framework = {
            "name": name,
            "description": description,
            "components": components
        }
        framework_str = json.dumps(framework)
        doc_id = generate_content_id(name, 'framework')

        self.index.upsert(
            vectors=[{
                'id': doc_id,
                'values': self._get_embedding(f"{name} {description}"),
                'metadata': {
                    'content': framework_str[:1000],
                    'framework_name': name,
                    'date': format_timestamp()
                }
            }],
            namespace='authority_frameworks'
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
        try:
            query_text = topic if topic else "viral engaging hook"
            query_result = self.index.query(
                vector=self._get_embedding(query_text),
                namespace='viral_hooks',
                top_k=top_k,
                include_metadata=True
            )

            hooks = []
            for match in query_result.matches:
                hooks.append(match.metadata.get('content', ''))

            return hooks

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
        try:
            query_result = self.index.query(
                vector=self._get_embedding(name),
                namespace='authority_frameworks',
                top_k=1,
                include_metadata=True
            )

            if query_result.matches:
                content = query_result.matches[0].metadata.get('content', '{}')
                return json.loads(content)

        except Exception as e:
            logger.error(f"Error getting framework: {e}")

        return None

    def get_stats(self) -> Dict[str, int]:
        """
        Get statistics about namespace sizes.

        Returns:
            Dict mapping namespace names to document counts
        """
        stats = {}
        try:
            index_stats = self.index.describe_index_stats()
            namespaces = index_stats.get('namespaces', {})

            for namespace in self.NAMESPACES:
                if namespace in namespaces:
                    stats[namespace] = namespaces[namespace].get('vector_count', 0)
                else:
                    stats[namespace] = 0

        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            for namespace in self.NAMESPACES:
                stats[namespace] = 0

        return stats

    def persist(self):
        """Persist is automatic with Pinecone (kept for compatibility)."""
        logger.debug("Pinecone auto-persists - no action needed")

    def clear_collection(self, collection_name: str):
        """
        Clear all documents from a namespace.

        Args:
            collection_name: Name of namespace to clear
        """
        try:
            self.index.delete(delete_all=True, namespace=collection_name)
            logger.info(f"Cleared namespace: {collection_name}")
        except Exception as e:
            logger.error(f"Error clearing namespace {collection_name}: {e}")

    # =========================================================================
    # FILE INGESTION METHODS
    # =========================================================================

    def ingest_file(
        self,
        file_path: str,
        file_type: str = 'auto',
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Ingest a file into the training_files namespace.

        Supports: .txt, .md, .pdf, .docx, .json

        Args:
            file_path: Path to file
            file_type: File type ('auto' to detect, or 'txt', 'pdf', 'docx')
            metadata: Additional metadata

        Returns:
            Dict with ingestion results
        """
        if not os.path.exists(file_path):
            return {"success": False, "error": f"File not found: {file_path}"}

        filename = os.path.basename(file_path)

        # Auto-detect file type
        if file_type == 'auto':
            ext = os.path.splitext(filename)[1].lower()
            file_type = ext.replace('.', '')

        # Extract content based on file type
        content = None
        try:
            if file_type in ['txt', 'md']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

            elif file_type == 'json':
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    content = data.get('content', data.get('text', json.dumps(data)))

            elif file_type == 'pdf':
                content = self._extract_pdf(file_path)

            elif file_type == 'docx':
                content = self._extract_docx(file_path)

            else:
                # Try as plain text
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()

        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return {"success": False, "error": str(e)}

        if not content:
            return {"success": False, "error": "No content extracted"}

        # Clean and chunk content
        content = clean_text(content)
        chunks = chunk_text(content, max_chars=1500)

        # Build metadata
        doc_metadata = {
            "filename": filename,
            "file_type": file_type,
            "file_path": file_path,
            "date_ingested": format_timestamp(),
            "source_type": "file",
            "total_chars": len(content)
        }
        if metadata:
            doc_metadata.update(metadata)

        # Upsert chunks
        vectors = []
        doc_id = generate_content_id(content, 'file')

        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk{i}"
            chunk_metadata = doc_metadata.copy()
            chunk_metadata['chunk_index'] = i
            chunk_metadata['total_chunks'] = len(chunks)
            chunk_metadata['content'] = chunk[:1000]

            vectors.append({
                'id': chunk_id,
                'values': self._get_embedding(chunk),
                'metadata': chunk_metadata
            })

            # Batch upsert
            if len(vectors) >= 100:
                self.index.upsert(vectors=vectors, namespace='training_files')
                vectors = []

        if vectors:
            self.index.upsert(vectors=vectors, namespace='training_files')

        logger.info(f"Ingested file: {filename} ({len(chunks)} chunks)")
        return {
            "success": True,
            "filename": filename,
            "chunks": len(chunks),
            "doc_id": doc_id
        }

    def ingest_directory(
        self,
        directory_path: str,
        recursive: bool = True,
        extensions: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Ingest all files from a directory.

        Args:
            directory_path: Path to directory
            recursive: Search subdirectories
            extensions: File extensions to include (default: txt, md, pdf, docx, json)

        Returns:
            Dict with ingestion summary
        """
        if extensions is None:
            extensions = ['.txt', '.md', '.pdf', '.docx', '.json']

        if not os.path.exists(directory_path):
            return {"success": False, "error": f"Directory not found: {directory_path}"}

        results = {"success": True, "files_processed": 0, "files_failed": 0, "total_chunks": 0}

        for root, dirs, files in os.walk(directory_path):
            for filename in files:
                ext = os.path.splitext(filename)[1].lower()
                if ext in extensions:
                    file_path = os.path.join(root, filename)
                    result = self.ingest_file(file_path)

                    if result.get('success'):
                        results['files_processed'] += 1
                        results['total_chunks'] += result.get('chunks', 0)
                    else:
                        results['files_failed'] += 1

            if not recursive:
                break

        logger.info(f"Directory ingestion complete: {results['files_processed']} files, {results['total_chunks']} chunks")
        return results

    def _extract_pdf(self, file_path: str) -> Optional[str]:
        """Extract text from PDF file."""
        try:
            import PyPDF2
            text_parts = []
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text_parts.append(page.extract_text() or '')
            return '\n'.join(text_parts)
        except ImportError:
            logger.warning("PyPDF2 not installed. Install with: pip install PyPDF2")
            return None
        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
            return None

    def _extract_docx(self, file_path: str) -> Optional[str]:
        """Extract text from DOCX file."""
        try:
            from docx import Document
            doc = Document(file_path)
            return '\n'.join([para.text for para in doc.paragraphs])
        except ImportError:
            logger.warning("python-docx not installed. Install with: pip install python-docx")
            return None
        except Exception as e:
            logger.error(f"DOCX extraction error: {e}")
            return None

    # =========================================================================
    # PODCAST / AUDIO TRANSCRIPT METHODS
    # =========================================================================

    def add_podcast_transcript(
        self,
        transcript: str,
        title: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Add a podcast transcript to the training_podcasts namespace.

        Args:
            transcript: Full transcript text
            title: Podcast episode title
            metadata: Additional metadata (speaker, date, url, etc.)

        Returns:
            Dict with ingestion results
        """
        transcript = clean_text(transcript)
        chunks = chunk_text(transcript, max_chars=1500)

        doc_id = generate_content_id(transcript, 'podcast')

        doc_metadata = {
            "title": title[:200],
            "source_type": "podcast",
            "date_ingested": format_timestamp(),
            "total_chars": len(transcript),
            "episode_url": "",
            "speaker": "",
            "topics": ""
        }
        if metadata:
            for k, v in metadata.items():
                if isinstance(v, str):
                    doc_metadata[k] = v[:500]
                elif isinstance(v, (int, float)):
                    doc_metadata[k] = v

        vectors = []
        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk{i}"
            chunk_metadata = doc_metadata.copy()
            chunk_metadata['chunk_index'] = i
            chunk_metadata['total_chunks'] = len(chunks)
            chunk_metadata['content'] = chunk[:1000]

            vectors.append({
                'id': chunk_id,
                'values': self._get_embedding(chunk),
                'metadata': chunk_metadata
            })

            if len(vectors) >= 100:
                self.index.upsert(vectors=vectors, namespace='training_podcasts')
                vectors = []

        if vectors:
            self.index.upsert(vectors=vectors, namespace='training_podcasts')

        logger.info(f"Added podcast transcript: {title} ({len(chunks)} chunks)")
        return {
            "success": True,
            "title": title,
            "chunks": len(chunks),
            "doc_id": doc_id
        }

    def add_podcast_from_file(
        self,
        file_path: str,
        title: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Add podcast transcript from a file.

        Args:
            file_path: Path to transcript file (.txt, .md, .json)
            title: Episode title (defaults to filename)
            metadata: Additional metadata

        Returns:
            Dict with ingestion results
        """
        if not os.path.exists(file_path):
            return {"success": False, "error": f"File not found: {file_path}"}

        filename = os.path.basename(file_path)
        title = title or os.path.splitext(filename)[0]

        try:
            if file_path.endswith('.json'):
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    transcript = data.get('transcript', data.get('text', data.get('content', '')))
                    if not metadata:
                        metadata = {k: v for k, v in data.items() if k not in ['transcript', 'text', 'content']}
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    transcript = f.read()

            return self.add_podcast_transcript(transcript, title, metadata)

        except Exception as e:
            logger.error(f"Error loading podcast file: {e}")
            return {"success": False, "error": str(e)}

    # =========================================================================
    # RESEARCH DATA METHODS
    # =========================================================================

    def add_research_source(
        self,
        url: str,
        title: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add a research source with full content.

        Args:
            url: Source URL
            title: Article/page title
            content: Full text content
            metadata: Additional metadata (author, date, domain, etc.)

        Returns:
            Document ID
        """
        content = clean_text(content)
        chunks = chunk_text(content, max_chars=1500)
        doc_id = generate_content_id(url, 'research')

        doc_metadata = {
            "url": url[:500],
            "title": title[:200],
            "source_type": "research",
            "date_ingested": format_timestamp(),
            "domain": self._extract_domain(url),
            "total_chars": len(content),
            "author": "",
            "publish_date": "",
            "relevance_score": 0
        }
        if metadata:
            for k, v in metadata.items():
                if isinstance(v, str):
                    doc_metadata[k] = v[:500]
                elif isinstance(v, (int, float)):
                    doc_metadata[k] = v

        vectors = []
        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc_id}_chunk{i}"
            chunk_metadata = doc_metadata.copy()
            chunk_metadata['chunk_index'] = i
            chunk_metadata['total_chunks'] = len(chunks)
            chunk_metadata['content'] = chunk[:1000]

            vectors.append({
                'id': chunk_id,
                'values': self._get_embedding(chunk),
                'metadata': chunk_metadata
            })

            if len(vectors) >= 100:
                self.index.upsert(vectors=vectors, namespace='research_sources')
                vectors = []

        if vectors:
            self.index.upsert(vectors=vectors, namespace='research_sources')

        logger.info(f"Added research source: {title[:50]}... ({len(chunks)} chunks)")
        return doc_id

    def add_research_insight(
        self,
        insight: str,
        topic: str,
        source_url: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add a key insight extracted from research.

        Args:
            insight: The insight text
            topic: Topic category
            source_url: URL where insight was found
            metadata: Additional metadata

        Returns:
            Document ID
        """
        doc_id = generate_content_id(insight, 'insight')

        doc_metadata = {
            "content": insight[:1000],
            "topic": topic[:100],
            "source_url": (source_url or "")[:500],
            "source_type": "insight",
            "date_ingested": format_timestamp()
        }
        if metadata:
            for k, v in metadata.items():
                if isinstance(v, str):
                    doc_metadata[k] = v[:500]
                elif isinstance(v, (int, float)):
                    doc_metadata[k] = v

        self.index.upsert(
            vectors=[{
                'id': doc_id,
                'values': self._get_embedding(insight),
                'metadata': doc_metadata
            }],
            namespace='research_insights'
        )

        logger.debug(f"Added research insight: {insight[:50]}...")
        return doc_id

    def add_trend(
        self,
        trend: str,
        category: str,
        urgency: int = 5,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Add a trending topic.

        Args:
            trend: Trend description
            category: Category (security, tech, cultural, etc.)
            urgency: Urgency score 1-10
            metadata: Additional metadata

        Returns:
            Document ID
        """
        doc_id = generate_content_id(trend, 'trend')

        doc_metadata = {
            "content": trend[:1000],
            "category": category[:50],
            "urgency": urgency,
            "source_type": "trend",
            "date_detected": format_timestamp()
        }
        if metadata:
            for k, v in metadata.items():
                if isinstance(v, str):
                    doc_metadata[k] = v[:500]
                elif isinstance(v, (int, float)):
                    doc_metadata[k] = v

        self.index.upsert(
            vectors=[{
                'id': doc_id,
                'values': self._get_embedding(trend),
                'metadata': doc_metadata
            }],
            namespace='research_trends'
        )

        logger.debug(f"Added trend: {trend[:50]}...")
        return doc_id

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            return parsed.netloc or ""
        except Exception:
            return ""

    # =========================================================================
    # UNIVERSAL SEARCH METHODS
    # =========================================================================

    def search_all(
        self,
        query: str,
        top_k: int = 10,
        namespaces: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search across all or specified namespaces.

        Args:
            query: Search query
            top_k: Results per namespace
            namespaces: List of namespaces to search (default: all)

        Returns:
            Combined list of results sorted by relevance
        """
        if namespaces is None:
            namespaces = self.NAMESPACES

        query_embedding = self._get_embedding(query)
        all_results = []

        for namespace in namespaces:
            try:
                result = self.index.query(
                    vector=query_embedding,
                    namespace=namespace,
                    top_k=top_k,
                    include_metadata=True
                )

                for match in result.matches:
                    all_results.append({
                        'namespace': namespace,
                        'id': match.id,
                        'score': match.score,
                        'content': match.metadata.get('content', ''),
                        'metadata': match.metadata
                    })

            except Exception as e:
                logger.error(f"Search error in {namespace}: {e}")

        # Sort by score (higher is better)
        all_results.sort(key=lambda x: x.get('score', 0), reverse=True)
        return all_results[:top_k * 2]

    def search_training_data(
        self,
        query: str,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search only training data (files, podcasts, articles).

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            List of matching training data
        """
        training_namespaces = ['training_files', 'training_podcasts', 'training_articles']
        return self.search_all(query, top_k, training_namespaces)

    def search_research(
        self,
        query: str,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search only research data (sources, insights, trends).

        Args:
            query: Search query
            top_k: Number of results

        Returns:
            List of matching research data
        """
        research_namespaces = ['research_sources', 'research_insights', 'research_trends']
        return self.search_all(query, top_k, research_namespaces)

    def get_recent_trends(self, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent trends sorted by urgency.

        Args:
            top_k: Number of trends to return

        Returns:
            List of trend data
        """
        try:
            # Use a generic query to get trends
            result = self.index.query(
                vector=self._get_embedding("trending security news important"),
                namespace='research_trends',
                top_k=top_k,
                include_metadata=True
            )

            trends = []
            for match in result.matches:
                trends.append({
                    'trend': match.metadata.get('content', ''),
                    'category': match.metadata.get('category', ''),
                    'urgency': match.metadata.get('urgency', 5),
                    'date': match.metadata.get('date_detected', ''),
                    'score': match.score
                })

            # Sort by urgency
            trends.sort(key=lambda x: x.get('urgency', 0), reverse=True)
            return trends

        except Exception as e:
            logger.error(f"Error getting trends: {e}")
            return []

    def get_full_stats(self) -> Dict[str, Any]:
        """
        Get comprehensive statistics about all namespaces.

        Returns:
            Dict with detailed stats
        """
        stats = {
            "namespaces": {},
            "total_vectors": 0,
            "training_data": 0,
            "research_data": 0,
            "content_data": 0
        }

        try:
            index_stats = self.index.describe_index_stats()
            namespaces_data = index_stats.get('namespaces', {})

            for namespace in self.NAMESPACES:
                count = namespaces_data.get(namespace, {}).get('vector_count', 0)
                stats['namespaces'][namespace] = count
                stats['total_vectors'] += count

                if namespace.startswith('training_'):
                    stats['training_data'] += count
                elif namespace.startswith('research_'):
                    stats['research_data'] += count
                elif namespace.startswith('my_') or namespace.startswith('discovered_'):
                    stats['content_data'] += count

        except Exception as e:
            logger.error(f"Error getting full stats: {e}")

        return stats
