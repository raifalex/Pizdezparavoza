"""
Alex Agent - Persona Knowledge Base
This module manages everything the system learns about Alex
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path


class AlexPersona:
    """
    The brain of Alex Agent - stores and retrieves knowledge about Alex
    """

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Initialize persona data structure
        self.persona_file = self.data_dir / "alex_persona.json"
        self.persona = self._load_persona()

        # Initialize vector database for semantic search
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.chroma_client = chromadb.PersistentClient(path=str(self.data_dir / "chroma_db"))
        self.collection = self.chroma_client.get_or_create_collection(
            name="alex_knowledge",
            metadata={"description": "Alex's personal knowledge base"}
        )

    def _load_persona(self) -> Dict[str, Any]:
        """Load existing persona or create new one"""
        if self.persona_file.exists():
            with open(self.persona_file, 'r') as f:
                return json.load(f)
        else:
            return {
                "name": "Alex",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "biography": "",
                "professional_background": {},
                "interests": [],
                "expertise_areas": [],
                "writing_style": {
                    "tone": [],
                    "favorite_phrases": [],
                    "vocabulary_level": "professional"
                },
                "personality_traits": [],
                "values": [],
                "goals": [],
                "experiences": [],
                "opinions": {},
                "statistics": {
                    "total_inputs": 0,
                    "total_memories": 0,
                    "last_update": datetime.now().isoformat()
                }
            }

    def save_persona(self):
        """Save persona to disk"""
        self.persona["updated_at"] = datetime.now().isoformat()
        with open(self.persona_file, 'w') as f:
            json.dump(self.persona, indent=2, fp=f)

    def add_knowledge(self, content: str, source: str, category: str = "general",
                     metadata: Optional[Dict] = None):
        """
        Add new knowledge about Alex to the knowledge base

        Args:
            content: The actual content/information
            source: Where this came from (file, manual input, etc.)
            category: Type of information (experience, opinion, expertise, etc.)
            metadata: Additional context
        """
        doc_id = f"{category}_{datetime.now().timestamp()}"

        # Create metadata
        meta = {
            "source": source,
            "category": category,
            "timestamp": datetime.now().isoformat(),
            **(metadata or {})
        }

        # Add to vector database for semantic search
        self.collection.add(
            documents=[content],
            metadatas=[meta],
            ids=[doc_id]
        )

        # Update persona statistics
        self.persona["statistics"]["total_memories"] += 1
        self.persona["statistics"]["total_inputs"] += 1
        self.persona["statistics"]["last_update"] = datetime.now().isoformat()

        # Extract and update structured information
        self._extract_persona_info(content, category)

        self.save_persona()
        return doc_id

    def _extract_persona_info(self, content: str, category: str):
        """
        Extract structured information from unstructured content
        This is a simplified version - can be enhanced with NLP
        """
        content_lower = content.lower()

        # Simple keyword extraction for interests
        interest_keywords = ["interested in", "passionate about", "love", "enjoy", "fascinated by"]
        for keyword in interest_keywords:
            if keyword in content_lower:
                # This is simplified - in production, use NLP to extract actual interests
                if category not in self.persona["interests"]:
                    self.persona["interests"].append(category)

        # Extract expertise mentions
        expertise_keywords = ["expert in", "experienced with", "skilled at", "specialize in"]
        for keyword in expertise_keywords:
            if keyword in content_lower:
                if category not in self.persona["expertise_areas"]:
                    self.persona["expertise_areas"].append(category)

    def retrieve_relevant_knowledge(self, query: str, n_results: int = 5) -> List[Dict]:
        """
        Retrieve relevant knowledge based on a query
        Uses semantic search to find similar content
        """
        results = self.collection.query(
            query_texts=[query],
            n_results=min(n_results, self.collection.count())
        )

        if not results['documents'][0]:
            return []

        # Format results
        relevant_knowledge = []
        for i, doc in enumerate(results['documents'][0]):
            relevant_knowledge.append({
                "content": doc,
                "metadata": results['metadatas'][0][i],
                "relevance_score": 1.0 - results['distances'][0][i] if 'distances' in results else 1.0
            })

        return relevant_knowledge

    def get_persona_summary(self) -> str:
        """
        Generate a text summary of Alex's persona
        Useful for prompting the content generation system
        """
        summary_parts = []

        if self.persona.get("biography"):
            summary_parts.append(f"Biography: {self.persona['biography']}")

        if self.persona.get("professional_background"):
            bg = self.persona['professional_background']
            summary_parts.append(f"Professional Background: {json.dumps(bg)}")

        if self.persona.get("interests"):
            summary_parts.append(f"Interests: {', '.join(self.persona['interests'])}")

        if self.persona.get("expertise_areas"):
            summary_parts.append(f"Expertise: {', '.join(self.persona['expertise_areas'])}")

        if self.persona.get("personality_traits"):
            summary_parts.append(f"Personality: {', '.join(self.persona['personality_traits'])}")

        if self.persona.get("values"):
            summary_parts.append(f"Values: {', '.join(self.persona['values'])}")

        if self.persona.get("writing_style"):
            style = self.persona['writing_style']
            summary_parts.append(f"Writing Style: {json.dumps(style)}")

        return "\n".join(summary_parts) if summary_parts else "No persona information available yet."

    def update_from_structured_data(self, data: Dict[str, Any]):
        """
        Update persona with structured data
        Useful for manual input of biographical information
        """
        for key, value in data.items():
            if key in self.persona:
                if isinstance(self.persona[key], list) and isinstance(value, list):
                    # Merge lists, avoiding duplicates
                    self.persona[key] = list(set(self.persona[key] + value))
                elif isinstance(self.persona[key], dict) and isinstance(value, dict):
                    # Merge dictionaries
                    self.persona[key].update(value)
                else:
                    # Replace value
                    self.persona[key] = value

        self.save_persona()

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about the knowledge base"""
        return {
            **self.persona["statistics"],
            "vector_db_count": self.collection.count(),
            "interests_count": len(self.persona.get("interests", [])),
            "expertise_count": len(self.persona.get("expertise_areas", []))
        }


if __name__ == "__main__":
    # Example usage
    persona = AlexPersona()

    # Add some example knowledge
    persona.add_knowledge(
        content="Alex is passionate about AI and machine learning, with 10 years of experience in software development.",
        source="manual_input",
        category="professional_background"
    )

    print("Persona Summary:")
    print(persona.get_persona_summary())
    print("\nStatistics:")
    print(json.dumps(persona.get_statistics(), indent=2))
