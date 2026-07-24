/**
 * AETHER AGENT TOOLS
 * Contains implementations for:
 * 1. Weather Tool (Geocoding + Open-Meteo APIs)
 * 2. Calculator Tool (Safe expression parser and evaluator - no eval())
 */

const Tools = {
    // ----------------------------------------------------
    // 1. WEATHER TOOL IMPLEMENTATION
    // ----------------------------------------------------
    
    /**
     * Maps WMO weather code to standard descriptive strings and icons
     */
    getWeatherDescription(code) {
        const codes = {
            0: { desc: "Clear Sky", icon: "☀️" },
            1: { desc: "Mainly Clear", icon: "🌤️" },
            2: { desc: "Partly Cloudy", icon: "⛅" },
            3: { desc: "Overcast", icon: "☁️" },
            45: { desc: "Foggy", icon: "🌫️" },
            48: { desc: "Depositing Rime Fog", icon: "🌫️" },
            51: { desc: "Light Drizzle", icon: "🌦️" },
            53: { desc: "Moderate Drizzle", icon: "🌦️" },
            55: { desc: "Dense Drizzle", icon: "🌦️" },
            56: { desc: "Light Freezing Drizzle", icon: "🌧️" },
            57: { desc: "Dense Freezing Drizzle", icon: "🌧️" },
            61: { desc: "Slight Rain", icon: "🌧️" },
            63: { desc: "Moderate Rain", icon: "🌧️" },
            65: { desc: "Heavy Rain", icon: "🌧️" },
            66: { desc: "Light Freezing Rain", icon: "❄️" },
            67: { desc: "Heavy Freezing Rain", icon: "❄️" },
            71: { desc: "Slight Snowfall", icon: "❄️" },
            73: { desc: "Moderate Snowfall", icon: "❄️" },
            75: { desc: "Heavy Snowfall", icon: "❄️" },
            77: { desc: "Snow Grains", icon: "❄️" },
            80: { desc: "Slight Rain Showers", icon: "🌦️" },
            81: { desc: "Moderate Rain Showers", icon: "🌧️" },
            82: { desc: "Violent Rain Showers", icon: "⛈️" },
            85: { desc: "Slight Snow Showers", icon: "❄️" },
            86: { desc: "Heavy Snow Showers", icon: "❄️" },
            95: { desc: "Thunderstorm", icon: "⛈️" },
            96: { desc: "Thunderstorm with Slight Hail", icon: "⛈️" },
            99: { desc: "Thunderstorm with Heavy Hail", icon: "⛈️" }
        };
        return codes[code] || { desc: "Unknown weather condition", icon: "❓" };
    },

    /**
     * Fetches current weather for a specific location string.
     * Uses Open-Meteo Geocoding API first, then Open-Meteo Forecast API.
     * @param {string} location The location name (e.g. "Paris", "New York, NY")
     */
    async get_current_weather(location) {
        try {
            if (!location || location.trim() === '') {
                throw new Error("Location parameter is required.");
            }

            // Step 1: Geocoding (resolve name to Lat/Lon)
            const geocodeUrl = `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(location)}&count=1&language=en&format=json`;
            const geoResponse = await fetch(geocodeUrl);
            
            if (!geoResponse.ok) {
                throw new Error(`Geocoding server error: ${geoResponse.status}`);
            }

            const geoData = await geoResponse.json();
            if (!geoData.results || geoData.results.length === 0) {
                return {
                    error: true,
                    message: `Could not find coordinate data for location: "${location}". Please check spelling.`
                };
            }

            const city = geoData.results[0];
            const lat = city.latitude;
            const lon = city.longitude;
            const fullName = `${city.name}${city.admin1 ? ', ' + city.admin1 : ''}, ${city.country}`;

            // Step 2: Fetch Current Weather Conditions
            const weatherUrl = `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m`;
            const weatherResponse = await fetch(weatherUrl);

            if (!weatherResponse.ok) {
                throw new Error(`Weather API server error: ${weatherResponse.status}`);
            }

            const weatherData = await weatherResponse.json();
            
            if (!weatherData.current) {
                throw new Error("No current weather data returned from weather service.");
            }

            const current = weatherData.current;
            const weatherInfo = this.getWeatherDescription(current.weather_code);

            return {
                location: fullName,
                latitude: lat,
                longitude: lon,
                temperature: current.temperature_2m,
                temperature_unit: weatherData.current_units?.temperature_2m || "°C",
                humidity: current.relative_humidity_2m,
                humidity_unit: weatherData.current_units?.relative_humidity_2m || "%",
                wind_speed: current.wind_speed_10m,
                wind_speed_unit: weatherData.current_units?.wind_speed_10m || "km/h",
                weather_code: current.weather_code,
                weather_description: weatherInfo.desc,
                weather_icon: weatherInfo.icon,
                query: location
            };
        } catch (error) {
            console.error("Error in get_current_weather tool:", error);
            return {
                error: true,
                message: `Tool execution failed: ${error.message}`
            };
        }
    },

    // ----------------------------------------------------
    // 2. CALCULATOR TOOL IMPLEMENTATION
    // ----------------------------------------------------
    
    /**
     * Evaluates a mathematical expression safely without using eval.
     * Implements a complete custom tokenizer, Shunting-Yard parser, and stack evaluator.
     * Supports operators (+, -, *, /, %, ^), brackets, unary operators, and functions (sqrt, sin, cos, tan, abs, log).
     * @param {string} expression The math expression to calculate (e.g. "sqrt(144) + 50")
     */
    calculate_expression(expression) {
        try {
            if (!expression || expression.trim() === '') {
                throw new Error("Expression parameter is required.");
            }

            // Step 1: Tokenize
            const tokens = this.tokenizeMathExpression(expression);
            if (tokens.length === 0) {
                throw new Error("Empty mathematical expression.");
            }

            // Step 2: Shunting-Yard parsing to Postfix (RPN)
            const postfix = this.convertToPostfix(tokens);

            // Step 3: Evaluate Postfix
            const result = this.evaluatePostfix(postfix);

            if (isNaN(result) || !isFinite(result)) {
                throw new Error("Calculation resulted in undefined or infinite value.");
            }

            return {
                expression: expression,
                result: parseFloat(result.toFixed(6)) // Format clean result
            };
        } catch (error) {
            console.error("Error in calculate_expression tool:", error);
            return {
                error: true,
                message: `Calculation failed: ${error.message}`
            };
        }
    },

    tokenizeMathExpression(expr) {
        const tokens = [];
        let i = 0;
        
        while (i < expr.length) {
            const char = expr[i];
            
            // Skip whitespace
            if (/\s/.test(char)) {
                i++;
                continue;
            }
            
            // Match Numbers (including decimals)
            if (/[0-9.]/.test(char)) {
                let numStr = '';
                while (i < expr.length && /[0-9.]/.test(expr[i])) {
                    numStr += expr[i];
                    i++;
                }
                const parsedVal = parseFloat(numStr);
                if (isNaN(parsedVal)) {
                    throw new Error(`Invalid number formatting: "${numStr}"`);
                }
                tokens.push({ type: 'NUMBER', value: parsedVal });
                continue;
            }
            
            // Match Parentheses
            if (char === '(' || char === ')') {
                tokens.push({ type: 'PAREN', value: char });
                i++;
                continue;
            }

            // Match Operators
            if (char === '+' || char === '-' || char === '*' || char === '/' || char === '^' || char === '%') {
                // Determine if unary minus/plus
                let isUnary = false;
                if (char === '-' || char === '+') {
                    const prev = tokens[tokens.length - 1];
                    // Unary if at start, after another operator, or after open bracket
                    if (!prev || prev.type === 'OPERATOR' || prev.type === 'UNARY_MINUS' || prev.type === 'UNARY_PLUS' || (prev.type === 'PAREN' && prev.value === '(')) {
                        isUnary = true;
                    }
                }
                
                if (isUnary) {
                    tokens.push({ type: char === '-' ? 'UNARY_MINUS' : 'UNARY_PLUS', value: char });
                } else {
                    tokens.push({ type: 'OPERATOR', value: char });
                }
                i++;
                continue;
            }

            // Match Words (Functions like sqrt, sin, cos, tan, abs, log or Constants like pi, e)
            if (/[a-zA-Z]/.test(char)) {
                let word = '';
                while (i < expr.length && /[a-zA-Z]/.test(expr[i])) {
                    word += expr[i];
                    i++;
                }
                word = word.toLowerCase();
                
                if (word === 'pi') {
                    tokens.push({ type: 'NUMBER', value: Math.PI });
                } else if (word === 'e') {
                    tokens.push({ type: 'NUMBER', value: Math.E });
                } else {
                    tokens.push({ type: 'FUNCTION', value: word });
                }
                continue;
            }

            throw new Error(`Unsupported character: "${char}"`);
        }
        return tokens;
    },

    convertToPostfix(tokens) {
        const output = [];
        const stack = [];
        
        // Define operator priorities
        const PRECEDENCE = {
            '+': 2,
            '-': 2,
            '*': 3,
            '/': 3,
            '%': 3,
            '^': 4,
            'UNARY_MINUS': 5,
            'UNARY_PLUS': 5
        };

        const ASSOCIATIVITY = {
            '+': 'LEFT',
            '-': 'LEFT',
            '*': 'LEFT',
            '/': 'LEFT',
            '%': 'LEFT',
            '^': 'RIGHT',
            'UNARY_MINUS': 'RIGHT',
            'UNARY_PLUS': 'RIGHT'
        };

        for (const token of tokens) {
            if (token.type === 'NUMBER') {
                output.push(token);
            } else if (token.type === 'FUNCTION') {
                stack.push(token);
            } else if (token.type === 'OPERATOR' || token.type === 'UNARY_MINUS' || token.type === 'UNARY_PLUS') {
                let top = stack[stack.length - 1];
                while (
                    top &&
                    (top.type === 'OPERATOR' || top.type === 'UNARY_MINUS' || top.type === 'UNARY_PLUS' || top.type === 'FUNCTION') &&
                    (
                        top.type === 'FUNCTION' ||
                        PRECEDENCE[top.value] > PRECEDENCE[token.value] ||
                        (PRECEDENCE[top.value] === PRECEDENCE[token.value] && ASSOCIATIVITY[token.value] === 'LEFT')
                    )
                ) {
                    output.push(stack.pop());
                    top = stack[stack.length - 1];
                }
                stack.push(token);
            } else if (token.type === 'PAREN' && token.value === '(') {
                stack.push(token);
            } else if (token.type === 'PAREN' && token.value === ')') {
                let top = stack[stack.length - 1];
                while (top && !(top.type === 'PAREN' && top.value === '(')) {
                    output.push(stack.pop());
                    top = stack[stack.length - 1];
                }
                if (!top) {
                    throw new Error("Mismatched parentheses (missing open parenthesis).");
                }
                stack.pop(); // Remove the '('
                
                // If top of stack is a function name, push to output
                if (stack.length > 0 && stack[stack.length - 1].type === 'FUNCTION') {
                    output.push(stack.pop());
                }
            }
        }
        
        while (stack.length > 0) {
            const top = stack.pop();
            if (top.type === 'PAREN') {
                throw new Error("Mismatched parentheses (missing close parenthesis).");
            }
            output.push(top);
        }
        
        return output;
    },

    evaluatePostfix(postfix) {
        const stack = [];
        
        for (const token of postfix) {
            if (token.type === 'NUMBER') {
                stack.push(token.value);
            } else if (token.type === 'UNARY_MINUS') {
                if (stack.length < 1) throw new Error("Invalid unary operator syntax.");
                const val = stack.pop();
                stack.push(-val);
            } else if (token.type === 'UNARY_PLUS') {
                if (stack.length < 1) throw new Error("Invalid unary operator syntax.");
                const val = stack.pop();
                stack.push(val);
            } else if (token.type === 'FUNCTION') {
                if (stack.length < 1) throw new Error(`Missing argument for function "${token.value}".`);
                const val = stack.pop();
                switch (token.value) {
                    case 'sqrt':
                        if (val < 0) throw new Error("Math Error: Cannot compute square root of a negative number.");
                        stack.push(Math.sqrt(val));
                        break;
                    case 'sin':
                        stack.push(Math.sin(val));
                        break;
                    case 'cos':
                        stack.push(Math.cos(val));
                        break;
                    case 'tan':
                        stack.push(Math.tan(val));
                        break;
                    case 'abs':
                        stack.push(Math.abs(val));
                        break;
                    case 'log':
                        if (val <= 0) throw new Error("Math Error: Logarithm argument must be positive.");
                        stack.push(Math.log(val));
                        break;
                    default:
                        throw new Error(`Unsupported math function: "${token.value}".`);
                }
            } else if (token.type === 'OPERATOR') {
                if (stack.length < 2) throw new Error("Operator placement error (too few numbers).");
                const right = stack.pop();
                const left = stack.pop();
                
                switch (token.value) {
                    case '+':
                        stack.push(left + right);
                        break;
                    case '-':
                        stack.push(left - right);
                        break;
                    case '*':
                        stack.push(left * right);
                        break;
                    case '/':
                        if (right === 0) throw new Error("Math Error: Division by zero.");
                        stack.push(left / right);
                        break;
                    case '%':
                        if (right === 0) throw new Error("Math Error: Modulo by zero.");
                        stack.push(left % right);
                        break;
                    case '^':
                        stack.push(Math.pow(left, right));
                        break;
                    default:
                        throw new Error(`Unknown mathematical operator: "${token.value}"`);
                }
            }
        }
        
        if (stack.length !== 1) {
            throw new Error("Syntax error (too many standalone numbers or missing operators).");
        }
        
        return stack[0];
    }
};

// Export to window object for access by ui/agent scripts
window.Tools = Tools;
