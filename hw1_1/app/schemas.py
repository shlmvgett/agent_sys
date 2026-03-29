from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Finding(BaseModel):
    rule_id: str
    severity: str
    line_number: int | None = None
    matched_text: str = Field(..., max_length=500)
    context: str | None = Field(None, max_length=2000)


class DiffScanRequest(BaseModel):
    diff: str = Field(..., min_length=1, description="Unified diff or patch text")
    repository_id: str | None = Field(None, max_length=512)
    commit_sha: str | None = Field(None, max_length=128)
    persist: bool | None = Field(
        None,
        description="Override default persistence (server config if null)",
    )


class DiffScanResponse(BaseModel):
    passed: bool
    findings: list[Finding]
    scan_id: int | None = None


class ScanRecordOut(BaseModel):
    id: int
    created_at: datetime
    diff_hash: str
    passed: bool
    findings: list[dict[str, Any]]
    repository_hint: str | None
    commit_hint: str | None

    model_config = {"from_attributes": True}


class HealthResponse(BaseModel):
    status: str
    database: str
