/**
 * AETHER UI CONTROLLER
 * Manages DOM elements, updates states, renders messages,
 * logs trace messages, and renders interactive widgets.
 */

document.addEventListener("DOMContentLoaded", () => {
    // --- DOM Elements ---
    const connectionStatusDot = document.getElementById("connection-status-dot");
    const connectionStatusText = document.getElementById("connection-status-text");
    const settingsToggleBtn = document.getElementById("settings-toggle-btn");
    const clearChatBtn = document.getElementById("clear-chat-btn");
    const chatMessages = document.getElementById("chat-messages");
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const sendBtn = document.getElementById("send-btn");
    const consoleLogs = document.getElementById("console-logs");
    const widgetContainer = document.getElementById("widget-container");
    const widgetPlaceholderText = document.getElementById("widget-placeholder-text");

    // Modal elements
    const settingsModal = document.getElementById("settings-modal");
    const settingsCloseBtn = document.getElementById("settings-close-btn");
    const geminiKeyInput = document.getElementById("gemini-key-input");
    const toggleKeyVisibilityBtn = document.getElementById("toggle-key-visibility-btn");
    const settingsErrorMsg = document.getElementById("settings-error-msg");
    const settingsSuccessMsg = document.getElementById("settings-success-msg");
    const saveSettingsBtn = document.getElementById("save-settings-btn");

    // --- State Variables ---
    let activeApiKey = null;
    let conversationHistory = [];

    // --- Core Startup Initialization ---
    initNode();

    async function initNode() {
        writeTerminalLog("system", "[SYSTEM] Initializing core components...");
        
        // Load API Key from local storage
        const savedKey = localStorage.getItem("gemini_api_key");
        if (savedKey) {
            writeTerminalLog("system", "[SYSTEM] Stored API Key found. Validating connection...");
            const isValid = await Agent.validateApiKey(savedKey);
            if (isValid) {
                activeApiKey = savedKey;
                setNodeConnected(true);
                writeTerminalLog("system", "[SYSTEM] Connection established. Aether Agent Node online.");
            } else {
                writeTerminalLog("error", "[ERROR] Stored API Key is invalid or expired. Connection rejected.");
                localStorage.removeItem("gemini_api_key");
                setNodeConnected(false);
                openModal();
            }
        } else {
            writeTerminalLog("system", "[SYSTEM] No API Key loaded. Node offline.");
            setNodeConnected(false);
            openModal();
        }
    }

    // --- Connection State UI Helpers ---
    function setNodeConnected(connected) {
        if (connected) {
            connectionStatusDot.className = "status-dot online pulsing";
            connectionStatusText.textContent = "Agent Online";
            chatInput.disabled = false;
            sendBtn.disabled = chatInput.value.trim() === "";
            chatInput.placeholder = "Ask the agent to check the weather or solve some math...";
        } else {
            connectionStatusDot.className = "status-dot pulsing";
            connectionStatusText.textContent = "API Key Required";
            chatInput.disabled = true;
            sendBtn.disabled = true;
            chatInput.placeholder = "Please save a valid Gemini API Key first...";
        }
    }

    // --- Terminal Log Logger ---
    function writeTerminalLog(type, text) {
        const line = document.createElement("div");
        line.className = `console-line ${type}-line`;
        line.textContent = text;
        consoleLogs.appendChild(line);
        consoleLogs.scrollTop = consoleLogs.scrollHeight;
    }

    // --- Dynamic Widget Rendering ---
    function renderWidget(toolName, args, result) {
        // Hide placeholder
        if (widgetPlaceholderText) {
            widgetPlaceholderText.style.display = "none";
        }

        const card = document.createElement("div");
        card.className = "widget-card";

        if (toolName === "get_current_weather") {
            card.classList.add("weather-card");
            
            if (result.error) {
                card.style.borderTopColor = "var(--color-red)";
                card.innerHTML = `
                    <div class="widget-card-header">
                        <div class="widget-card-title" style="color: var(--color-red);">
                            <span>⚠️ WEATHER ERROR</span>
                        </div>
                    </div>
                    <div style="font-size: 0.75rem; color: var(--color-red); font-family: var(--font-mono); line-height: 1.4;">
                        ${result.message}
                    </div>
                `;
            } else {
                card.innerHTML = `
                    <div class="widget-card-header">
                        <div class="widget-card-title weather-title-text">
                            <span>🌦️ WEATHER MONITOR</span>
                        </div>
                        <span class="widget-card-badge">LIVE</span>
                    </div>
                    <div class="weather-main-info">
                        <div class="weather-temp-container">
                            <span class="weather-temp">${result.temperature}</span>
                            <span class="weather-unit">${result.temperature_unit}</span>
                        </div>
                        <div class="weather-icon-desc">
                            <span style="font-size: 1.8rem; line-height:1;">${result.weather_icon}</span>
                            <span class="weather-desc">${result.weather_description}</span>
                        </div>
                    </div>
                    <div class="weather-loc">${result.location}</div>
                    <div style="margin-top: 0.75rem;" class="weather-grid">
                        <div class="weather-grid-item">
                            <span>Humidity</span>
                            <span>${result.humidity}${result.humidity_unit}</span>
                        </div>
                        <div class="weather-grid-item">
                            <span>Wind Speed</span>
                            <span>${result.wind_speed} ${result.wind_speed_unit}</span>
                        </div>
                    </div>
                `;
            }
        } else if (toolName === "calculate_expression") {
            card.classList.add("calc-card");
            
            if (result.error) {
                card.style.borderTopColor = "var(--color-red)";
                card.innerHTML = `
                    <div class="widget-card-header">
                        <div class="widget-card-title" style="color: var(--color-red);">
                            <span>⚠️ CALCULATION ERROR</span>
                        </div>
                    </div>
                    <div style="font-size: 0.75rem; color: var(--color-red); font-family: var(--font-mono); line-height: 1.4;">
                        ${result.message}
                    </div>
                `;
            } else {
                card.innerHTML = `
                    <div class="widget-card-header">
                        <div class="widget-card-title calc-title-text">
                            <span>🧮 MATH ENGINE</span>
                        </div>
                        <span class="widget-card-badge">SOLVER</span>
                    </div>
                    <div class="calc-expr-box">${escapeHtml(result.expression)}</div>
                    <div class="calc-result-box">
                        <span class="calc-equals">=</span>
                        <span class="calc-result">${result.result}</span>
                    </div>
                `;
            }
        }

        // Insert at top of deck
        widgetContainer.insertBefore(card, widgetContainer.firstChild);
    }

    // --- Message Renders (with custom Markdown Parser) ---
    function appendMessage(role, textHtml) {
        const msgDiv = document.createElement("div");
        msgDiv.className = `message ${role}-msg`;
        
        const sender = role === "user" ? "USER CLIENT" : (role === "agent" ? "AETHER AGENT" : "SYSTEM NODE");
        
        msgDiv.innerHTML = `
            <div class="message-sender">${sender}</div>
            <div class="message-content">${textHtml}</div>
        `;
        
        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return msgDiv;
    }

    function appendTypingIndicator() {
        const msgDiv = document.createElement("div");
        msgDiv.className = "message agent-msg";
        msgDiv.id = "agent-typing-indicator";
        
        msgDiv.innerHTML = `
            <div class="message-sender">AETHER AGENT</div>
            <div class="message-content">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        `;
        chatMessages.appendChild(msgDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function removeTypingIndicator() {
        const indicator = document.getElementById("agent-typing-indicator");
        if (indicator) {
            indicator.remove();
        }
    }

    // --- Safe Custom Markdown Parser ---
    function parseMarkdown(text) {
        if (!text) return "";
        const lines = text.split("\n");
        let inList = false;
        let inCodeBlock = false;
        let codeContent = [];
        let codeLang = '';
        const result = [];

        for (let line of lines) {
            // Handle code blocks
            if (line.trim().startsWith("```")) {
                if (inCodeBlock) {
                    // End code block
                    result.push(`<pre><code class="language-${codeLang}">${escapeHtml(codeContent.join("\n"))}</code></pre>`);
                    codeContent = [];
                    inCodeBlock = false;
                } else {
                    // Start code block
                    codeLang = line.trim().substring(3).trim();
                    inCodeBlock = true;
                }
                continue;
            }

            if (inCodeBlock) {
                codeContent.push(line);
                continue;
            }

            // Handle lists
            const listMatch = line.match(/^\s*[-*+]\s+(.+)/);
            if (listMatch) {
                if (!inList) {
                    result.push("<ul>");
                    inList = true;
                }
                result.push(`<li>${parseInlineMarkdown(listMatch[1])}</li>`);
                continue;
            } else {
                if (inList) {
                    result.push("</ul>");
                    inList = false;
                }
            }

            // Handle headings
            const headingMatch = line.match(/^(#{1,6})\s+(.+)/);
            if (headingMatch) {
                const level = headingMatch[1].length;
                result.push(`<h${level}>${parseInlineMarkdown(headingMatch[2])}</h${level}>`);
                continue;
            }

            // Handle plain line breaks or paragraphs
            if (line.trim() === '') {
                result.push("<br>");
            } else {
                result.push(`<p>${parseInlineMarkdown(line)}</p>`);
            }
        }

        if (inList) {
            result.push("</ul>");
        }

        return result.join("\n");
    }

    function escapeHtml(text) {
        return text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
    }

    function parseInlineMarkdown(text) {
        let html = escapeHtml(text);
        // Bold: **text**
        html = html.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
        // Italic: *text*
        html = html.replace(/\*([^*]+)\*/g, "<em>$1</em>");
        // Inline code: `code`
        html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
        return html;
    }

    // --- Modal Control Functions ---
    function openModal() {
        settingsModal.classList.add("active");
        geminiKeyInput.value = activeApiKey || "";
        settingsErrorMsg.classList.add("hidden");
        settingsSuccessMsg.classList.add("hidden");
    }

    function closeModal() {
        settingsModal.classList.remove("active");
    }

    // --- Event Listeners ---

    // Toggle Modal
    settingsToggleBtn.addEventListener("click", openModal);
    settingsCloseBtn.addEventListener("click", closeModal);
    settingsModal.addEventListener("click", (e) => {
        if (e.target === settingsModal) {
            closeModal();
        }
    });

    // Toggle API Key Visibility
    toggleKeyVisibilityBtn.addEventListener("click", () => {
        if (geminiKeyInput.type === "password") {
            geminiKeyInput.type = "text";
            toggleKeyVisibilityBtn.textContent = "Hide";
        } else {
            geminiKeyInput.type = "password";
            toggleKeyVisibilityBtn.textContent = "Show";
        }
    });

    // Save Settings Event
    saveSettingsBtn.addEventListener("click", async () => {
        const key = geminiKeyInput.value.trim();
        
        settingsErrorMsg.classList.add("hidden");
        settingsSuccessMsg.classList.add("hidden");

        if (!key) {
            settingsErrorMsg.textContent = "API key cannot be empty.";
            settingsErrorMsg.classList.remove("hidden");
            return;
        }

        saveSettingsBtn.disabled = true;
        saveSettingsBtn.textContent = "Verifying...";
        writeTerminalLog("system", `[SYSTEM] Validating custom API Key...`);

        const isValid = await Agent.validateApiKey(key);

        if (isValid) {
            activeApiKey = key;
            localStorage.setItem("gemini_api_key", key);
            setNodeConnected(true);
            settingsSuccessMsg.classList.remove("hidden");
            writeTerminalLog("system", `[SYSTEM] Custom API key saved. Node initialized successfully.`);
            
            setTimeout(() => {
                closeModal();
                saveSettingsBtn.disabled = false;
                saveSettingsBtn.textContent = "Save & Initialize";
            }, 1200);
        } else {
            saveSettingsBtn.disabled = false;
            saveSettingsBtn.textContent = "Save & Initialize";
            settingsErrorMsg.textContent = "Verification failed. Please check that the API key is correct and your internet connection is active.";
            settingsErrorMsg.classList.remove("hidden");
            writeTerminalLog("error", `[ERROR] API key verification failed.`);
        }
    });

    // Auto-growing Chat Textarea Input
    chatInput.addEventListener("input", function() {
        this.style.height = "auto";
        this.style.height = (this.scrollHeight) + "px";
        sendBtn.disabled = this.value.trim() === "" || !activeApiKey;
    });

    // Clear Chat
    clearChatBtn.addEventListener("click", () => {
        conversationHistory = [];
        chatMessages.innerHTML = "";
        
        // Reset widgets
        widgetContainer.innerHTML = "";
        if (widgetPlaceholderText) {
            widgetPlaceholderText.style.display = "block";
            widgetContainer.appendChild(widgetPlaceholderText);
        }

        // Add clear notifications
        appendMessage("system", "Conversation history cleared.");
        writeTerminalLog("system", "[SYSTEM] Conversation and widgets cleared.");
    });

    // Chat Submission
    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        
        const text = chatInput.value.trim();
        if (!text || !activeApiKey) return;

        // Clear input and reset heights
        chatInput.value = "";
        chatInput.style.height = "auto";
        sendBtn.disabled = true;

        // Append User Message to UI
        appendMessage("user", escapeHtml(text));
        
        // Loading Indicators
        appendTypingIndicator();
        writeTerminalLog("system", `[SYSTEM] Running Aether Agent cycle...`);

        try {
            // Trigger Agent cycle
            const response = await Agent.execute(
                text, 
                conversationHistory, 
                activeApiKey, 
                // Log Callback
                (type, msg) => {
                    writeTerminalLog(type, msg);
                },
                // Tool/Widget Callback
                (toolName, args, result) => {
                    renderWidget(toolName, args, result);
                }
            );

            // Remove loading and append Agent response
            removeTypingIndicator();
            appendMessage("agent", parseMarkdown(response));

        } catch (err) {
            removeTypingIndicator();
            appendMessage("system", `<span style="color: var(--color-red);">Error processing request: ${err.message}</span>`);
        }
    });
});
