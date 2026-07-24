/**
 * AETHER AGENT ORCHESTRATOR (DELEGATED TO PYTHON BACKEND)
 * Communicates with the local Python backend.
 * Replays the server-generated thought trace and renders widgets dynamically.
 */

const Agent = {
    // Local Python Server API base
    BACKEND_URL: "http://localhost:8000/api",

    /**
     * Validate the API Key through the Python backend.
     * @param {string} apiKey The API key to test
     * @returns {Promise<boolean>} True if valid, false otherwise
     */
    async validateApiKey(apiKey) {
        try {
            const url = `${this.BACKEND_URL}/validate`;
            const response = await fetch(url, {
                method: "POST",
                headers: { 
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${apiKey}`
                }
            });
            if (!response.ok) return false;
            const data = await response.json();
            return !!data.valid;
        } catch (e) {
            console.error("Error validating API key via Python backend:", e);
            return false;
        }
    },

    /**
     * Executes the conversational loop by sending the prompt and history to the Python backend.
     * Replays the thought trace lines sequentially to maintain interactive console styling.
     * @param {string} prompt The new user message
     * @param {Array} history Current chat history in Gemini format
     * @param {string} apiKey The active Gemini API Key
     * @param {Function} logCallback A callback to write tracing logs to the console: (type, text)
     * @param {Function} widgetCallback A callback to render active widgets: (toolName, args, result)
     * @returns {Promise<string>} The agent's final text reply
     */
    async execute(prompt, history, apiKey, logCallback, widgetCallback) {
        try {
            logCallback("system", `[SYSTEM] Contacting Python Backend at port 8000...`);
            
            const url = `${this.BACKEND_URL}/chat`;
            const response = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${apiKey}`
                },
                body: JSON.stringify({
                    message: prompt,
                    history: history
                })
            });

            if (!response.ok) {
                let errMsg = `HTTP Error ${response.status}`;
                try {
                    const errJson = await response.json();
                    errMsg = errJson.error || errMsg;
                } catch (_) {}
                throw new Error(errMsg);
            }

            const data = await response.json();

            // Sequentially replay the backend trace logs and render widgets to preserve visual pacing
            let widgetIndex = 0;
            for (const traceLine of data.trace) {
                logCallback(traceLine.type, traceLine.text);

                // When a tool result is logged, render its associated visual widget card
                if (traceLine.type === "result" && widgetIndex < data.widgets.length) {
                    const widget = data.widgets[widgetIndex];
                    widgetCallback(widget.toolName, widget.args, widget.result);
                    widgetIndex++;
                }

                // Add a small delay for a natural developer terminal simulation feel
                await new Promise(resolve => setTimeout(resolve, 350));
            }

            // Sync the updated conversation history array returned by the server
            history.length = 0;
            if (data.history) {
                history.push(...data.history);
            }

            return data.answer;

        } catch (error) {
            console.error("Error communicating with Python backend:", error);
            logCallback("error", `[ERROR] Backend connection failed: ${error.message}`);
            throw error;
        }
    }
};

// Export to window
window.Agent = Agent;
