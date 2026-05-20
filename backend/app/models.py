from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []
    retrieval_mode: Optional[str] = None

class ChatResponse(BaseModel):
    reply: str
    citations: List[str] = []

class IngestResponse(BaseModel):
    ingested_files: List[str]
    chunks: int


class VectorStoreExportRequest(BaseModel):
    vector_store_id: Optional[str] = None
    output_dir: Optional[str] = None


class VectorStoreExportResponse(BaseModel):
    ok: bool
    vector_store_id: str
    output_dir: str
    file_count: int
    files: List[str] = []

class TTSRequest(BaseModel):
    text: str
    voice_id: Optional[str] = None

class ActionRequest(BaseModel):
    action: str
    payload: Dict[str, Any] = {}

class ActionResponse(BaseModel):
    ok: bool
    result: Optional[Any] = None
    error: Optional[str] = None


class PortraitAvatarProfile(BaseModel):
    style_preset: str = "cinematic"
    render_quality: Literal["draft", "standard", "high"] = "standard"
    keep_background: bool = False


class PortraitAvatarProfileUpdateRequest(BaseModel):
    style_preset: Optional[str] = None
    render_quality: Optional[Literal["draft", "standard", "high"]] = None
    keep_background: Optional[bool] = None


class PortraitAvatarProfileResponse(BaseModel):
    enabled: bool
    profile: PortraitAvatarProfile


class PortraitAvatarJobCreateRequest(BaseModel):
    source_image_url: str
    prompt: Optional[str] = None
    style: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PortraitAvatarJob(BaseModel):
    id: str
    status: Literal["queued", "processing", "completed", "failed"]
    created_at: str
    updated_at: str
    source_image_url: str
    prompt: Optional[str] = None
    style: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    output_url: Optional[str] = None
    error: Optional[str] = None


class PortraitAvatarJobListResponse(BaseModel):
    jobs: List[PortraitAvatarJob] = Field(default_factory=list)
