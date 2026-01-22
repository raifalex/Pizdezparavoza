"""
Alex Agent - Input Processors
Handles all types of input: text, files, audio, etc.
"""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional
import PyPDF2
import docx
from datetime import datetime


class InputProcessor:
    """
    Master processor that handles all input types
    """

    def __init__(self, knowledge_base):
        self.knowledge_base = knowledge_base

    def process_text(self, text: str, category: str = "general",
                    metadata: Optional[Dict] = None) -> str:
        """Process direct text input"""
        doc_id = self.knowledge_base.add_knowledge(
            content=text,
            source="manual_text_input",
            category=category,
            metadata=metadata
        )
        return f"Processed text input. Added to knowledge base as {doc_id}"

    def process_file(self, file_path: str, category: str = "general") -> str:
        """Process uploaded file (PDF, DOCX, TXT)"""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Determine file type and extract content
        if file_path.suffix.lower() == '.pdf':
            content = self._extract_pdf(file_path)
        elif file_path.suffix.lower() in ['.docx', '.doc']:
            content = self._extract_docx(file_path)
        elif file_path.suffix.lower() == '.txt':
            content = self._extract_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_path.suffix}")

        # Add to knowledge base
        doc_id = self.knowledge_base.add_knowledge(
            content=content,
            source=f"file_upload:{file_path.name}",
            category=category,
            metadata={"original_filename": file_path.name}
        )

        return f"Processed file: {file_path.name}. Added to knowledge base as {doc_id}"

    def _extract_pdf(self, file_path: Path) -> str:
        """Extract text from PDF"""
        text_content = []

        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text_content.append(page.extract_text())

        return "\n".join(text_content)

    def _extract_docx(self, file_path: Path) -> str:
        """Extract text from Word document"""
        doc = docx.Document(file_path)
        return "\n".join([paragraph.text for paragraph in doc.paragraphs])

    def _extract_txt(self, file_path: Path) -> str:
        """Extract text from text file"""
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()

    def process_audio(self, audio_path: str, category: str = "podcast") -> str:
        """
        Process audio file (podcast, voice memo, etc.)
        Uses Whisper API for transcription
        """
        from openai import OpenAI

        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        # Transcribe audio
        with open(audio_path, "rb") as audio_file:
            transcription = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="text"
            )

        # Add transcription to knowledge base
        doc_id = self.knowledge_base.add_knowledge(
            content=transcription,
            source=f"audio_transcription:{Path(audio_path).name}",
            category=category,
            metadata={
                "original_audio": Path(audio_path).name,
                "transcription_date": datetime.now().isoformat()
            }
        )

        return f"Processed audio: {Path(audio_path).name}. Transcription added as {doc_id}"

    def process_batch(self, items: List[Dict[str, Any]]) -> List[str]:
        """
        Process multiple items at once

        Args:
            items: List of dicts with keys: type, content/path, category

        Returns:
            List of result messages
        """
        results = []

        for item in items:
            item_type = item.get('type')
            category = item.get('category', 'general')

            try:
                if item_type == 'text':
                    result = self.process_text(item['content'], category)
                elif item_type == 'file':
                    result = self.process_file(item['path'], category)
                elif item_type == 'audio':
                    result = self.process_audio(item['path'], category)
                else:
                    result = f"Unknown type: {item_type}"

                results.append(result)
            except Exception as e:
                results.append(f"Error processing {item_type}: {str(e)}")

        return results

    def process_structured_profile(self, profile_data: Dict[str, Any]) -> str:
        """
        Process structured biographical/profile data

        Example:
        {
            "biography": "Born in...",
            "interests": ["AI", "Technology"],
            "expertise_areas": ["Machine Learning", "Python"],
            "professional_background": {
                "current_role": "CTO",
                "company": "TechCorp"
            }
        }
        """
        self.knowledge_base.update_from_structured_data(profile_data)
        return "Updated persona with structured profile data"


class FeedProcessor:
    """
    Process external feeds and sources
    """

    def __init__(self, knowledge_base):
        self.knowledge_base = knowledge_base

    def process_social_media_export(self, platform: str, export_data: Dict) -> str:
        """
        Process social media exports (tweets, LinkedIn posts, etc.)
        to learn Alex's existing writing style
        """
        # This would parse the export data and extract posts
        # Add them to knowledge base to learn writing style
        pass

    def process_blog_posts(self, blog_urls: List[str]) -> str:
        """Process blog posts to learn about Alex's expertise and style"""
        pass

    def process_rss_feed(self, feed_url: str) -> str:
        """Monitor RSS feeds for Alex's published content"""
        pass


if __name__ == "__main__":
    # Example usage
    from alex_agent.knowledge_base.persona import AlexPersona

    persona = AlexPersona()
    processor = InputProcessor(persona)

    # Example: Process text
    result = processor.process_text(
        "I'm deeply passionate about AI ethics and responsible AI development. "
        "I've been working in the tech industry for over 15 years, focusing on "
        "machine learning and natural language processing.",
        category="professional_background"
    )
    print(result)

    # Example: Process structured profile
    profile = {
        "biography": "Tech leader with focus on AI innovation",
        "interests": ["AI", "Machine Learning", "Ethics", "Innovation"],
        "expertise_areas": ["NLP", "ML", "Python", "Leadership"],
        "personality_traits": ["thoughtful", "analytical", "passionate"],
        "values": ["integrity", "innovation", "continuous learning"]
    }
    result = processor.process_structured_profile(profile)
    print(result)
