from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict, Field

class ArtifactRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    artifact_id: str = Field(min_length=1, max_length=128)
    key: str = Field(min_length=1, max_length=512)
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    media_type: str = Field(min_length=1, max_length=128)
    byte_size: int = Field(ge=0)

class ExecutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    execution_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")
    job_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")
    domain: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,63}$")
    operation: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,63}$")
    contract_version: str = Field(min_length=1, max_length=64)
    source_observations: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    input_artifacts: list[ArtifactRef] = Field(default_factory=list, max_length=100)
    parameters: dict[str, Any] = Field(default_factory=dict)
    deadline_at: datetime
    correlation_id: str = Field(min_length=1, max_length=128)

class ExecutionState(str, Enum):
    ACCEPTED = "ACCEPTED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class ExecutionAccepted(BaseModel):
    execution_id: str
    state: ExecutionState
    correlation_id: str

class ProcessingError(BaseModel):
    code: str
    safe_message: str
    retryable: bool = False
    correlation_id: str

class ExecutionResult(BaseModel):
    execution_id: str
    job_id: str
    state: ExecutionState
    output_artifacts: list[ArtifactRef] = Field(default_factory=list)
    result: dict[str, Any] = Field(default_factory=dict)
    error: ProcessingError | None = None
    correlation_id: str
