from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import text
import json
import logging
from typing import List, Optional, Dict, Any

logger = logging.getLogger(__name__)

class VectorDBService:
    _instance: Optional['VectorDBService'] = None

    def __init__(self, db_url: str, embedding_size: int = 384):
        self.db_url = db_url
        self.embedding_size = embedding_size
        self.engine = None
        self.session_maker = None

    @classmethod
    def get_instance(cls, db_url: str = None, embedding_size: int = 384) -> 'VectorDBService':
        if cls._instance is None:
            settings = __import__('helpers.config', fromlist=['get_settings']).get_settings()
            url = db_url or settings.POSTGRESQL_URL
            size = embedding_size or settings.EMBEDDING_SIZE
            if settings.EMBEDDING_PROVIDER == "SENTENCE_TRANSFORMERS":
                size = 384
            cls._instance = cls(url, size)
        return cls._instance

    async def connect(self):
        try:
            async_url = self.db_url.replace("postgresql://", "postgresql+asyncpg://")
            self.engine = create_async_engine(async_url, echo=False)
            self.session_maker = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
            
            async with self.engine.begin() as conn:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            logger.info("VectorDBService connected to PostgreSQL")
        except Exception as e:
            logger.error(f"Failed to connect to PostgreSQL: {e}")
            raise

    async def disconnect(self):
        if self.engine:
            await self.engine.dispose()
            self.engine = None
            self.session_maker = None
            logger.info("VectorDBService disconnected")

    async def create_collection(self, collection_name: str, do_reset: bool = False):
        if do_reset:
            await self.delete_collection(collection_name)
        
        async with self.session_maker() as session:
            result = await session.execute(text(
                f"SELECT 1 FROM pg_tables WHERE tablename = :name"
            ), {"name": collection_name})
            exists = result.scalar_one_or_none()
            
            if not exists:
                await session.execute(text(f'''
                    CREATE TABLE {collection_name} (
                        id SERIAL PRIMARY KEY,
                        text TEXT NOT NULL,
                        vector vector({self.embedding_size}),
                        metadata jsonb DEFAULT '{{}}',
                        chunk_id TEXT,
                        project_id TEXT,
                        file_id TEXT,
                        created_at TIMESTAMP DEFAULT NOW()
                    )
                '''))
                await session.execute(text(f'''
                    CREATE INDEX IF NOT EXISTS {collection_name}_vector_idx 
                    ON {collection_name} 
                    USING vectors (vector vector_cosine_ops)
                '''))
                await session.commit()
                logger.info(f"Created collection: {collection_name}")
                return True
            return False

    async def delete_collection(self, collection_name: str):
        async with self.session_maker() as session:
            await session.execute(text(f"DROP TABLE IF EXISTS {collection_name}"))
            await session.commit()
            logger.info(f"Deleted collection: {collection_name}")

    async def insert_many(self, collection_name: str, chunks: List[Dict[str, Any]]) -> bool:
        try:
            async with self.session_maker() as session:
                for chunk in chunks:
                    text_content = chunk.get("content", "")
                    embedding = chunk.get("embedding")
                    metadata = chunk.get("metadata", {})
                    chunk_id = chunk.get("chunk_id", "")
                    project_id = chunk.get("project_id", "")
                    file_id = chunk.get("file_id", "")
                    
                    if embedding:
                        vector_str = "[" + ",".join([str(v) for v in embedding]) + "]"
                        metadata_json = json.dumps(metadata, ensure_ascii=False)
                        
                        await session.execute(text(f'''
                            INSERT INTO {collection_name} (text, vector, metadata, chunk_id, project_id, file_id)
                            VALUES (:text, :vector, :metadata, :chunk_id, :project_id, :file_id)
                        '''), {
                            "text": text_content,
                            "vector": vector_str,
                            "metadata": metadata_json,
                            "chunk_id": chunk_id,
                            "project_id": project_id,
                            "file_id": file_id
                        })
                
                await session.commit()
                logger.info(f"Inserted {len(chunks)} chunks into {collection_name}")
                return True
        except Exception as e:
            logger.error(f"Error inserting chunks: {e}")
            return False

    async def search_by_text(self, collection_name: str, query_text: str, limit: int = 5) -> List[Dict[str, Any]]:
        try:
            embedding_service = __import__('services.embedding_service', fromlist=['EmbeddingService']).EmbeddingService
            emb_service = embedding_service.get_instance()
            query_embedding = emb_service.embed_text(query_text)
            
            if not query_embedding:
                return []
            
            vector_str = "[" + ",".join([str(v) for v in query_embedding]) + "]"
            
            async with self.session_maker() as session:
                result = await session.execute(text(f'''
                    SELECT text, 1 - (vector <=> :query_vector) as score, metadata, chunk_id
                    FROM {collection_name}
                    ORDER BY vector <=> :query_vector
                    LIMIT :limit
                '''), {"query_vector": vector_str, "limit": limit})
                
                records = result.fetchall()
                return [
                    {
                        "text": row.text,
                        "score": row.score,
                        "metadata": json.loads(row.metadata) if row.metadata else {},
                        "chunk_id": row.chunk_id
                    }
                    for row in records
                ]
        except Exception as e:
            logger.error(f"Error searching: {e}")
            return []

    async def get_all_chunks(self, collection_name: str) -> List[Dict[str, Any]]:
        try:
            async with self.session_maker() as session:
                result = await session.execute(text(f'''
                    SELECT text, vector, metadata, chunk_id, project_id, file_id, created_at
                    FROM {collection_name}
                    ORDER BY id
                '''))
                
                records = result.fetchall()
                return [
                    {
                        "text": row.text,
                        "embedding": row.vector,
                        "metadata": json.loads(row.metadata) if row.metadata else {},
                        "chunk_id": row.chunk_id,
                        "project_id": row.project_id,
                        "file_id": row.file_id,
                        "created_at": row.created_at.isoformat() if row.created_at else None
                    }
                    for row in records
                ]
        except Exception as e:
            logger.error(f"Error getting chunks: {e}")
            return []