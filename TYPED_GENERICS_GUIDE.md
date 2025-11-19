# Typed Generics Guide for PocketFlow

## Table of Contents
1. [Introduction](#introduction)
2. [Understanding PocketFlow's Type System](#understanding-pocketflows-type-system)
3. [Creating Typed Nodes](#creating-typed-nodes)
4. [Composing Typed Flows](#composing-typed-flows)
5. [Advanced Patterns](#advanced-patterns)
6. [Type Checking and IDE Support](#type-checking-and-ide-support)
7. [Complete Examples](#complete-examples)

---

## Introduction

PocketFlow already has comprehensive generic type support through its `.pyi` stub file. This guide shows you how to leverage this typing to create type-safe, maintainable flows with full IDE autocomplete and type checking.

### Why Use Typed Generics?

✅ **Catch errors at development time** - Type checker finds issues before runtime
✅ **Better IDE support** - Autocomplete, inline docs, refactoring
✅ **Self-documenting code** - Types clarify data flow
✅ **Safer refactoring** - Compiler ensures compatibility

---

## Understanding PocketFlow's Type System

### Generic Type Variables

PocketFlow nodes are generic over three pipeline stages:

```python
from typing import Generic, TypeVar

_PrepResult = TypeVar('_PrepResult')    # Output of prep()
_ExecResult = TypeVar('_ExecResult')    # Output of exec()
_PostResult = TypeVar('_PostResult')    # Output of post()

class BaseNode(Generic[_PrepResult, _ExecResult, _PostResult]):
    def prep(self, shared: SharedData) -> _PrepResult: ...
    def exec(self, p: _PrepResult) -> _ExecResult: ...
    def post(self, o: _ExecResult, shared: SharedData) -> _PostResult: ...
```

### Type Hierarchy

```
BaseNode[PrepT, ExecT, PostT]
├── Node[PrepT, ExecT, PostT]
├── BatchNode[Optional[List[PrepT]], List[ExecT], PostT]
├── AsyncNode[PrepT, ExecT, PostT]
└── Flow[PrepT, Any, PostT]
```

### Type Aliases

```python
ParamValue = Union[str, int, float, bool, None, List[Any], Dict[str, Any]]
SharedData = Dict[str, Any]
Params = Dict[str, ParamValue]
```

---

## Creating Typed Nodes

### Basic Typed Node

```python
from pocketflow import Node, SharedData
from typing import Dict, Optional

class GenerateOutline(Node[None, Dict[str, list], str]):
    """
    Node that generates a document outline.

    Type parameters:
    - PrepResult: None (no preparation needed)
    - ExecResult: Dict[str, list] (outline structure)
    - PostResult: str (action for next node)
    """

    def prep(self, shared: SharedData) -> None:
        """No preparation needed."""
        return None

    def exec(self, p: None) -> Dict[str, list]:
        """Generate outline structure."""
        topic = self.params.get('topic', 'General')
        outline = {
            'title': f"Article about {topic}",
            'sections': ['Introduction', 'Main Content', 'Conclusion']
        }
        return outline

    def post(self, o: Dict[str, list], shared: SharedData) -> str:
        """Store outline and return action."""
        shared['outline'] = o
        return 'default'
```

### Typed Node with Complex Data

```python
from dataclasses import dataclass
from typing import List

@dataclass
class Article:
    title: str
    content: str
    word_count: int

@dataclass
class ArticleRequest:
    topic: str
    sections: List[str]

class WriteContent(Node[ArticleRequest, Article, str]):
    """Write article content based on outline."""

    def prep(self, shared: SharedData) -> ArticleRequest:
        """Extract outline from shared state."""
        outline = shared['outline']
        return ArticleRequest(
            topic=outline['title'],
            sections=outline['sections']
        )

    def exec(self, p: ArticleRequest) -> Article:
        """Generate article content."""
        content = f"# {p.topic}\n\n"
        for section in p.sections:
            content += f"## {section}\n\nContent for {section}...\n\n"

        return Article(
            title=p.topic,
            content=content,
            word_count=len(content.split())
        )

    def post(self, o: Article, shared: SharedData) -> str:
        """Store article and determine next action."""
        shared['article'] = o

        # Conditional routing based on word count
        if o.word_count < 100:
            return 'too_short'
        elif o.word_count > 1000:
            return 'too_long'
        else:
            return 'success'
```

### Typed Batch Node

```python
from pocketflow import BatchNode
from typing import List, Optional, Tuple

class ProcessChunks(BatchNode[
    Optional[List[Tuple[str, int]]],
    List[Dict[str, int]],
    str
]):
    """
    Process multiple data chunks in batch.

    Type parameters:
    - PrepResult: Optional[List[Tuple[str, int]]] (chunk data)
    - ExecResult: List[Dict[str, int]] (processed results per chunk)
    - PostResult: str (action)
    """

    def prep(self, shared: SharedData) -> Optional[List[Tuple[str, int]]]:
        """Prepare chunks to process."""
        data = shared.get('data', [])
        return [(item, idx) for idx, item in enumerate(data)]

    def exec(self, p: Tuple[str, int]) -> Dict[str, int]:
        """Process a single chunk."""
        item, idx = p
        return {
            'index': idx,
            'length': len(item),
            'word_count': len(item.split())
        }

    def post(self, o: List[Dict[str, int]], shared: SharedData) -> str:
        """Aggregate batch results."""
        shared['results'] = o
        total_words = sum(r['word_count'] for r in o)
        shared['total_words'] = total_words
        return 'default'
```

### Typed Async Node

```python
from pocketflow import AsyncNode
import asyncio

class FetchData(AsyncNode[str, Dict[str, any], str]):
    """Async node for fetching external data."""

    async def prep_async(self, shared: SharedData) -> str:
        """Get URL to fetch."""
        return self.params.get('url', 'https://api.example.com/data')

    async def exec_async(self, p: str) -> Dict[str, any]:
        """Fetch data asynchronously."""
        # Simulate async API call
        await asyncio.sleep(0.1)
        return {
            'url': p,
            'data': {'result': 'Sample data'},
            'status': 200
        }

    async def post_async(self, o: Dict[str, any], shared: SharedData) -> str:
        """Store result and route."""
        shared['api_response'] = o
        return 'success' if o['status'] == 200 else 'error'
```

---

## Composing Typed Flows

### Sequential Flow with Type Safety

```python
from pocketflow import Flow
from typing import Dict, List

# Define typed nodes
outline_node = GenerateOutline(params={'topic': 'AI'})
content_node = WriteContent()
publish_node = PublishArticle()

# Compose flow with >> operator
outline_node >> content_node >> publish_node

# Create flow (Flow[PrepT, Any, PostT])
article_flow: Flow[None, any, str] = Flow(start_node=outline_node)

# Run flow
shared: SharedData = {}
result = article_flow.run(shared)

# Access typed results
article: Article = shared['article']  # Type checker knows this is Article
print(f"Published: {article.title}")
```

### Conditional Flow with Type Checking

```python
from pocketflow import Node

class ValidateArticle(Node[Article, bool, str]):
    """Validate article meets requirements."""

    def prep(self, shared: SharedData) -> Article:
        return shared['article']

    def exec(self, p: Article) -> bool:
        return 100 <= p.word_count <= 1000

    def post(self, o: bool, shared: SharedData) -> str:
        return 'valid' if o else 'invalid'

# Set up conditional routing
validator = ValidateArticle()
revise_node = ReviseArticle()
publish_node = PublishArticle()

write_node >> validator
validator - 'valid' >> publish_node
validator - 'invalid' >> revise_node
revise_node >> validator  # Loop back for re-validation

# Create flow
flow = Flow(start_node=write_node)
```

### Type-Safe Data Transformations

```python
from typing import TypedDict

class OutlineData(TypedDict):
    title: str
    sections: List[str]
    keywords: List[str]

class ContentData(TypedDict):
    article: str
    metadata: Dict[str, str]

class TransformNode(Node[OutlineData, ContentData, str]):
    """Transform outline to content with type safety."""

    def prep(self, shared: SharedData) -> OutlineData:
        """Extract typed outline."""
        return OutlineData(
            title=shared['outline']['title'],
            sections=shared['outline']['sections'],
            keywords=shared.get('keywords', [])
        )

    def exec(self, p: OutlineData) -> ContentData:
        """Type-safe transformation."""
        content = f"# {p['title']}\n"
        content += f"Keywords: {', '.join(p['keywords'])}\n\n"

        for section in p['sections']:
            content += f"## {section}\n\n"

        return ContentData(
            article=content,
            metadata={
                'section_count': str(len(p['sections'])),
                'keyword_count': str(len(p['keywords']))
            }
        )

    def post(self, o: ContentData, shared: SharedData) -> str:
        shared['content'] = o
        return 'default'
```

---

## Advanced Patterns

### Pattern 1: Type-Safe State Management

```python
from typing import TypedDict, Literal
from enum import Enum

class FlowState(TypedDict):
    """Typed shared state structure."""
    outline: OutlineData
    article: Article
    validation_status: Literal['pending', 'valid', 'invalid']
    retry_count: int

class StateAwareNode(Node[FlowState, FlowState, str]):
    """Node that works with typed state."""

    def prep(self, shared: SharedData) -> FlowState:
        """Convert shared dict to typed state."""
        return FlowState(
            outline=shared.get('outline', {}),
            article=shared.get('article'),
            validation_status=shared.get('validation_status', 'pending'),
            retry_count=shared.get('retry_count', 0)
        )

    def exec(self, p: FlowState) -> FlowState:
        """Process with type safety."""
        p['retry_count'] += 1
        # Type checker ensures we only use valid keys
        return p

    def post(self, o: FlowState, shared: SharedData) -> str:
        """Update shared state."""
        shared.update(o)
        return 'default' if o['retry_count'] < 3 else 'max_retries'
```

### Pattern 2: Generic Node Factory

```python
from typing import Callable, Type

def create_transform_node(
    input_type: Type[_PrepResult],
    output_type: Type[_ExecResult],
    transform_fn: Callable[[_PrepResult], _ExecResult],
    extract_fn: Callable[[SharedData], _PrepResult],
    store_key: str
) -> Node[_PrepResult, _ExecResult, str]:
    """Factory for creating typed transformation nodes."""

    class TransformNode(Node[_PrepResult, _ExecResult, str]):
        def prep(self, shared: SharedData) -> _PrepResult:
            return extract_fn(shared)

        def exec(self, p: _PrepResult) -> _ExecResult:
            return transform_fn(p)

        def post(self, o: _ExecResult, shared: SharedData) -> str:
            shared[store_key] = o
            return 'default'

    return TransformNode()

# Usage
def outline_to_sections(outline: OutlineData) -> List[str]:
    return outline['sections']

section_node = create_transform_node(
    input_type=OutlineData,
    output_type=List[str],
    transform_fn=outline_to_sections,
    extract_fn=lambda s: s['outline'],
    store_key='sections'
)
```

### Pattern 3: Typed Pipeline Composition

```python
from typing import Generic, Protocol

class Processor(Protocol[_PrepResult, _ExecResult]):
    """Protocol for processors."""
    def process(self, data: _PrepResult) -> _ExecResult: ...

class Pipeline(Node[_PrepResult, _ExecResult, str], Generic[_PrepResult, _ExecResult]):
    """Composable typed pipeline."""

    def __init__(
        self,
        processors: List[Processor],
        extract_key: str,
        store_key: str
    ):
        super().__init__()
        self.processors = processors
        self.extract_key = extract_key
        self.store_key = store_key

    def prep(self, shared: SharedData) -> _PrepResult:
        return shared[self.extract_key]

    def exec(self, p: _PrepResult) -> _ExecResult:
        result = p
        for processor in self.processors:
            result = processor.process(result)
        return result

    def post(self, o: _ExecResult, shared: SharedData) -> str:
        shared[self.store_key] = o
        return 'default'
```

### Pattern 4: Type-Safe Batch Processing

```python
from typing import Iterator

class TypedBatchNode(BatchNode[
    Optional[List[_PrepResult]],
    List[_ExecResult],
    str
], Generic[_PrepResult, _ExecResult]):
    """Generic typed batch processor."""

    def __init__(
        self,
        batch_size: int = 10,
        source_key: str = 'items',
        result_key: str = 'results'
    ):
        super().__init__()
        self.batch_size = batch_size
        self.source_key = source_key
        self.result_key = result_key

    def prep(self, shared: SharedData) -> Optional[List[_PrepResult]]:
        """Get items to process."""
        items = shared.get(self.source_key, [])
        return items if items else None

    def exec(self, p: _PrepResult) -> _ExecResult:
        """Override in subclass with specific processing."""
        raise NotImplementedError

    def post(self, o: List[_ExecResult], shared: SharedData) -> str:
        """Store batch results."""
        shared[self.result_key] = o
        return 'default'

# Concrete implementation
class ProcessDocuments(TypedBatchNode[str, Dict[str, int]]):
    """Process document strings into statistics."""

    def exec(self, p: str) -> Dict[str, int]:
        """Process single document."""
        return {
            'length': len(p),
            'words': len(p.split()),
            'lines': len(p.split('\n'))
        }
```

---

## Type Checking and IDE Support

### Setting Up Type Checking

**Install mypy:**
```bash
pip install mypy
```

**Create `mypy.ini`:**
```ini
[mypy]
python_version = 3.8
warn_return_any = True
warn_unused_configs = True
disallow_untyped_defs = True
disallow_any_generics = False
no_implicit_optional = True
strict_optional = True
```

**Run type checker:**
```bash
mypy your_flow.py
```

### IDE Configuration

**VS Code** - Install Python extension:
- Automatic type checking
- Autocomplete based on type hints
- Inline type errors

**PyCharm** - Built-in type checking:
- Right-click → "Type Check"
- Automatic inference
- Refactoring support

### Type Hints for Better IDE Support

```python
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pocketflow import Flow, Node, SharedData

# Explicit type annotations help IDE
def create_article_flow() -> Flow[None, any, str]:
    """Create article generation flow with type hints."""
    outline_node: Node[None, Dict[str, list], str] = GenerateOutline()
    content_node: Node[ArticleRequest, Article, str] = WriteContent()

    outline_node >> content_node

    flow: Flow[None, any, str] = Flow(start_node=outline_node)
    return flow

# Type-safe execution
shared: SharedData = {}
result: str = create_article_flow().run(shared)

# IDE knows types
article: Article = shared['article']  # Autocomplete works!
```

---

## Complete Examples

### Example 1: Type-Safe RAG Pipeline

```python
from pocketflow import Flow, Node, BatchNode, SharedData
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass

@dataclass
class Query:
    text: str
    top_k: int = 5

@dataclass
class Document:
    id: str
    content: str
    score: float

@dataclass
class RAGResponse:
    answer: str
    sources: List[Document]
    confidence: float

class RetrieveDocuments(Node[Query, List[Document], str]):
    """Retrieve relevant documents."""

    def prep(self, shared: SharedData) -> Query:
        return Query(
            text=shared['query'],
            top_k=self.params.get('top_k', 5)
        )

    def exec(self, p: Query) -> List[Document]:
        # Simulate retrieval
        return [
            Document(id=f"doc_{i}", content=f"Content for {p.text}", score=0.9 - i*0.1)
            for i in range(p.top_k)
        ]

    def post(self, o: List[Document], shared: SharedData) -> str:
        shared['documents'] = o
        return 'retrieved'

class GenerateAnswer(Node[Tuple[Query, List[Document]], RAGResponse, str]):
    """Generate answer from retrieved documents."""

    def prep(self, shared: SharedData) -> Tuple[Query, List[Document]]:
        return (
            Query(text=shared['query']),
            shared['documents']
        )

    def exec(self, p: Tuple[Query, List[Document]]) -> RAGResponse:
        query, docs = p

        # Generate answer using docs
        answer = f"Based on {len(docs)} documents: Answer to '{query.text}'"
        confidence = sum(d.score for d in docs) / len(docs)

        return RAGResponse(
            answer=answer,
            sources=docs[:3],
            confidence=confidence
        )

    def post(self, o: RAGResponse, shared: SharedData) -> str:
        shared['response'] = o

        if o.confidence > 0.7:
            return 'confident'
        else:
            return 'uncertain'

class RefineAnswer(Node[RAGResponse, RAGResponse, str]):
    """Refine uncertain answers."""

    def prep(self, shared: SharedData) -> RAGResponse:
        return shared['response']

    def exec(self, p: RAGResponse) -> RAGResponse:
        # Refine answer
        p.answer = f"[Refined] {p.answer}"
        p.confidence = min(p.confidence + 0.2, 1.0)
        return p

    def post(self, o: RAGResponse, shared: SharedData) -> str:
        shared['response'] = o
        return 'done'

# Compose RAG flow
retriever = RetrieveDocuments()
generator = GenerateAnswer()
refiner = RefineAnswer()

retriever >> generator
generator - 'confident' >> refiner  # Direct path
generator - 'uncertain' >> refiner  # Refinement path
# (Both paths lead to refiner for simplicity)

rag_flow: Flow[None, any, str] = Flow(start_node=retriever)

# Execute with type safety
shared: SharedData = {'query': 'What is PocketFlow?'}
result: str = rag_flow.run(shared)

# Access typed results
response: RAGResponse = shared['response']
print(f"Answer: {response.answer}")
print(f"Confidence: {response.confidence}")
print(f"Sources: {len(response.sources)}")
```

### Example 2: Type-Safe Multi-Agent Workflow

```python
from typing import Literal, List
from enum import Enum

class AgentRole(str, Enum):
    PLANNER = "planner"
    RESEARCHER = "researcher"
    WRITER = "writer"
    REVIEWER = "reviewer"

@dataclass
class Task:
    description: str
    assigned_to: AgentRole
    status: Literal['pending', 'in_progress', 'completed']
    result: Optional[str] = None

@dataclass
class WorkflowState:
    tasks: List[Task]
    current_task_idx: int
    final_output: Optional[str] = None

class CreatePlan(Node[str, List[Task], str]):
    """Planner agent creates task list."""

    def prep(self, shared: SharedData) -> str:
        return shared['objective']

    def exec(self, p: str) -> List[Task]:
        return [
            Task(description=f"Research: {p}", assigned_to=AgentRole.RESEARCHER, status='pending'),
            Task(description=f"Write: {p}", assigned_to=AgentRole.WRITER, status='pending'),
            Task(description=f"Review: {p}", assigned_to=AgentRole.REVIEWER, status='pending'),
        ]

    def post(self, o: List[Task], shared: SharedData) -> str:
        shared['workflow'] = WorkflowState(tasks=o, current_task_idx=0)
        return 'planned'

class ExecuteTask(Node[Task, Task, str]):
    """Execute a single task."""

    def prep(self, shared: SharedData) -> Task:
        workflow: WorkflowState = shared['workflow']
        task = workflow.tasks[workflow.current_task_idx]
        task.status = 'in_progress'
        return task

    def exec(self, p: Task) -> Task:
        # Simulate task execution
        p.result = f"Completed: {p.description} by {p.assigned_to.value}"
        p.status = 'completed'
        return p

    def post(self, o: Task, shared: SharedData) -> str:
        workflow: WorkflowState = shared['workflow']
        workflow.tasks[workflow.current_task_idx] = o
        workflow.current_task_idx += 1

        # Check if more tasks
        if workflow.current_task_idx < len(workflow.tasks):
            return 'next_task'
        else:
            return 'all_done'

class Finalize(Node[WorkflowState, str, str]):
    """Combine all task results."""

    def prep(self, shared: SharedData) -> WorkflowState:
        return shared['workflow']

    def exec(self, p: WorkflowState) -> str:
        results = [t.result for t in p.tasks if t.result]
        return "\n".join(results)

    def post(self, o: str, shared: SharedData) -> str:
        shared['final_output'] = o
        return 'complete'

# Build workflow
planner = CreatePlan()
executor = ExecuteTask()
finalizer = Finalize()

planner >> executor
executor - 'next_task' >> executor  # Loop
executor - 'all_done' >> finalizer

workflow: Flow[None, any, str] = Flow(start_node=planner)

# Execute
shared: SharedData = {'objective': 'Write article about AI'}
workflow.run(shared)

# Type-safe access
final: str = shared['final_output']
state: WorkflowState = shared['workflow']
print(f"Completed {len(state.tasks)} tasks")
print(final)
```

### Example 3: Async Typed Pipeline

```python
from pocketflow import AsyncFlow, AsyncNode, AsyncBatchNode
import asyncio

@dataclass
class APIRequest:
    endpoint: str
    params: Dict[str, str]

@dataclass
class APIResponse:
    data: Dict[str, any]
    status: int
    latency: float

class FetchAPI(AsyncNode[APIRequest, APIResponse, str]):
    """Async API fetcher."""

    async def prep_async(self, shared: SharedData) -> APIRequest:
        return APIRequest(
            endpoint=self.params.get('endpoint', '/api/data'),
            params=shared.get('query_params', {})
        )

    async def exec_async(self, p: APIRequest) -> APIResponse:
        start = asyncio.get_event_loop().time()

        # Simulate async API call
        await asyncio.sleep(0.1)

        latency = asyncio.get_event_loop().time() - start

        return APIResponse(
            data={'result': f'Data from {p.endpoint}'},
            status=200,
            latency=latency
        )

    async def post_async(self, o: APIResponse, shared: SharedData) -> str:
        shared['api_response'] = o
        return 'success' if o.status == 200 else 'error'

class ProcessResponse(AsyncNode[APIResponse, Dict[str, any], str]):
    """Process API response."""

    async def prep_async(self, shared: SharedData) -> APIResponse:
        return shared['api_response']

    async def exec_async(self, p: APIResponse) -> Dict[str, any]:
        # Process data
        processed = {
            'data': p.data,
            'metadata': {
                'latency_ms': p.latency * 1000,
                'status': p.status
            }
        }
        return processed

    async def post_async(self, o: Dict[str, any], shared: SharedData) -> str:
        shared['processed_data'] = o
        return 'done'

# Compose async flow
fetcher = FetchAPI()
processor = ProcessResponse()

fetcher >> processor

async_flow: AsyncFlow[None, any, str] = AsyncFlow(start_node=fetcher)

# Run async
async def main():
    shared: SharedData = {}
    result = await async_flow.run_async(shared)

    # Type-safe access
    response: APIResponse = shared['api_response']
    processed: Dict[str, any] = shared['processed_data']

    print(f"Latency: {response.latency}s")
    print(f"Processed: {processed}")

asyncio.run(main())
```

---

## Best Practices

### 1. Use Dataclasses for Complex Types
```python
from dataclasses import dataclass

@dataclass
class MyData:
    field1: str
    field2: int

# Better than: Dict[str, Union[str, int]]
```

### 2. Define Type Aliases
```python
from typing import TypeAlias

DocumentList: TypeAlias = List[Document]
QueryResult: TypeAlias = Tuple[Query, DocumentList]
```

### 3. Use TypedDict for Shared State
```python
from typing import TypedDict

class MySharedState(TypedDict):
    articles: List[Article]
    count: int
    status: Literal['ready', 'processing', 'done']
```

### 4. Leverage Protocol for Interfaces
```python
from typing import Protocol

class Processable(Protocol):
    def process(self) -> str: ...
```

### 5. Add Docstrings with Type Info
```python
class MyNode(Node[Input, Output, str]):
    """
    Process data with validation.

    Type parameters:
        Input: The input data structure
        Output: The processed output structure

    Example:
        >>> node = MyNode()
        >>> result = node.run(shared)
    """
```

---

## Summary

PocketFlow provides powerful generic type support that enables:

✅ **Type-safe node composition** - Catch errors early
✅ **IDE autocomplete** - Better developer experience
✅ **Self-documenting code** - Types clarify intent
✅ **Refactoring confidence** - Type checker ensures compatibility

Key patterns:
- Define nodes with `Node[PrepT, ExecT, PostT]`
- Use dataclasses for complex types
- Leverage TypedDict for shared state
- Compose flows with type-safe operators (`>>`, `-`)
- Enable mypy for type checking

Start simple, add types incrementally, and enjoy the benefits of type safety in your PocketFlow applications!
