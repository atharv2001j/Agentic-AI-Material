# AI Research Assistant 🧠 (LangGraph & Gemini)

Welcome to the **AI Research Assistant**! This is a basic, educational project designed specifically for developers who are learning **LangGraph** for the first time. 

The application takes a research question from the user, executes a multi-step agentic workflow to search the web, synthesizes findings, and compiles a comprehensive, cited final report. To help you learn, the application features a **live state transition viewer** in the terminal, showing you exactly how the Graph State updates as each node executes!

---

## 🏗️ How it Works: LangGraph Concepts

LangGraph is a library for building stateful, multi-actor applications with LLMs. It models agent workflows as **Graphs** consisting of:

1. **State**: A shared, central data structure (usually a dictionary) that passes through the entire graph. Nodes read from it and return updates to it.
2. **Nodes**: Python functions that do the actual work (e.g., searching, calling Gemini, or cleaning data). They receive the current state as an argument and return a dictionary of fields to update in the state.
3. **Edges**: Connectors that determine what node runs next. They can be fixed (Node A always goes to Node B) or conditional (Node A goes to Node B or C depending on the state).

### Workflow Architecture

```mermaid
graph TD
    START([START]) --> SearchNode[Node 1: search_web]
    SearchNode --> SummarizeNode[Node 2: summarize_findings]
    SummarizeNode --> AnswerNode[Node 3: generate_answer]
    AnswerNode --> END([END])
    
    style START fill:#f9f,stroke:#333,stroke-width:2px
    style END fill:#9f9,stroke:#333,stroke-width:2px
    style SearchNode fill:#bbf,stroke:#333,stroke-width:1px
    style SummarizeNode fill:#bbf,stroke:#333,stroke-width:1px
    style AnswerNode fill:#bbf,stroke:#333,stroke-width:1px
```

### State Progression

As the graph flows, here is how the central `AgentState` dictionary evolves step-by-step:

| Node | State Before | What the Node Does | State After (Added / Updated Keys) |
| :--- | :--- | :--- | :--- |
| **`START`** | `{}` | Receives input question | `query` (str) |
| **`search_web`** | `query` | Searches DuckDuckGo for top web results | `search_results` (list[dict]) |
| **`summarize_findings`** | `query`, `search_results` | Synthesizes search snippets using Gemini | `summary` (str) |
| **`generate_answer`** | `query`, `search_results`, `summary` | Generates cited markdown report using Gemini | `final_answer` (str) |

---

## 🛠️ Setup Instructions

Follow these simple steps to set up and run the AI Research Assistant on your machine.

### 1. Prerequisites
Ensure you have **Python 3.9+** installed on your system.

### 2. Clone/Navigate to the Directory
Make sure you are in the project folder:
```bash
cd 1_Basic_project
```

### 3. Create a Virtual Environment
It is highly recommended to isolate your dependencies inside a virtual environment:
```bash
# Create the virtual environment
python3 -m venv .venv

# Activate it (Mac/Linux)
source .venv/bin/activate

# Activate it (Windows)
# .venv\Scripts\activate
```

### 4. Install Dependencies
Install all required libraries using pip:
```bash
pip install -r requirements.txt
```

### 5. Set up your Gemini API Key
To use the Gemini model, you need an API key. 
1. Obtain a free API key from [Google AI Studio](https://aistudio.google.com/).
2. Create a file named `.env` in this directory.
3. Copy the template from `.env.example` or paste the following line:
   ```bash
   GOOGLE_API_KEY=your_actual_gemini_api_key_here
   ```

---

## 🚀 Running the Assistant

Once setup is complete, run the application:
```bash
python3 main.py
```

### What You Will See:
1. **Interactive Prompt**: The CLI will ask: `"What topic would you like to research?"`
2. **Visual Steps**: Spinners will appear as each node runs.
3. **State Transition Tables**: After each step, a clear, styled table displays exactly how the graph state has mutated, showing:
   - Added keys
   - Key previews
   - Current schema values
4. **Final Cited Report**: The final answer is displayed in a beautifully styled, markdown-rendered board, complete with citations and working URLs!

---

## 📖 Code Walkthrough: Key Blocks

### 1. Defining the State Schema
The state is declared using Python's `TypedDict`. This defines what data our graph keeps track of:
```python
class AgentState(TypedDict):
    query: str
    search_results: List[Dict[str, str]]
    summary: str
    final_answer: str
```

### 2. Node Functions
A node is simply a function that reads state and returns changes. For example, the `search_web` node looks like this:
```python
def search_web_node(state: AgentState) -> Dict[str, Any]:
    query = state["query"]
    # ... execute web search ...
    return {"search_results": search_results_list} # Updates search_results in central state
```

### 3. Wiring and Compiling the Graph
We define the flow using `StateGraph`, connecting nodes using fixed edges, and compile it into a runnable application:
```python
workflow = StateGraph(AgentState)

# 1. Add the nodes
workflow.add_node("search_web", search_web_node)
workflow.add_node("summarize_findings", summarize_findings_node)
workflow.add_node("generate_answer", generate_answer_node)

# 2. Wire the flow
workflow.add_edge(START, "search_web")
workflow.add_edge("search_web", "summarize_findings")
workflow.add_edge("summarize_findings", "generate_answer")
workflow.add_edge("generate_answer", END)

# 3. Compile the Graph
app = workflow.compile()
```

### 4. Executing the Graph and Inspecting Updates
We execute the compiled graph using `.stream(..., stream_mode="updates")` to capture node execution step-by-step:
```python
current_state = {"query": user_query}

for update in app.stream(current_state, stream_mode="updates"):
    node_name = list(update.keys())[0]
    node_updates = update[node_name]
    
    # We can inspect or print node_updates here!
    current_state.update(node_updates)
```

---

## 🎓 Next Steps for Learning
Once you understand the basic flow, try extending the graph!
* **Add a Query Refinement Node**: Try adding a node *before* searching that uses Gemini to rewrite the user's query into 3 distinct, high-quality search terms.
* **Add Conditional Edges**: Try adding an evaluation node that decides whether the search results are sufficient. If yes, proceed to `summarize_findings`. If no, route back to `search_web` with an updated query!
