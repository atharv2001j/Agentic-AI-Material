# Aether - Tiny Agent Node (v1.0)

Aether is a premium, developer-console-styled web application featuring a client-side AI Agent powered by a **Python backend** and the **Gemini API**. The agent has access to two functional tools: **Real-Time Weather** and a **Safe Calculator**. 

The UI features a high-fidelity glassmorphic dark theme, a live-scrolling reasoning terminal trace, and a dynamic widget deck that renders custom cards when tools execute.

---

## ✨ Features

- **Double-Agent Tools**:
  - **Weather**: Fetches live weather conditions (temperature, humidity, wind) via the free **Open-Meteo API**. Includes smart location fallbacks for queries containing commas (e.g. *"Baner, Pune"* resolves to the *"Baner"* suburb in Pune).
  - **Calculator**: Securely evaluates mathematical expressions using a custom **Shunting-Yard infix-to-postfix tokenizer and evaluator** in Python, avoiding security risks associated with `eval()`.
- **Developer-Style UI**:
  - **Left Panel (Chat Interface)**: Premium glassmorphic chat bubble logs with markdown rendering.
  - **Right Top Panel (Inner Thoughts Trace)**: Live-scrolling command terminal showing the agent's reasoning process and tool invocations step-by-step.
  - **Right Bottom Panel (Widget Deck)**: Prepend-rendered visual cards showing live weather meters and mathematical operation sheets.
- **Robust Architecture**:
  - **Zero Pip Dependencies**: The Python backend runs entirely on Python's built-in standard library packages.
  - **API Key Security**: The Gemini API Key (including Google's new `AQ.` prefix keys) is input by the user, saved securely in the browser's `localStorage`, and passed to the backend server via headers.

---

## 🛠️ Project Structure

The project is structured as follows inside the `2_Agents_for_beginner` folder:
- **`server.py`**: The backend server running on port `8000`. Manages the conversational Gemini loop and runs local weather and math tool executions.
- **`index.html`**: The grid layout of the dashboard and settings modals.
- **`styles.css`**: Styling sheets, animations, typography, and custom scrollbars.
- **`agent.js`**: Handles communication with the local Python backend and plays back the thought trace lines.
- **`ui.js`**: DOM controller, handles inputs, triggers widget rendering, and formats Markdown in chat bubbles.
- **`tools.js`**: Contains local JavaScript fallback tools.

---

## 🚀 Getting Started

No third-party packages need to be installed. Ensure you have **Python 3.x** installed.

### 1. Run the Python Backend Server
Navigate to the project folder in your terminal and execute:
```bash
python server.py
```
*This starts the API server listening on `http://localhost:8000`.*

### 2. Start the Frontend Server
Open a second terminal window in the same folder and start an HTTP server to serve the frontend:
```bash
python -m http.server 8080
```
*This serves the webpage at `http://localhost:8080`.*

### 3. Initialize your Node
1. Open your web browser and navigate to **[http://localhost:8080](http://localhost:8080)**.
2. Click the gear settings icon on the top right.
3. Paste your **Gemini API Key** (e.g. starting with `AQ.` or `AIzaSy...`) and click **Save & Initialize**. The system will validate the key directly with Google.

---

## 💡 Suggested Test Prompts

Try sending these queries in the chat console and look at the **Thoughts & Runtime Trace** terminal on the right to see the agent work:

1. **Weather Query**: *"What is the weather like in Tokyo?"*
   - Watch the agent request and log `get_current_weather(location="Tokyo")`.
   - A live **Weather Monitor** widget will render on the right showing current temperatures.
2. **Math Expression**: *"Solve sqrt(144) + 120 / (4 + 6)"*
   - Watch the agent run `calculate_expression` safely and render the **Math Engine** card.
3. **Chained Multi-Step Test**: *"What is the temperature in Paris times 15?"*
   - The agent will systematically run the weather tool first, extract the temperature value, pass it into the calculator tool, and write out the final computed summary.
