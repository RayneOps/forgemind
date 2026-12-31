"""Private bytes addressed only by database UUIDs."""
import os,hashlib
from pathlib import Path
from uuid import UUID

class LocalStore:
    def path(self,project,revision,artifact,ext):
        if ext not in ("step","stl","zip"):
            raise ValueError("Invalid format")
        root=Path(os.getenv("CORE_STORE",Path.home()/".forgemind"/"private")).resolve()
        folder=root/str(UUID(project))/str(UUID(revision))
        folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        path=folder/(str(UUID(artifact))+"."+ext)
        if path.resolve()!=path:
            raise ValueError("Unsafe key")
        return path

    def read(self,artifact):
        m=artifact.metadata_json
        data=self.path(artifact.project_id,m["revision"],artifact.id,m["format"]).read_bytes()
        if not data or hashlib.sha256(data).hexdigest()!=m["sha256"]:
            raise ValueError("Integrity failure")
        return data

store=LocalStore()
