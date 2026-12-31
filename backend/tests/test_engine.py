import pytest
from flowvibe.engine import WorkflowEngine, validate_workflow
from flowvibe.models import Workflow, WorkflowNode, WorkflowEdge
from flowvibe.nodes import build_registry


def sample_workflow():
    return Workflow(
        id="test",
        nodes=[
            WorkflowNode(id="a", type="text.prompt", data={"prompt": "hello flowvibe"}),
            WorkflowNode(id="b", type="text.uppercase"),
            WorkflowNode(id="c", type="text.preview"),
        ],
        edges=[
            WorkflowEdge(id="e1", source="a", source_handle="text", target="b", target_handle="text"),
            WorkflowEdge(id="e2", source="b", source_handle="text", target="c", target_handle="text"),
        ],
    )


def test_valid_workflow():
    assert validate_workflow(sample_workflow(), build_registry()).valid


def test_cycle_is_rejected():
    workflow = sample_workflow()
    workflow.edges.append(WorkflowEdge(id="e3", source="c", source_handle="text", target="a", target_handle="unused"))
    result = validate_workflow(workflow, build_registry())
    assert not result.valid
    assert any(issue.code == "cycle_detected" for issue in result.issues)


@pytest.mark.asyncio
async def test_engine_executes_nodes():
    engine = WorkflowEngine(build_registry())
    events = [event async for event in engine.run(sample_workflow())]
    assert events[-1].status == "completed"
    final = next(event for event in events if event.node_id == "c" and event.status == "node_completed")
    assert final.outputs == {"text": "HELLO FLOWVIBE"}
