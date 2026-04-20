from ..LLMInterface import LLMInterface
from typing import List, Union
import logging

logger = logging.getLogger(__name__)

class SentenceTransformerProvider(LLMInterface):

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)
        self.embedding_size = 384
        self.model_name = model_name
        logger.info(f"SentenceTransformerProvider loaded: {model_name}")

    def set_generation_model(self, model_id: str):
        pass

    def set_embedding_model(self, model_id: str, embedding_size: int):
        pass

    def generate_text(self, prompt: str, chat_history: list = [], max_output_tokens: int = None, temperature: float = None):
        return None

    def embed_text(self, text: Union[str, List[str]], document_type: str = None):
        if isinstance(text, str):
            text = [text]
        embeddings = self.model.encode(text)
        return embeddings.tolist()

    def construct_prompt(self, prompt: str, role: str):
        return {"role": role, "content": prompt}