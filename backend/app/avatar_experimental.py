import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from typing import Deque, Dict, List, Optional

from fastapi import APIRouter, HTTPException

from .config import settings
from .models import (
    PortraitAvatarJob,
    PortraitAvatarJobCreateRequest,
    PortraitAvatarJobListResponse,
    PortraitAvatarProfile,
    PortraitAvatarProfileResponse,
    PortraitAvatarProfileUpdateRequest,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class PortraitAvatarJobStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._jobs: Dict[str, PortraitAvatarJob] = {}
        self._queue: Deque[str] = deque()
        self._profile = PortraitAvatarProfile()
        self._worker_stop = threading.Event()
        self._worker_thread: Optional[threading.Thread] = None

    def start_worker(self) -> None:
        if self._worker_thread and self._worker_thread.is_alive():
            return
        self._worker_stop.clear()
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker_thread.start()

    def stop_worker(self) -> None:
        self._worker_stop.set()
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=0.5)

    def get_profile(self) -> PortraitAvatarProfile:
        with self._lock:
            return self._profile.model_copy(deep=True)

    def update_profile(self, req: PortraitAvatarProfileUpdateRequest) -> PortraitAvatarProfile:
        with self._lock:
            updates = req.model_dump(exclude_unset=True)
            merged = self._profile.model_copy(update=updates)
            self._profile = merged
            return merged.model_copy(deep=True)

    def create_job(self, req: PortraitAvatarJobCreateRequest) -> PortraitAvatarJob:
        job_id = f"pj_{uuid.uuid4().hex[:12]}"
        now = _utc_now_iso()
        job = PortraitAvatarJob(
            id=job_id,
            status="queued",
            created_at=now,
            updated_at=now,
            source_image_url=req.source_image_url,
            prompt=req.prompt,
            style=req.style,
            metadata=req.metadata,
        )
        with self._lock:
            self._jobs[job_id] = job
            self._queue.append(job_id)
        return job

    def get_job(self, job_id: str) -> Optional[PortraitAvatarJob]:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.model_copy(deep=True) if job else None

    def list_jobs(self) -> List[PortraitAvatarJob]:
        with self._lock:
            jobs = list(self._jobs.values())
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        return [j.model_copy(deep=True) for j in jobs]

    def _worker_loop(self) -> None:
        while not self._worker_stop.is_set():
            job_id: Optional[str] = None
            with self._lock:
                if self._queue:
                    job_id = self._queue.popleft()

            if not job_id:
                time.sleep(0.2)
                continue

            self._mark_job(job_id, "processing")
            time.sleep(1.0)
            self._mark_job(job_id, "completed", output_url=f"/api/avatar/jobs/{job_id}/result")

    def _mark_job(self, job_id: str, status: str, output_url: Optional[str] = None) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            updates = {"status": status, "updated_at": _utc_now_iso()}
            if output_url:
                updates["output_url"] = output_url
            self._jobs[job_id] = job.model_copy(update=updates)


job_store = PortraitAvatarJobStore()

router = APIRouter(prefix="/api/avatar", tags=["avatar-experimental"])


def ensure_enabled() -> None:
    if not settings.EXPERIMENTAL_PORTRAIT_MVP_ENABLED:
        raise HTTPException(status_code=404, detail="Experimental portrait avatar MVP is disabled")


@router.get("/profile", response_model=PortraitAvatarProfileResponse)
def get_avatar_profile():
    ensure_enabled()
    profile = job_store.get_profile()
    return PortraitAvatarProfileResponse(enabled=True, profile=profile)


@router.put("/profile", response_model=PortraitAvatarProfileResponse)
def update_avatar_profile(req: PortraitAvatarProfileUpdateRequest):
    ensure_enabled()
    profile = job_store.update_profile(req)
    return PortraitAvatarProfileResponse(enabled=True, profile=profile)


@router.post("/jobs", response_model=PortraitAvatarJob)
def create_avatar_job(req: PortraitAvatarJobCreateRequest):
    ensure_enabled()
    return job_store.create_job(req)


@router.get("/jobs/{job_id}", response_model=PortraitAvatarJob)
def get_avatar_job(job_id: str):
    ensure_enabled()
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/jobs", response_model=PortraitAvatarJobListResponse)
def list_avatar_jobs():
    ensure_enabled()
    return PortraitAvatarJobListResponse(jobs=job_store.list_jobs())
