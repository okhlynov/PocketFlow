"""
Typed Generics Example for PocketFlow

This example demonstrates how to use typed generics to build type-safe flows.
Run with: PYTHONPATH=/home/user/PocketFlow python examples/typed_flow_example.py
"""

from __future__ import annotations

from pocketflow import Flow, Node, BatchNode
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

# Type alias for shared state
SharedData = Dict[str, Any]


# ============================================================================
# Step 1: Define typed data structures
# ============================================================================

@dataclass
class Article:
    """Article data structure."""
    title: str
    content: str
    word_count: int
    tags: List[str]


@dataclass
class OutlineData:
    """Document outline structure."""
    topic: str
    sections: List[str]
    target_words: int


@dataclass
class ValidationResult:
    """Validation result structure."""
    is_valid: bool
    issues: List[str]
    score: float


# ============================================================================
# Step 2: Create typed nodes
# ============================================================================

class GenerateOutline(Node):
    """
    Generate article outline.

    Type signature (for static type checking):
    - PrepResult: None (no preparation needed)
    - ExecResult: OutlineData (generated outline)
    - PostResult: str (action for next node)
    """

    def prep(self, shared: SharedData) -> None:
        """No preparation needed."""
        return None

    def exec(self, p: None) -> OutlineData:
        """Generate outline based on topic."""
        topic = 'Artificial Intelligence'

        outline = OutlineData(
            topic=topic,
            sections=[
                'Introduction',
                f'What is {topic}?',
                f'Benefits of {topic}',
                f'Future of {topic}',
                'Conclusion'
            ],
            target_words=500
        )

        return outline

    def post(self, shared: SharedData, prep_res: None, exec_res: OutlineData) -> str:
        """Store outline in shared state."""
        shared['outline'] = exec_res
        print(f"✓ Generated outline for: {exec_res.topic}")
        print(f"  Sections: {len(exec_res.sections)}")
        return 'default'


class WriteContent(Node):
    """
    Write article content based on outline.

    Type signature:
    - PrepResult: OutlineData (input outline)
    - ExecResult: Article (generated article)
    - PostResult: str (routing action)
    """

    def prep(self, shared: SharedData) -> OutlineData:
        """Extract outline from shared state."""
        return shared['outline']

    def exec(self, p: OutlineData) -> Article:
        """Generate article content."""
        content = f"# {p.topic}\n\n"

        for section in p.sections:
            content += f"## {section}\n\n"
            # Simulate content generation
            content += f"This section covers {section.lower()}. "
            content += "Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
            content += "Sed do eiusmod tempor incididunt ut labore.\n\n"

        words = content.split()
        tags = [p.topic.lower(), 'article', 'generated']

        return Article(
            title=p.topic,
            content=content,
            word_count=len(words),
            tags=tags
        )

    def post(self, shared: SharedData, prep_res: OutlineData, exec_res: Article) -> str:
        """Store article and route based on word count."""
        shared['article'] = exec_res
        print(f"✓ Generated article: {exec_res.title}")
        print(f"  Word count: {exec_res.word_count}")

        # Conditional routing
        if exec_res.word_count < 100:
            return 'too_short'
        elif exec_res.word_count > 1000:
            return 'too_long'
        else:
            return 'needs_validation'


class ValidateArticle(Node):
    """
    Validate article quality.

    Type signature:
    - PrepResult: Article (article to validate)
    - ExecResult: ValidationResult (validation outcome)
    - PostResult: str (routing action)
    """

    def prep(self, shared: SharedData) -> Article:
        """Get article from shared state."""
        return shared['article']

    def exec(self, p: Article) -> ValidationResult:
        """Validate article."""
        issues: List[str] = []
        score = 100.0

        # Check title
        if len(p.title) < 5:
            issues.append("Title too short")
            score -= 20

        # Check content
        if p.word_count < 200:
            issues.append("Content too short")
            score -= 30

        # Check tags
        if len(p.tags) < 2:
            issues.append("Need more tags")
            score -= 10

        is_valid = len(issues) == 0

        return ValidationResult(
            is_valid=is_valid,
            issues=issues,
            score=score
        )

    def post(self, shared: SharedData, prep_res: Article, exec_res: ValidationResult) -> str:
        """Store validation result and route."""
        shared['validation'] = exec_res
        print(f"✓ Validation complete")
        print(f"  Score: {exec_res.score}/100")

        if exec_res.is_valid:
            print(f"  Status: PASSED")
            return 'valid'
        else:
            print(f"  Issues: {', '.join(exec_res.issues)}")
            return 'invalid'


class PublishArticle(Node):
    """
    Publish validated article.

    Type signature:
    - PrepResult: Tuple[Article, ValidationResult]
    - ExecResult: Dict[str, str] (publication result)
    - PostResult: str (completion action)
    """

    def prep(self, shared: SharedData) -> Tuple[Article, ValidationResult]:
        """Get article and validation from shared state."""
        return (shared['article'], shared['validation'])

    def exec(self, p: Tuple[Article, ValidationResult]) -> Dict[str, str]:
        """Publish article."""
        article, validation = p

        return {
            'article_id': f"article_{hash(article.title) % 10000}",
            'status': 'published',
            'url': f"https://example.com/articles/{article.title.lower().replace(' ', '-')}",
            'quality_score': str(validation.score)
        }

    def post(
        self,
        shared: SharedData,
        prep_res: Tuple[Article, ValidationResult],
        exec_res: Dict[str, str]
    ) -> str:
        """Store publication result."""
        shared['publication'] = exec_res
        print(f"✓ Published article")
        print(f"  ID: {exec_res['article_id']}")
        print(f"  URL: {exec_res['url']}")
        return 'complete'


class RejectArticle(Node):
    """
    Handle rejected articles.

    Type signature:
    - PrepResult: ValidationResult
    - ExecResult: str (rejection message)
    - PostResult: str (completion action)
    """

    def prep(self, shared: SharedData) -> ValidationResult:
        """Get validation result."""
        return shared['validation']

    def exec(self, p: ValidationResult) -> str:
        """Create rejection message."""
        return f"Article rejected. Issues: {', '.join(p.issues)}. Score: {p.score}/100"

    def post(self, shared: SharedData, prep_res: ValidationResult, exec_res: str) -> str:
        """Store rejection message."""
        shared['rejection_message'] = exec_res
        print(f"✗ Article rejected")
        print(f"  {exec_res}")
        return 'rejected'


# ============================================================================
# Step 3: Batch processing example
# ============================================================================

class ProcessTags(BatchNode):
    """
    Process article tags in batch.

    Type signature:
    - PrepResult: Optional[List[str]] (tags to process)
    - ExecResult: List[Dict[str, str]] (processed tags)
    - PostResult: str (action)
    """

    def prep(self, shared: SharedData) -> Optional[List[str]]:
        """Get tags from article."""
        article: Article = shared.get('article')
        return article.tags if article else None

    def exec(self, p: str) -> Dict[str, str]:
        """Process a single tag."""
        return {
            'tag': p,
            'normalized': p.lower().strip(),
            'category': 'general'
        }

    def post(
        self,
        shared: SharedData,
        prep_res: Optional[List[str]],
        exec_res: List[Dict[str, str]]
    ) -> str:
        """Store processed tags."""
        shared['processed_tags'] = exec_res
        print(f"✓ Processed {len(exec_res)} tags")
        return 'default'


# ============================================================================
# Step 4: Compose and execute flow
# ============================================================================

def create_article_flow() -> Flow:
    """
    Create a typed article generation flow.

    Flow structure:
    1. Generate outline
    2. Write content
    3. Validate article
    4. Publish (if valid) or Reject (if invalid)
    """

    # Create nodes
    outline_node = GenerateOutline()
    content_node = WriteContent()
    validator = ValidateArticle()
    publisher = PublishArticle()
    rejector = RejectArticle()

    # Compose flow with operators
    # Sequential flow
    outline_node >> content_node

    # Conditional branching
    content_node - 'needs_validation' >> validator
    content_node - 'too_short' >> rejector
    content_node - 'too_long' >> rejector

    # Validation routing
    validator - 'valid' >> publisher
    validator - 'invalid' >> rejector

    # Create flow
    flow = Flow(start=outline_node)

    return flow


def main():
    """Run the typed flow example."""
    print("=" * 70)
    print("PocketFlow Typed Generics Example")
    print("=" * 70)
    print()

    # Create flow
    flow = create_article_flow()

    # Execute flow with empty shared state
    shared: SharedData = {}

    print("Starting flow execution...\n")
    result: str = flow.run(shared)

    print(f"\n{'=' * 70}")
    print(f"Flow completed with result: {result}")
    print(f"{'=' * 70}\n")

    # Access typed results from shared state
    # Type checker knows the types!
    if 'article' in shared:
        article: Article = shared['article']
        print(f"Article Details:")
        print(f"  Title: {article.title}")
        print(f"  Word Count: {article.word_count}")
        print(f"  Tags: {', '.join(article.tags)}")
        print()

    if 'validation' in shared:
        validation: ValidationResult = shared['validation']
        print(f"Validation Results:")
        print(f"  Valid: {validation.is_valid}")
        print(f"  Score: {validation.score}/100")
        if validation.issues:
            print(f"  Issues: {', '.join(validation.issues)}")
        print()

    if 'publication' in shared:
        publication: Dict[str, str] = shared['publication']
        print(f"Publication Info:")
        print(f"  Article ID: {publication['article_id']}")
        print(f"  URL: {publication['url']}")
        print()

    if 'rejection_message' in shared:
        rejection: str = shared['rejection_message']
        print(f"Rejection: {rejection}")
        print()


if __name__ == '__main__':
    main()
