from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class Port(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    label: str
    data_type: str = "any"


class NodeDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: str
    label: str
    category: str
    inputs: list[Port] = Field(default_factory=list)
    outputs: list[Port] = Field(default_factory=list)


class WorkflowNode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    type: str
    position: dict[str, float] = Field(default_factory=lambda: {"x": 0, "y": 0})
    data: dict[str, Any] = Field(default_factory=dict)


class WorkflowEdge(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    source: str
    source_handle: str
    target: str
    target_handle: str


class Workflow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = "untitled"
    name: str = "Untitled workflow"
    version: Literal[1] = 1
    nodes: list[WorkflowNode] = Field(default_factory=list)
    edges: list[WorkflowEdge] = Field(default_factory=list)


class ValidationIssue(BaseModel):
    code: str
    message: str
    node_id: str | None = None
    edge_id: str | None = None


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue]


class RunRequest(BaseModel):
    workflow: Workflow
    inputs: dict[str, Any] = Field(default_factory=dict)


class RunEvent(BaseModel):
    run_id: str
    status: Literal["started", "node_started", "node_completed", "completed", "failed"]
    node_id: str | None = None
    progress: float = 0
    message: str = ""
    outputs: dict[str, Any] | None = None
