import json
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

class ChunkStore:
    def __init__(self, store_path: Path):
        self.store_path = store_path
        self.store_path.mkdir(parents=True, exist_ok=True)

    def _get_project_index_path(self, project_id: str) -> Path:
        return self.store_path / f"{project_id}_index.json"

    def save_chunks(self, project_id: str, chunks: List[Dict[str, Any]], file_id: str) -> List[str]:
        chunk_ids = []
        for chunk in chunks:
            chunk_id = str(uuid.uuid4())
            chunk_data = {
                "chunk_id": chunk_id,
                "project_id": project_id,
                "file_id": file_id,
                "content": chunk.get("content", ""),
                "metadata": chunk.get("metadata", {}),
                "order": chunk.get("order", 0),
                "embedding": chunk.get("embedding"),
                "created_at": datetime.utcnow().isoformat()
            }
            
            chunk_file = self.store_path / f"{chunk_id}.json"
            with open(chunk_file, "w", encoding="utf-8") as f:
                json.dump(chunk_data, f, ensure_ascii=False, indent=2)
            
            chunk_ids.append(chunk_id)
        
        self._update_index(project_id, chunk_ids, file_id)
        return chunk_ids

    def _update_index(self, project_id: str, chunk_ids: List[str], file_id: str):
        index_path = self._get_project_index_path(project_id)
        if index_path.exists():
            with open(index_path, "r", encoding="utf-8") as f:
                index_data = json.load(f)
        else:
            index_data = {"project_id": project_id, "files": {}}
        
        if file_id not in index_data["files"]:
            index_data["files"][file_id] = {"chunks": []}
        
        index_data["files"][file_id]["chunks"].extend(chunk_ids)
        
        with open(index_path, "w", encoding="utf-8") as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)

    def get_chunks_by_project(self, project_id: str) -> List[Dict[str, Any]]:
        chunks = []
        index_path = self._get_project_index_path(project_id)
        if not index_path.exists():
            return chunks
        
        with open(index_path, "r", encoding="utf-8") as f:
            index_data = json.load(f)
        
        for file_id, file_data in index_data.get("files", {}).items():
            for chunk_id in file_data.get("chunks", []):
                chunk_file = self.store_path / f"{chunk_id}.json"
                if chunk_file.exists():
                    with open(chunk_file, "r", encoding="utf-8") as f:
                        chunks.append(json.load(f))
        
        return chunks

    def get_chunk(self, chunk_id: str) -> Optional[Dict[str, Any]]:
        chunk_file = self.store_path / f"{chunk_id}.json"
        if not chunk_file.exists():
            return None
        with open(chunk_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def delete_chunks_by_file(self, project_id: str, file_id: str) -> bool:
        index_path = self._get_project_index_path(project_id)
        if not index_path.exists():
            return False
        
        with open(index_path, "r", encoding="utf-8") as f:
            index_data = json.load(f)
        
        if file_id not in index_data.get("files", {}):
            return False
        
        chunk_ids = index_data["files"][file_id].get("chunks", [])
        for chunk_id in chunk_ids:
            chunk_file = self.store_path / f"{chunk_id}.json"
            if chunk_file.exists():
                chunk_file.unlink()
        
        del index_data["files"][file_id]
        
        with open(index_path, "w", encoding="utf-8") as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)
        
        return True
