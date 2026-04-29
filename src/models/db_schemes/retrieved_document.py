from typing import Optional
from pydantic import BaseModel

class RetrievedDocument(BaseModel):
    text: str
    score: float
    metadata: Optional[dict] = None