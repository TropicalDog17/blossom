"""Command-line interface for Blossom Research Agent."""
import sys
from pathlib import Path
from typing import Optional
import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.prompt import Confirm
import yaml
from dotenv import load_dotenv

from src.core.kb import KnowledgeBase
from src.core.vector_store import VectorStore
from src.pipeline.defining import DefineStage
from src.pipeline.discover import DiscoverStage
from src.pipeline.distill import DistillStage
from src.pipeline.validate import ValidateStage
from src.pipeline.synthesize import SynthesizeStage
from src.pipeline.store import StoreStage

# Initialize Typer app
app = typer.Typer(
    name="blossom",
    help="Blossom Research Agent - Your AI-powered research assistant"
)

# Initialize Rich console
console = Console()

def load_config(config_path: Optional[Path] = None) -> dict:
    """Load configuration from file."""
    if config_path is None:
        config_path = Path("config/default.yaml")
    
    try:
        with open(config_path) as f:
            return yaml.safe_load(f)
    except Exception as e:
        console.print(f"[red]Error loading config: {e}[/red]")
        sys.exit(1)

def run_with_progress(description: str, func, *args, **kwargs):
    """Run a function with a progress spinner."""
    with Progress(
        SpinnerColumn(),
        TextColumn("{task.description}"),
        TimeElapsedColumn(),
        console=console,
        transient=False
    ) as progress:
        task = progress.add_task(description=description, total=None)
        try:
            result = func(*args, **kwargs)
            progress.update(task, completed=True)
            return result
        except Exception as e:
            progress.update(task, completed=True)
            console.print(f"\n[bold red]Error:[/bold red] {str(e)}")
            raise e

@app.command()
def research(
    query: str = typer.Argument(..., help="Research query to process"),
    config_file: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to configuration file"
    ),
    output_file: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Path to save research results"
    ),
    yes: bool = typer.Option(
        False,
        "--yes",
        "-y",
        help="Auto-continue without prompting for confirmation"
    )
):
    """Process a research query through the pipeline."""
    try:
        # Load environment variables
        load_dotenv()
        
        # Load configuration
        config = load_config(config_file)
        
        # Initialize components
        kb = KnowledgeBase(Path(config["core"]["kb"]["root_dir"]))
        vector_store = VectorStore(Path(config["core"]["vector_store"]["root_dir"]))
        
        # Define stage
        define_stage = DefineStage({
            "llm": config["llm"],
            "pipeline": config["pipeline"]
        })
        
        structured_query = run_with_progress(
            "Analyzing research query...",
            define_stage.process,
            query
        )
        
        # Show structured query
        console.print("\n[bold blue]Structured Query:[/bold blue]")
        console.print(structured_query)
        
        # Ask for confirmation if not using --yes flag
        if not yes and not Confirm.ask("\nContinue with this query structure?"):
            feedback = typer.prompt("Enter feedback for refinement")
            structured_query = run_with_progress(
                "Refining query structure...",
                define_stage.refine,
                structured_query,
                feedback
            )
            console.print("\n[bold blue]Refined Query:[/bold blue]")
            console.print(structured_query)
        
        # Discover stage
        discover_stage = DiscoverStage({
            "llm": config["llm"],
            "pipeline": config["pipeline"],
            "apis": config.get("apis", {})
        })
        
        sources_result = run_with_progress(
            "Discovering relevant sources...",
            discover_stage.process,
            structured_query
        )
        
        # Show sources
        console.print("\n[bold blue]Discovered Sources:[/bold blue]")
        table = Table(show_header=True)
        table.add_column("Title", style="cyan", no_wrap=False)
        table.add_column("URL", style="blue", no_wrap=False)
        table.add_column("Type", style="magenta")
        table.add_column("Relevance", justify="right", style="green")
        table.add_column("Sub-Questions", style="yellow")
        
        for source in sources_result["sources"]:
            # Truncate long URLs for display
            url = source["url"]
            if len(url) > 60:
                url = url[:57] + "..."
            
            table.add_row(
                source["title"],
                url,
                source["type"],
                f"{source['relevance']:.2f}",
                ", ".join(map(str, source["sub_questions"]))
            )
        
        console.print(table)
        
        # Show coverage analysis
        coverage = sources_result["coverage"]
        console.print("\n[bold blue]Coverage Analysis:[/bold blue]")
        for q_idx, count in coverage["coverage_by_question"].items():
            color = "green" if count >= config["pipeline"]["discover"]["min_sources_per_question"] else "yellow"
            console.print(f"Question {q_idx}: [bold {color}]{count} sources[/bold {color}]")
        
        if coverage["gaps"]:
            console.print("\n[bold red]Coverage Gaps:[/bold red]")
            for gap in coverage["gaps"]:
                console.print(
                    f"Question {gap['question_idx']}: "
                    f"Need [bold red]{gap['needed_sources']}[/bold red] more sources"
                )
        
        # Distill stage
        distill_stage = DistillStage({
            "llm": config["llm"],
            "pipeline": config["pipeline"]
        })
        
        claims = run_with_progress(
            "Extracting claims from sources...",
            distill_stage.process,
            sources_result["sources"]
        )
        
        # Show claims
        console.print("\n[bold blue]Extracted Claims:[/bold blue]")
        for i, claim in enumerate(claims, 1):
            console.print(f"\nClaim {i}:")
            console.print(f"Content: {claim.content}")
            console.print(f"Evidence: {claim.evidence}")
            console.print(f"Source: {claim.source.url}")
        
        # Validate stage
        validate_stage = ValidateStage({
            "llm": config["llm"],
            "pipeline": config["pipeline"]
        })
        
        validated_claims = run_with_progress(
            "Validating claims...",
            validate_stage.process,
            claims
        )
        
        # Show validation results
        validation_stats = validate_stage.analyze_results(validated_claims)
        console.print("\n[bold blue]Validation Results:[/bold blue]")
        console.print(f"Total Claims: {validation_stats['total_claims']}")
        console.print(f"Supported Claims: [green]{validation_stats['supported_claims']}[/green]")
        console.print(f"Unsupported Claims: [yellow]{validation_stats['unsupported_claims']}[/yellow]")
        console.print(f"Needs Review: [red]{validation_stats['needs_review']}[/red]")
        console.print(f"Average Confidence: {validation_stats['average_confidence']:.2f}")
        
        # Synthesize stage
        synthesize_stage = SynthesizeStage({
            "llm": config["llm"],
            "pipeline": config["pipeline"]
        })
        
        document = run_with_progress(
            "Synthesizing knowledge document...",
            synthesize_stage.process,
            validated_claims,
            structured_query
        )
        
        # Store stage
        store_stage = StoreStage({
            "core": config["core"]
        })
        
        doc_id = run_with_progress(
            "Storing knowledge document...",
            store_stage.process,
            document
        )
        
        console.print(f"\n[bold green]Successfully created knowledge document:[/bold green] {doc_id}")
        
        # Save results if output file specified
        if output_file:
            results = {
                "query": structured_query,
                "sources": sources_result,
                "claims": [claim.dict() for claim in validated_claims],
                "document": document.dict(),
                "doc_id": doc_id
            }
            output_file.parent.mkdir(parents=True, exist_ok=True)
            with open(output_file, "w") as f:
                yaml.dump(results, f)
            console.print(f"\nResults saved to [bold]{output_file}[/bold]")
    
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Error:[/bold red] {str(e)}")
        raise typer.Exit(1)

@app.command()
def kb(
    action: str = typer.Argument(
        ...,
        help="Action to perform (add/get/update/delete/list)"
    ),
    doc_id: Optional[str] = typer.Argument(
        None,
        help="Document ID for the operation"
    ),
    file: Optional[Path] = typer.Option(
        None,
        "--file",
        "-f",
        help="File containing document content"
    ),
    config_file: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to configuration file"
    )
):
    """Manage the Knowledge Base."""
    try:
        config = load_config(config_file)
        kb = KnowledgeBase(Path(config["core"]["kb"]["root_dir"]))
        
        if action == "list":
            docs = kb.list_documents()
            table = Table(show_header=True)
            table.add_column("ID", style="cyan")
            table.add_column("Title", style="green")
            table.add_column("Date", style="yellow")
            table.add_column("Tags", style="magenta")
            
            for doc in docs:
                metadata = doc["metadata"]
                table.add_row(
                    doc["id"],
                    metadata.get("title", ""),
                    metadata.get("date", ""),
                    ", ".join(metadata.get("tags", []))
                )
            
            console.print(table)
            
        elif action in ["add", "update"]:
            if not doc_id:
                raise typer.BadParameter("Document ID required for add/update")
            if not file:
                raise typer.BadParameter("File required for add/update")
            
            content = file.read_text()
            if action == "add":
                kb.add_document(doc_id, content)
                console.print(f"Added document: [bold]{doc_id}[/bold]")
            else:
                kb.update_document(doc_id, content)
                console.print(f"Updated document: [bold]{doc_id}[/bold]")
                
        elif action == "get":
            if not doc_id:
                raise typer.BadParameter("Document ID required for get")
            content = kb.get_document(doc_id)
            console.print(content)
            
        elif action == "delete":
            if not doc_id:
                raise typer.BadParameter("Document ID required for delete")
            kb.delete_document(doc_id)
            console.print(f"Deleted document: [bold]{doc_id}[/bold]")
            
        else:
            raise typer.BadParameter(f"Unknown action: {action}")
    
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {str(e)}")
        raise typer.Exit(1)

if __name__ == "__main__":
    app()