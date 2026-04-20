from typing import List, Dict, Any, Optional
from stores.llm.providers import OpenAIProvider, SentenceTransformerProvider
from helpers.config import Settings, get_settings
import logging

logger = logging.getLogger(__name__)

class EmbeddingService:
    _instance: Optional['EmbeddingService'] = None

    def __init__(self, settings: Settings):
        self.settings = settings
        self._provider = None
        self._initialize_provider()

    def _initialize_provider(self):
        provider_type = self.settings.EMBEDDING_PROVIDER

        if provider_type == "SENTENCE_TRANSFORMERS" or not self.settings.OPENAI_API_KEY:
            try:
                self._provider = SentenceTransformerProvider(
                    model_name=self.settings.SENTENCE_TRANSFORMER_MODEL
                )
                logger.info(f"EmbeddingService: Using SentenceTransformer ({self.settings.SENTENCE_TRANSFORMER_MODEL})")
            except Exception as e:
                logger.error(f"Failed to load SentenceTransformer: {e}")
                self._provider = None
        elif provider_type == "OPENAI" and self.settings.OPENAI_API_KEY:
            self._provider = OpenAIProvider(
                api_key=self.settings.OPENAI_API_KEY,
                api_url=self.settings.OPENAI_API_URL if self.settings.OPENAI_API_URL else None,
                default_input_max_characters=self.settings.INPUT_DAFAULT_MAX_CHARACTERS,
                default_generation_max_output_tokens=self.settings.GENERATION_DAFAULT_MAX_TOKENS,
                default_generation_temperature=self.settings.GENERATION_DAFAULT_TEMPERATURE
            )
            self._provider.set_embedding_model(
                self.settings.EMBEDDING_MODEL,
                self.settings.EMBEDDING_SIZE
            )
            logger.info(f"EmbeddingService: Using OpenAI ({self.settings.EMBEDDING_MODEL})")

    @classmethod
    def get_instance(cls) -> 'EmbeddingService':
        if cls._instance is None:
            cls._instance = cls(get_settings())
        return cls._instance

    def embed_text(self, text: str) -> Optional[List[float]]:
        if not self._provider:
            logger.warning("No embedding provider configured")
            return None
        
        try:
            embeddings = self._provider.embed_text(text)
            return embeddings[0] if embeddings else None
        except Exception as e:
            logger.error(f"Error embedding text: {e}")
            return None

    def embed_texts(self, texts: List[str]) -> List[Optional[List[float]]]:
        if not self._provider:
            logger.warning("No embedding provider configured")
            return [None] * len(texts)
        
        try:
            embeddings = self._provider.embed_text(texts)
            return embeddings if embeddings else [None] * len(texts)
        except Exception as e:
            logger.error(f"Error embedding texts: {e}")
            return [None] * len(texts)

    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        texts = [chunk.get("content", "") for chunk in chunks]
        embeddings = self.embed_texts(texts)
        
        result = []
        for i, chunk in enumerate(chunks):
            chunk_copy = chunk.copy()
            chunk_copy["embedding"] = embeddings[i] if i < len(embeddings) else None
            result.append(chunk_copy)
        
        return result
