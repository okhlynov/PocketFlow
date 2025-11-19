"""
Quick Start: Typed Generics in PocketFlow

A minimal example showing how to use typed generics with PocketFlow.
"""

from __future__ import annotations

from pocketflow import Flow, Node
from typing import Dict, Any
from dataclasses import dataclass

# Type alias for shared state
SharedData = Dict[str, Any]


# Step 1: Define your data types
@dataclass
class Task:
    name: str
    priority: int


@dataclass
class Result:
    task_name: str
    status: str
    output: str


# Step 2: Create typed nodes
class CreateTask(Node):
    """
    Create a task - shows how to type a node.

    Type signature (for type checkers):
    - PrepResult: None
    - ExecResult: Task
    - PostResult: str
    """

    def prep(self, shared: SharedData) -> None:
        # No prep needed
        return None

    def exec(self, p: None) -> Task:
        # Create a task
        return Task(
            name='Learn PocketFlow with Types',
            priority=10
        )

    def post(self, shared: SharedData, prep_res: None, exec_res: Task) -> str:
        # Store task and move to next node
        shared['task'] = exec_res
        print(f"Created task: {exec_res.name} (priority: {exec_res.priority})")
        return 'default'


class ProcessTask(Node):
    """
    Process a task - shows type flow between nodes.

    Type signature:
    - PrepResult: Task
    - ExecResult: Result
    - PostResult: str
    """

    def prep(self, shared: SharedData) -> Task:
        # Get task from previous node
        return shared['task']

    def exec(self, p: Task) -> Result:
        # Process the task
        return Result(
            task_name=p.name,
            status='completed',
            output=f"Processed {p.name} with priority {p.priority}"
        )

    def post(self, shared: SharedData, prep_res: Task, exec_res: Result) -> str:
        # Store result
        shared['result'] = exec_res
        print(f"Processed: {exec_res.output}")
        return 'done'


# Step 3: Compose flow
def create_flow() -> Flow:
    """Create a simple typed flow."""

    # Create nodes
    create = CreateTask()
    process = ProcessTask()

    # Connect with >> operator
    create >> process

    # Return flow
    return Flow(start=create)


# Step 4: Run with type safety
def main():
    # Create flow
    flow = create_flow()

    # Run flow
    shared: SharedData = {}
    result = flow.run(shared)

    # Access typed results - IDE knows the types!
    task: Task = shared['task']
    output: Result = shared['result']

    print(f"\nFinal result: {output.status}")
    print(f"Task: {task.name}")


if __name__ == '__main__':
    main()
