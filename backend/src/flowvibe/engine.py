from __future__ import annotations

import asyncio
import hashlib
import json
from collections import defaultdict, deque
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any
from uuid import uuid4

from .models import RunEvent, ValidationIssue, ValidationResult, Workflow

NodeRunner = Callable[[dict[str, Any], dict[str, Any]], Awaitable[dict[str, Any]]]


class NodeRegistry:
    def __init__(self) -> None:
        self._runners: dict[str, NodeRunner] = {}

    def register(self, node_type: str, runner: NodeRunner) -> None:
        self._runners[node_type] = runner

    def get(self, node_type: str) -> NodeRunner | None:
        return self._runners.get(node_type)

    def types(self) -> list[str]:
        return sorted(self._runners)


def validate_workflow(workflow: Workflow, registry: NodeRegistry) -> ValidationResult:
    issues: list[ValidationIssue] = []
    nodes = {node.id: node for node in workflow.nodes}
    if len(nodes) != len(workflow.nodes):
        issues.append(ValidationIssue(code="duplicate_node_id", message="Node IDs must be unique."))

    outgoing: dict[str, list[str]] = defaultdict(list)
    indegree = {node_id: 0 for node_id in nodes}
    for node in workflow.nodes:
        if registry.get(node.type) is None:
            issues.append(ValidationIssue(code="unknown_node_type", message=f"Unknown node type: {node.type}", node_id=node.id))

    for edge in workflow.edges:
        source, target = nodes.get(edge.source), nodes.get(edge.target)
        if source is None or target is None:
            issues.append(ValidationIssue(code="missing_node", message="Edge references a missing node.", edge_id=edge.id))
            continue
        if edge.source_handle not in _ports(registry, source.type, "outputs"):
            issues.append(ValidationIssue(code="invalid_output", message=f"Unknown output '{edge.source_handle}'.", edge_id=edge.id))
        if edge.target_handle not in _ports(registry, target.type, "inputs"):
            issues.append(ValidationIssue(code="invalid_input", message=f"Unknown input '{edge.target_handle}'.", edge_id=edge.id))
        outgoing[source.id].append(target.id)
        indegree[target.id] += 1

    queue = deque(node_id for node_id, degree in indegree.items() if degree == 0)
    visited = 0
    while queue:
        current = queue.popleft()
        visited += 1
        for target in outgoing[current]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if visited != len(nodes):
        issues.append(ValidationIssue(code="cycle_detected", message="Workflow contains a cycle."))
    return ValidationResult(valid=not issues, issues=issues)


def _ports(registry: NodeRegistry, node_type: str, direction: str) -> set[str]:
    runner = registry.get(node_type)
    definitions = getattr(registry, "definitions", {})
    definition = definitions.get(node_type) if isinstance(definitions, dict) else None
    return {port.id for port in getattr(definition, direction, [])} if definition else set()


class WorkflowEngine:
    def __init__(self, registry: NodeRegistry) -> None:
        self.registry = registry
        self.cache: dict[str, dict[str, Any]] = {}

    async def run(self, workflow: Workflow) -> AsyncIterator[RunEvent]:
        validation = validate_workflow(workflow, self.registry)
        run_id = str(uuid4())
        if not validation.valid:
            yield RunEvent(run_id=run_id, status="failed", message="; ".join(i.message for i in validation.issues))
            return

        nodes = {node.id: node for node in workflow.nodes}
        incoming: dict[str, list[Any]] = defaultdict(list)
        indegree = {node_id: 0 for node_id in nodes}
        outgoing: dict[str, list[str]] = defaultdict(list)
        for edge in workflow.edges:
            incoming[edge.target].append(edge)
            outgoing[edge.source].append(edge.target)
            indegree[edge.target] += 1
        queue = deque(node_id for node_id, degree in indegree.items() if degree == 0)
        results: dict[str, dict[str, Any]] = {}
        yield RunEvent(run_id=run_id, status="started", message="Workflow execution started.")
        completed = 0

        while queue:
            node_id = queue.popleft()
            node = nodes[node_id]
            runner = self.registry.get(node.type)
            if runner is None:
                yield RunEvent(run_id=run_id, status="failed", node_id=node_id, message=f"No runner for {node.type}")
                return
            node_inputs = dict(node.data)
            for edge in incoming[node_id]:
                node_inputs[edge.target_handle] = results[edge.source].get(edge.source_handle)
            key = hashlib.sha256(json.dumps([node.type, node_inputs], sort_keys=True, default=str).encode()).hexdigest()
            yield RunEvent(run_id=run_id, status="node_started", node_id=node_id, progress=completed / max(len(nodes), 1))
            try:
                if key in self.cache:
                    output = self.cache[key]
                else:
                    output = await runner(node_inputs, {})
                    self.cache[key] = output
            except Exception as exc:
                yield RunEvent(run_id=run_id, status="failed", node_id=node_id, message=str(exc))
                return
            results[node_id] = output
            completed += 1
            yield RunEvent(run_id=run_id, status="node_completed", node_id=node_id, progress=completed / max(len(nodes), 1), outputs=output)
            for target in outgoing[node_id]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    queue.append(target)
        yield RunEvent(run_id=run_id, status="completed", progress=1, message="Workflow completed.")
