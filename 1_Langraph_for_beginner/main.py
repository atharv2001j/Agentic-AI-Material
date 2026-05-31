#!/usr/bin/env python3
"""
AI Research Assistant - A beginner-friendly LangGraph project.

This script demonstrates how to build a stateful AI agent using LangGraph and Google Gemini.
The agent searches the web, summarizes search results, and compiles a final answer.

Key Concepts Covered:
1. State Management: How a central state (AgentState) is passed and mutated by nodes.
2. Nodes: Individual python functions that execute business logic and return state updates.
3. Edges: Connectors that define the control flow of the graph.
4. LangGraph Compiler: Building and executing the state graph.
5. Google Gemini: Using Gemini model for analysis, summarization, and writing.
"""

import os
import sys
from typing import List, Dict, Any
from typing_extensions import TypedDict

# Import Dotenv to load environment variables from a .env file
from dotenv import load_dotenv

# Import LangChain Google GenAI integration for Gemini
from langchain_google_genai import ChatGoogleGenerativeAI

# Import DuckDuckGo Search wrapper from LangChain Community
from langchain_community.utilities import DuckDuckGoSearchAPIWrapper

# Import LangGraph components
from langgraph.graph import StateGraph, START, END

# Import Rich for an amazing, professional console UI experience
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich.theme import Theme

# Load environment variables (like GOOGLE_API_KEY)
load_dotenv()

# Define the Gemini model to use, default to gemini-2.5-flash
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


# Initialize Rich Console with a beautiful custom theme
custom_theme = Theme({
    "info": "dim cyan",
    "warning": "magenta",
    "danger": "bold red",
    "success": "bold green",
    "highlight": "bold yellow",
    "header": "bold blue",
})
console = Console(theme=custom_theme)


# =====================================================================
# 1. DEFINE THE GRAPH STATE
# =====================================================================
# The state is a shared, central data structure that is passed from node
# to node. In LangGraph, when a node returns a dictionary, those keys are
# automatically updated in the global graph state.
class AgentState(TypedDict):
    """
    Represents the schema of our graph state.
    
    This TypedDict defines the shape of the data that will flow between
    our nodes. Each node can read from this state and write to it.
    """
    query: str                   # The user's input question
    search_results: List[Dict[str, str]]  # List of web search results (title, snippet, link)
    summary: str                 # The distilled synthesis of all search results
    final_answer: str            # The final cited answer generated for the user


# =====================================================================
# 2. DEFINE THE NODES (BUSINESS LOGIC)
# =====================================================================
# Each node is a function that takes the current State as an input
# and returns a dictionary containing the updated fields.

def search_web_node(state: AgentState) -> Dict[str, Any]:
    """
    NODE 1: Search the Web
    Takes the user's query from state, executes a web search using
    DuckDuckGo, extracts structured results, and updates 'search_results'.
    """
    query = state["query"]
    console.print(f"[info]⚡ [Node: search_web][/info] Searching the web for: [highlight]'{query}'[/highlight]...")
    
    try:
        # Initialize DuckDuckGo Search API Wrapper
        # We request a maximum of 5 results to keep the context size efficient
        ddg = DuckDuckGoSearchAPIWrapper(max_results=5)
        
        # Perform the search and get structured results containing:
        # 'title', 'snippet', and 'link'
        results = ddg.results(query, max_results=5)
        
        # If no results are found, handle it gracefully
        if not results:
            console.print("[warning]⚠️ No web search results found. Proceeding with empty results.[/warning]")
            results = []
            
        # We return a dictionary matching the state keys we want to update.
        # LangGraph will merge this dictionary with the current state.
        return {"search_results": results}
        
    except Exception as e:
        console.print(f"[danger]❌ Search failed: {str(e)}[/danger]")
        # Return empty list if search fails to keep the graph running
        return {"search_results": []}


def summarize_findings_node(state: AgentState) -> Dict[str, Any]:
    """
    NODE 2: Summarize Search Findings
    Takes the 'search_results' from state, formats them, and uses Gemini
    to synthesize the information into a concise, high-level research summary.
    """
    search_results = state.get("search_results", [])
    query = state["query"]
    
    console.print("[info]⚡ [Node: summarize_findings][/info] Analyzing and summarizing search findings...")
    
    if not search_results:
        # If search was empty, skip the LLM call and return a placeholder
        return {"summary": "No web search findings were available to summarize."}
    
    # Format the search results into a clean, readable text block for the LLM
    formatted_results = ""
    for idx, res in enumerate(search_results, 1):
        formatted_results += f"Source [{idx}]: {res.get('title', 'No Title')}\n"
        formatted_results += f"URL: {res.get('link', 'No URL')}\n"
        formatted_results += f"Snippet: {res.get('snippet', 'No Snippet')}\n"
        formatted_results += "-" * 50 + "\n"
        
    # Construct a robust prompt instructing Gemini on how to compile the summary
    summary_prompt = (
        "You are an expert Research Analyst.\n"
        f"The user is asking: '{query}'\n\n"
        "Here are raw web search results related to the query:\n"
        f"{formatted_results}\n"
        "Analyze these findings and write a concise, structured research summary.\n"
        "Instructions:\n"
        "1. Synthesize overlapping facts from multiple sources into single points.\n"
        "2. Identify key entities, dates, technologies, and relevant statistics.\n"
        "3. Focus ONLY on facts present in the provided sources. Do not invent details.\n"
        "4. Organize the summary with logical headings, bullet points, and highlight key metrics."
    )
    
    try:
        # Initialize Gemini LLM using langchain-google-genai
        # We use a lower temperature (0.2) to ensure factual and concise summaries
        llm = ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            temperature=0.2
        )
        
        # Call the Gemini model
        response = llm.invoke(summary_prompt)
        summary_text = response.content
        
        # Return updated state key 'summary'
        return {"summary": summary_text}
        
    except Exception as e:
        console.print(f"[danger]❌ Summarization failed: {str(e)}[/danger]")
        return {"summary": f"Failed to generate summary due to error: {str(e)}"}


def generate_answer_node(state: AgentState) -> Dict[str, Any]:
    """
    NODE 3: Generate Final Cited Answer
    Combines the original query, raw search results, and synthesized summary
    to generate a comprehensive final answer, citing sources appropriately.
    """
    query = state["query"]
    summary = state["summary"]
    search_results = state.get("search_results", [])
    
    console.print("[info]⚡ [Node: generate_answer][/info] Compiling comprehensive final answer with citations...")
    
    # Format a concise sources reference list for the LLM to write citations
    sources_list = ""
    for idx, res in enumerate(search_results, 1):
        sources_list += f"[{idx}] {res.get('title')} ({res.get('link')})\n"

    # Construct the final response generation prompt
    final_prompt = (
        "You are a helpful, professional AI Research Assistant.\n"
        f"User Query: '{query}'\n\n"
        "Synthesized Research Summary:\n"
        f"{summary}\n\n"
        "List of Available Sources:\n"
        f"{sources_list}\n\n"
        "Task:\n"
        "Write a comprehensive, professional, and detailed answer directly answering the User Query.\n"
        "Guidelines:\n"
        "1. Structure your answer using Markdown with clear sections, bold highlights, and logical spacing.\n"
        "2. Crucial: Use inline citations to back up your claims! Cite the source indices, e.g., 'according to recent studies [1], and further supported by secondary data [2].'\n"
        "3. Provide an 'Active Sources & Links' section at the very end of your response, listing the sources with active Markdown links, like this:\n"
        "   - [1] [Source Title](URL)\n"
        "   - [2] [Source Title](URL)\n"
        "4. Maintain an objective, academic tone and guarantee that everything you write is backed up by the research summaries."
    )
    
    try:
        # Initialize Gemini LLM with a slightly higher temperature (0.3) for natural writing flow
        llm = ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            temperature=0.3
        )
        
        # Invoke LLM to generate the final response
        response = llm.invoke(final_prompt)
        final_answer = response.content
        
        # Return updated state key 'final_answer'
        return {"final_answer": final_answer}
        
    except Exception as e:
        console.print(f"[danger]❌ Final answer generation failed: {str(e)}[/danger]")
        return {"final_answer": f"Unable to generate final answer due to error: {str(e)}"}


# =====================================================================
# 3. CONSTRUCT THE LANGGRAPH WORKFLOW
# =====================================================================
# Here we wire our nodes together using StateGraph.

def build_workflow() -> Any:
    """
    Builds and compiles our state workflow.
    
    Returns:
        Compiled LangGraph application.
    """
    # 1. Initialize StateGraph with the AgentState schema
    workflow = StateGraph(AgentState)
    
    # 2. Register our node functions to the graph
    workflow.add_node("search_web", search_web_node)
    workflow.add_node("summarize_findings", summarize_findings_node)
    workflow.add_node("generate_answer", generate_answer_node)
    
    # 3. Create Edges connecting the nodes
    # START is a special pre-defined endpoint from LangGraph.
    workflow.add_edge(START, "search_web")
    workflow.add_edge("search_web", "summarize_findings")
    workflow.add_edge("summarize_findings", "generate_answer")
    workflow.add_edge("generate_answer", END)
    
    # 4. Compile the workflow into a runnable app
    return workflow.compile()


# =====================================================================
# 4. COMPREHENSIVE CLI UTILITIES FOR LEARNING STATE FLOW
# =====================================================================

def display_state_transition(step_name: str, before_state: dict, after_state: dict):
    """
    Helper function to visually show the beginner how the Graph State
    changes after each node executes.
    """
    table = Table(title=f"📈 State Update after [bold cyan]{step_name}[/bold cyan] Node", title_justify="left", show_header=True, header_style="bold magenta")
    table.add_column("State Key", style="cyan", width=20)
    table.add_column("Status / Content Preview", style="white")
    
    # Determine changes in keys
    for key in ["query", "search_results", "summary", "final_answer"]:
        val_before = before_state.get(key)
        val_after = after_state.get(key)
        
        if val_before is None and val_after is not None:
            # Key was added!
            if key == "search_results":
                preview = f"[success]🆕 Added (Found {len(val_after)} search results)[/success]"
            else:
                length = len(str(val_after))
                snippet = str(val_after)[:80].replace('\n', ' ') + '...' if length > 80 else str(val_after)
                preview = f"[success]🆕 Added ({length} chars):[/success] \"{snippet}\""
            table.add_row(key, preview)
        elif val_before is not None and val_after is not None and val_before != val_after:
            # Key was modified!
            preview = f"[warning]🔄 Updated[/warning]"
            table.add_row(key, preview)
        elif val_after is not None:
            # Key remained the same
            if key == "search_results":
                preview = f"[dim]No Change ({len(val_after)} results)[/dim]"
            else:
                length = len(str(val_after))
                snippet = str(val_after)[:50].replace('\n', ' ') + '...' if length > 50 else str(val_after)
                preview = f"[dim]No Change ({length} chars): \"{snippet}\"[/dim]"
            table.add_row(key, preview)
        else:
            # Key has not been populated yet
            table.add_row(key, "[dim grey]Not initialized yet[/dim grey]")
            
    console.print(table)
    console.print("\n" + "=" * 80 + "\n")


# =====================================================================
# 5. MAIN INTERACTIVE EXECUTION
# =====================================================================

def main():
    # 1. Print gorgeous welcome header
    console.print(Panel.fit(
        "🧠 [bold yellow]AI RESEARCH ASSISTANT[/bold yellow] 🧠\n"
        f"[dim]Model: [cyan]{GEMINI_MODEL}[/cyan] | Workflow: LangGraph + DuckDuckGo Search[/dim]\n\n"
        "[info]Designed for beginners to learn state transitions in LangGraph workflows![/info]",
        border_style="bold blue",
        padding=(1, 2)
    ))
    
    # 2. Check for GOOGLE_API_KEY
    if not os.getenv("GOOGLE_API_KEY"):
        console.print(Panel(
            "[danger]⚠️  Missing GOOGLE_API_KEY environment variable![/danger]\n\n"
            "This project requires a Gemini API key to operate.\n"
            "Please follow these steps:\n"
            "  1. Go to [bold cyan]https://aistudio.google.com/[/bold cyan] and get a free key.\n"
            "  2. Create a [bold].env[/bold] file in this directory.\n"
            "  3. Add the following line:\n"
            "     [bold green]GOOGLE_API_KEY=your_actual_api_key_here[/bold green]\n"
            "  4. Re-run this script.",
            title="Configuration Required",
            border_style="magenta"
        ))
        sys.exit(0)
        
    # 3. Compile the workflow graph
    with console.status("[bold green]Compiling LangGraph workflow...[/bold green]"):
        app = build_workflow()
    console.print("[success]✓ LangGraph workflow successfully compiled![/success]\n")
    
    # 4. Prompt the user for their research query
    user_query = console.input("[bold yellow]❓ What topic would you like to research? [/bold yellow]").strip()
    
    if not user_query:
        console.print("[warning]Empty query. Exiting.[/warning]")
        sys.exit(0)
        
    console.print("\n" + "=" * 80)
    console.print(f"[bold header]🚀 Initiating Research Agent Workflow[/bold header]")
    console.print("=" * 80 + "\n")
    
    # 5. Run the graph statefully
    # We initialize the state dictionary with the query key-value pair.
    current_state = {"query": user_query}
    
    # We run the graph using the .stream() API.
    # In 'updates' mode, this yields a dictionary containing the name of the node
    # that just executed and the state dictionary keys it returned.
    # This allows us to intercept the execution step-by-step and inspect the state updates!
    try:
        for update in app.stream(current_state, stream_mode="updates"):
            # The structure of the stream yield in 'updates' mode is:
            # { "node_name": { "key_to_update": value_to_update } }
            node_name = list(update.keys())[0]
            node_updates = update[node_name]
            
            # Keep a snapshot of our state before merging the new updates
            previous_state = current_state.copy()
            
            # Merge the updates into our local tracking state
            current_state.update(node_updates)
            
            # Print the state transition visualization for educational analysis
            display_state_transition(node_name, previous_state, current_state)
            
        # 6. Render the final resulting answer in a beautiful markdown panel
        final_answer = current_state.get("final_answer", "Error: No answer generated.")
        
        console.print(Panel(
            Markdown(final_answer),
            title=f"📝 [bold yellow]Final Research Answer for: '{user_query}'[/bold yellow]",
            title_align="left",
            border_style="bold green",
            padding=(2, 2)
        ))
        
    except Exception as e:
        console.print(f"[danger]❌ An error occurred during graph execution: {str(e)}[/danger]")
        console.print_exception()

if __name__ == "__main__":
    main()
