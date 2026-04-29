from fastapi import FastAPI, APIRouter, Depends, UploadFile, status
from fastapi.responses import JSONResponse
import os
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController, ProcessController
from .schema_validation.data import ProcessRequest
from helpers.chunk_store import ChunkStore
from services.embedding_service import EmbeddingService
from services.vector_db_service import VectorDBService
import aiofiles
from models import ResponseSignal
import logging

logger = logging.getLogger('uvicorn.error')

data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1", "data"],
)

vector_db = None

async def get_vector_db():
    global vector_db
    if vector_db is None:
        vector_db = VectorDBService.get_instance()
    return vector_db

@data_router.post("/upload/{project_id}")
async def upload_data(project_id: str, file: UploadFile,
                      app_settings: Settings = Depends(get_settings)):
        
    
    data_controller = DataController()

    is_valid, result_signal = data_controller.validate_uploaded_file(file=file)

    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": result_signal
            }
        )

    project_dir_path = ProjectController().get_project_path(project_id=project_id)
    file_path, file_id = data_controller.generate_unique_filepath(
        orig_file_name=file.filename,
        project_id=project_id
    )

    try:
        async with aiofiles.open(file_path, "wb") as f:
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
    except Exception as e:

        logger.error(f"Error while uploading file: {e}")

        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": ResponseSignal.FILE_UPLOAD_FAILED.value
            }
        )

    return JSONResponse(
            content={
                "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
                "file_id": file_id
            }
        )
    
@data_router.post("/process/{project_id}")
async def process_endpoint(project_id: str, process_request: ProcessRequest,
                           app_settings: Settings = Depends(get_settings)):

    file_id = process_request.file_id
    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size

    process_controller = ProcessController(project_id=project_id)

    file_content = process_controller.get_file_content(file_id=file_id)

    file_chunks = process_controller.process_file_content(
        file_content=file_content,
        file_id=file_id,
        chunk_size=chunk_size,
        overlap_size=overlap_size
    )

    if file_chunks is None or len(file_chunks) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": ResponseSignal.PROCESSING_FAILED.value
            }
        )

    chunk_data = [
        {
            "content": chunk.page_content,
            "metadata": dict(chunk.metadata) if chunk.metadata else {},
            "order": i,
            "project_id": project_id,
            "file_id": file_id
        }
        for i, chunk in enumerate(file_chunks)
    ]

    embedding_service = EmbeddingService.get_instance()
    chunks_with_embeddings = embedding_service.embed_chunks(chunk_data)

    chunk_store = ChunkStore(app_settings.store_chunks_path)
    chunk_ids = chunk_store.save_chunks(project_id, chunks_with_embeddings, file_id)

    try:
        vdb = await get_vector_db()
        await vdb.create_collection(project_id)
        await vdb.insert_many(project_id, chunks_with_embeddings)
    except Exception as e:
        logger.warning(f"PGVector storage skipped: {e}")

    return JSONResponse(
        content={
            "signal": ResponseSignal.FILE_PROCESS_SUCCESS.value,
            "chunk_count": len(chunk_ids),
            "chunk_ids": chunk_ids,
            "vector_db": "stored" if vector_db else "skipped"
        }
    )

@data_router.get("/chunks/{project_id}")
async def get_project_chunks(project_id: str,
                             app_settings: Settings = Depends(get_settings)):
    chunk_store = ChunkStore(app_settings.store_chunks_path)
    chunks = chunk_store.get_chunks_by_project(project_id)
    
    return JSONResponse(
        content={
            "project_id": project_id,
            "chunk_count": len(chunks),
            "chunks": chunks
        }
    )

@data_router.post("/search/{project_id}")
async def search_chunks(project_id: str, query: str, limit: int = 5):
    try:
        vdb = await get_vector_db()
        results = await vdb.search_by_text(project_id, query, limit)
        return JSONResponse(content={"results": results})
    except Exception as e:
        logger.error(f"Search error: {e}")
        return JSONResponse(content={"error": str(e)}, status_code=500)