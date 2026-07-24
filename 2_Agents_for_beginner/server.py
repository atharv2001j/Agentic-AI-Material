import json
import re
import math
import urllib.request
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler

# ----------------------------------------------------------------------
# 1. WEATHER TOOL IMPLEMENTATION
# ----------------------------------------------------------------------

def get_weather_description(code):
    codes = {
        0: {"desc": "Clear Sky", "icon": "☀️"},
        1: {"desc": "Mainly Clear", "icon": "🌤️"},
        2: {"desc": "Partly Cloudy", "icon": "⛅"},
        3: {"desc": "Overcast", "icon": "☁️"},
        45: {"desc": "Foggy", "icon": "🌫️"},
        48: {"desc": "Depositing Rime Fog", "icon": "🌫️"},
        51: {"desc": "Light Drizzle", "icon": "🌦️"},
        53: {"desc": "Moderate Drizzle", "icon": "🌦️"},
        55: {"desc": "Dense Drizzle", "icon": "🌦️"},
        56: {"desc": "Light Freezing Drizzle", "icon": "🌧️"},
        57: {"desc": "Dense Freezing Drizzle", "icon": "🌧️"},
        61: {"desc": "Slight Rain", "icon": "🌧️"},
        63: {"desc": "Moderate Rain", "icon": "🌧️"},
        65: {"desc": "Heavy Rain", "icon": "🌧️"},
        66: {"desc": "Light Freezing Rain", "icon": "❄️"},
        67: {"desc": "Heavy Freezing Rain", "icon": "❄️"},
        71: {"desc": "Slight Snowfall", "icon": "❄️"},
        73: {"desc": "Moderate Snowfall", "icon": "❄️"},
        75: {"desc": "Heavy Snowfall", "icon": "❄️"},
        77: {"desc": "Snow Grains", "icon": "❄️"},
        80: {"desc": "Slight Rain Showers", "icon": "🌦️"},
        81: {"desc": "Moderate Rain Showers", "icon": "🌧️"},
        82: {"desc": "Violent Rain Showers", "icon": "⛈️"},
        85: {"desc": "Slight Snow Showers", "icon": "❄️"},
        86: {"desc": "Heavy Snow Showers", "icon": "❄️"},
        95: {"desc": "Thunderstorm", "icon": "⛈️"},
        96: {"desc": "Thunderstorm with Slight Hail", "icon": "⛈️"},
        99: {"desc": "Thunderstorm with Heavy Hail", "icon": "⛈️"}
    }
    return codes.get(code, {"desc": "Unknown weather condition", "icon": "❓"})

def get_current_weather(location):
    try:
        if not location or not location.strip():
            return {"error": True, "message": "Location parameter is empty."}
            
        # Step 1: Geocoding (resolve name to Lat/Lon)
        geocode_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(location)}&count=1&language=en&format=json"
        req = urllib.request.Request(geocode_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as res:
            geo_data = json.loads(res.read().decode('utf-8'))
            
        # Fallback: Open-Meteo geocoding database parses single names better than hierarchical names.
        # If "Baner, Pune" fails, fallback to searching for "Baner" (the first part before the comma).
        if (not geo_data.get('results')) and (',' in location):
            first_part = location.split(',')[0].strip()
            if first_part:
                geocode_url = f"https://geocoding-api.open-meteo.com/v1/search?name={urllib.parse.quote(first_part)}&count=1&language=en&format=json"
                req = urllib.request.Request(geocode_url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req) as res:
                    geo_data = json.loads(res.read().decode('utf-8'))

        if not geo_data.get('results'):
            return {
                "error": True,
                "message": f"Could not find coordinate data for location: '{location}'. Please check spelling."
            }
            
        city = geo_data['results'][0]
        lat = city['latitude']
        lon = city['longitude']
        full_name = f"{city['name']}{', ' + city['admin1'] if city.get('admin1') else ''}, {city['country']}"
        
        # Step 2: Fetch weather conditions
        weather_url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m"
        req_w = urllib.request.Request(weather_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req_w) as res_w:
            weather_data = json.loads(res_w.read().decode('utf-8'))
            
        if 'current' not in weather_data:
            return {"error": True, "message": "No weather data returned from service."}
            
        current = weather_data['current']
        units = weather_data.get('current_units', {})
        
        w_code = current['weather_code']
        weather_info = get_weather_description(w_code)
        
        return {
            "location": full_name,
            "latitude": lat,
            "longitude": lon,
            "temperature": current['temperature_2m'],
            "temperature_unit": units.get('temperature_2m', '°C'),
            "humidity": current['relative_humidity_2m'],
            "humidity_unit": units.get('relative_humidity_2m', '%'),
            "wind_speed": current['wind_speed_10m'],
            "wind_speed_unit": units.get('wind_speed_10m', 'km/h'),
            "weather_code": w_code,
            "weather_description": weather_info['desc'],
            "weather_icon": weather_info['icon'],
            "query": location
        }
    except Exception as e:
        return {"error": True, "message": f"Weather API error: {str(e)}"}

# ----------------------------------------------------------------------
# 2. CALCULATOR TOOL IMPLEMENTATION (Safe Custom Parser)
# ----------------------------------------------------------------------

# Operator Precedence values: Higher numbers dictate operators that must be evaluated first.
# E.g. exponentiation (5) or multiplication (3) takes precedence over addition (2).
PRECEDENCE = {
    '+': 2, '-': 2,
    '*': 3, '/': 3, '%': 3,
    '^': 4,
    'UNARY_MINUS': 5, 'UNARY_PLUS': 5
}

# Associativity dictates evaluation direction for operations with equal precedence:
# LEFT: left-to-right (e.g. 10 - 5 - 2 is computed as (10 - 5) - 2)
# RIGHT: right-to-left (e.g. 2 ^ 3 ^ 2 is computed as 2 ^ (3 ^ 2))
ASSOCIATIVITY = {
    '+': 'LEFT', '-': 'LEFT',
    '*': 'LEFT', '/': 'LEFT', '%': 'LEFT',
    '^': 'RIGHT',
    'UNARY_MINUS': 'RIGHT', 'UNARY_PLUS': 'RIGHT'
}

def tokenize_expression(expr):
    """
    Scans the mathematical formula string and extracts tokens such as
    numbers, operators, parentheses, or math functions using a Regular Expression.
    """
    tokens = []
    # Combined regex pattern matching groups:
    # 1. Decimal or integer numbers
    # 2. Left parenthesis
    # 3. Right parenthesis
    # 4. Standard mathematical operators
    # 5. Words (alphabetic characters) like functions (sqrt, sin) or constants (pi, e)
    pattern = re.compile(r'\s*(?:([0-9]+(?:\.[0-9]+)?)|(\()|(\))|(\^|\%|\+|\-|\*|\/)|([a-zA-Z]+))')
    
    pos = 0
    while pos < len(expr):
        match = pattern.match(expr, pos)
        if not match:
            # Skip whitespace characters
            if expr[pos].isspace():
                pos += 1
                continue
            raise ValueError(f"Unsupported character: '{expr[pos]}'")
            
        num, lparen, rparen, op, word = match.groups()
        if num is not None:
            # Tokenize float values
            tokens.append(('NUMBER', float(num)))
        elif lparen is not None:
            # Tokenize opening brackets
            tokens.append(('PAREN', '('))
        elif rparen is not None:
            # Tokenize closing brackets
            tokens.append(('PAREN', ')'))
        elif op is not None:
            # Distinguish binary operators (+, -) from unary prefixes (+5, -12)
            is_unary = False
            if op in ('-', '+'):
                prev = tokens[-1] if tokens else None
                # If there's no preceding token, or the preceding token is an operator or open parenthesis,
                # then this operator is acting as a unary prefix
                if not prev or prev[0] == 'OPERATOR' or prev[0] in ('UNARY_MINUS', 'UNARY_PLUS') or (prev[0] == 'PAREN' and prev[1] == '('):
                    is_unary = True
            
            if is_unary:
                tokens.append(('UNARY_MINUS' if op == '-' else 'UNARY_PLUS', op))
            else:
                tokens.append(('OPERATOR', op))
        elif word is not None:
            w_lower = word.lower()
            # Resolve math constant aliases directly to numbers
            if w_lower == 'pi':
                tokens.append(('NUMBER', math.pi))
            elif w_lower == 'e':
                tokens.append(('NUMBER', math.e))
            else:
                tokens.append(('FUNCTION', w_lower))
                
        pos = match.end()
    return tokens

def shunting_yard(tokens):
    """
    Implements Dijkstra's Shunting-Yard algorithm to parse Infix tokens
    (e.g., 3 + 4 * 2) into Postfix/RPN tokens (e.g., 3 4 2 * +).
    This structure eliminates the need to parse parenthesis hierarchies during evaluation.
    """
    output = []  # Final postfix token queue
    stack = []   # Temporary operator stack
    
    for token_type, value in tokens:
        if token_type == 'NUMBER':
            # Numbers are immediately routed to the output queue
            output.append((token_type, value))
        elif token_type == 'FUNCTION':
            # Function names (e.g. sqrt) are pushed to the operator stack
            stack.append((token_type, value))
        elif token_type in ('OPERATOR', 'UNARY_MINUS', 'UNARY_PLUS'):
            # While the stack has operators with higher priority, pop them off to output
            while stack and (stack[-1][0] in ('OPERATOR', 'UNARY_MINUS', 'UNARY_PLUS', 'FUNCTION')):
                top_type, top_val = stack[-1]
                if top_type == 'FUNCTION':
                    # Functions take precedence over binary operators
                    output.append(stack.pop())
                elif PRECEDENCE[top_val] > PRECEDENCE[value]:
                    output.append(stack.pop())
                elif PRECEDENCE[top_val] == PRECEDENCE[value] and ASSOCIATIVITY[value] == 'LEFT':
                    # If same precedence, evaluate left-to-right (pop off preceding operations)
                    output.append(stack.pop())
                else:
                    break
            stack.append((token_type, value))
        elif token_type == 'PAREN' and value == '(':
            # Opening parenthesis are pushed to the stack as boundary markers
            stack.append((token_type, value))
        elif token_type == 'PAREN' and value == ')':
            # Closing parenthesis pops operators to output until the matching '(' is found
            while stack and not (stack[-1][0] == 'PAREN' and stack[-1][1] == '('):
                output.append(stack.pop())
            if not stack:
                raise ValueError("Mismatched parentheses (missing open parenthesis).")
            stack.pop() # Remove the open parenthesis '(' from stack
            
            # If a function call preceded the open parenthesis (e.g. sqrt(...)), pop it to output
            if stack and stack[-1][0] == 'FUNCTION':
                output.append(stack.pop())
                
    # Pop any remaining operators left on the stack to the output
    while stack:
        top = stack.pop()
        if top[0] == 'PAREN':
            raise ValueError("Mismatched parentheses (missing close parenthesis).")
        output.append(top)
    return output

def evaluate_postfix(postfix):
    """
    Evaluates a list of postfix tokens using a stack.
    Processes operands and operators sequentially, returning a single numerical value.
    """
    stack = []  # Evaluation value stack
    for token_type, value in postfix:
        if token_type == 'NUMBER':
            # Numbers are pushed to the evaluation stack
            stack.append(value)
        elif token_type == 'UNARY_MINUS':
            # Pops one value and pushes its negative equivalent
            if len(stack) < 1: raise ValueError("Unary minus syntax error.")
            stack.append(-stack.pop())
        elif token_type == 'UNARY_PLUS':
            # Unary plus does not change the sign of the value
            if len(stack) < 1: raise ValueError("Unary plus syntax error.")
            stack.append(stack.pop())
        elif token_type == 'FUNCTION':
            # Functions pop one value and execute math library formulas
            if len(stack) < 1: raise ValueError(f"Missing parameter for function '{value}'.")
            val = stack.pop()
            if value == 'sqrt':
                if val < 0: raise ValueError("Math Error: Cannot compute square root of negative number.")
                stack.append(math.sqrt(val))
            elif value == 'sin': stack.append(math.sin(val))
            elif value == 'cos': stack.append(math.cos(val))
            elif value == 'tan': stack.append(math.tan(val))
            elif value == 'abs': stack.append(abs(val))
            elif value == 'log':
                if val <= 0: raise ValueError("Math Error: Logarithm argument must be positive.")
                stack.append(math.log(val))
            else:
                raise ValueError(f"Unsupported math function: '{value}'")
        elif token_type == 'OPERATOR':
            # Binary operators pop two values (right-operand first, then left-operand)
            if len(stack) < 2: raise ValueError("Operator placement syntax error.")
            right = stack.pop()
            left = stack.pop()
            if value == '+': stack.append(left + right)
            elif value == '-': stack.append(left - right)
            elif value == '*': stack.append(left * right)
            elif value == '/':
                if right == 0: raise ValueError("Math Error: Division by zero.")
                stack.append(left / right)
            elif value == '%':
                if right == 0: raise ValueError("Math Error: Modulo by zero.")
                stack.append(left % right)
            elif value == '^':
                stack.append(math.pow(left, right))
                
    # If the postfix expression is valid, there should only be one result value remaining
    if len(stack) != 1:
        raise ValueError("Mathematical syntax error.")
    return stack[0]

# ----------------------------------------------------------------------
# 3. AGENT CYCLE & GEMINI REST ORCHESTRATION
# ----------------------------------------------------------------------

SYSTEM_INSTRUCTION = {
    "parts": [{
        "text": "You are Aether, a premium AI Agent with access to two tools: `get_current_weather` and `calculate_expression`. "
                "Your primary role is to answer questions by calling these tools when needed. "
                "If the user asks about the weather in a location, you MUST call `get_current_weather`. "
                "If the user asks to solve mathematical questions or formulas, you MUST call `calculate_expression`. "
                "Be systematic. If a query requires multiple steps, execute the tool calls sequentially one after another. "
                "Explain your working clearly, and base your final response strictly on the tool outputs. "
                "Keep answers concise and informative."
    }]
}

TOOLS_SCHEMA = [{
    "functionDeclarations": [
        {
            "name": "get_current_weather",
            "description": "Retrieve real-time current weather details for a given location, city, state, or country. Returns temperature, humidity, windspeed, and weather conditions.",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "location": {
                        "type": "STRING",
                        "description": "The location query (e.g., 'Tokyo', 'London, UK', 'Austin, Texas')."
                    }
                },
                "required": ["location"]
            }
        },
        {
            "name": "calculate_expression",
            "description": "Safely calculate mathematical expressions containing basic operators (+, -, *, /, %, ^), parenthesis, numbers, and functions (sqrt, sin, cos, tan, abs, log, e, pi). Expression must be a raw formula (e.g. 'sqrt(16) * 5' or '(12 + 18) / 3').",
            "parameters": {
                "type": "OBJECT",
                "properties": {
                    "expression": {
                        "type": "STRING",
                        "description": "The raw math formula to calculate."
                    }
                },
                "required": ["expression"]
            }
        }
    ]
}]

def validate_api_key(api_key):
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={api_key}"
        payload = {
            "contents": [{"role": "user", "parts": [{"text": "ping"}]}]
        }
        headers = {"Content-Type": "application/json"}
        req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method="POST")
        with urllib.request.urlopen(req) as res:
            return res.status == 200
    except Exception as e:
        print("API Key validation failed:", e)
        return False

def call_gemini_api(history, api_key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent?key={api_key}"
    payload = {
        "contents": history,
        "tools": TOOLS_SCHEMA,
        "systemInstruction": SYSTEM_INSTRUCTION
    }
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=json.dumps(payload).encode('utf-8'), headers=headers, method="POST")
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read().decode('utf-8'))

def run_chat_loop(handler, message, history, api_key):
    trace = []
    widgets = []
    
    # Push new user prompt to history
    user_turn = {
        "role": "user",
        "parts": [{"text": message}]
    }
    history.append(user_turn)
    
    loop_count = 0
    max_loops = 6
    
    try:
        while loop_count < max_loops:
            loop_count += 1
            trace.append({"type": "system", "text": f"[SYSTEM] Processing turn {loop_count}..."})
            trace.append({"type": "gemini", "text": "[GEMINI] Analyzing history and context..."})
            
            response_data = call_gemini_api(history, api_key)
            candidates = response_data.get('candidates', [])
            if not candidates:
                raise ValueError("Invalid API response (no candidates received).")
                
            model_message = candidates[0].get('content', {})
            parts = model_message.get('parts', [])
            
            # Save Gemini response to history
            history.append(model_message)
            
            # Look for function calls
            function_calls = [p.get('functionCall') for p in parts if p.get('functionCall')]
            
            if function_calls:
                call = function_calls[0]
                tool_name = call.get('name')
                tool_args = call.get('args', {})
                
                trace.append({
                    "type": "tool",
                    "text": f"[CALLING TOOL] `{tool_name}` with parameters: {json.dumps(tool_args)}"
                })
                
                # Execute tool
                if tool_name == "get_current_weather":
                    location = tool_args.get("location")
                    tool_result = get_current_weather(location)
                elif tool_name == "calculate_expression":
                    expression = tool_args.get("expression")
                    try:
                        tokens = tokenize_expression(expression)
                        postfix = shunting_yard(tokens)
                        result = evaluate_postfix(postfix)
                        tool_result = {
                            "expression": expression,
                            "result": float(round(result, 6))
                        }
                    except Exception as calc_err:
                        tool_result = {
                            "error": True,
                            "message": f"Calculation failed: {str(calc_err)}"
                        }
                else:
                    tool_result = {
                        "error": True,
                        "message": f"Tool '{tool_name}' not registered on server."
                    }
                    
                trace.append({
                    "type": "result",
                    "text": f"[TOOL RESULT] {json.dumps(tool_result)}"
                })
                
                # Save visual event payload
                widgets.append({
                    "toolName": tool_name,
                    "args": tool_args,
                    "result": tool_result
                })
                
                # Append function response to history (Gemini REST demands role: "user")
                function_response_turn = {
                    "role": "user",
                    "parts": [{
                        "functionResponse": {
                            "name": tool_name,
                            "response": { "result": tool_result }
                        }
                    }]
                }
                history.append(function_response_turn)
                continue
                
            # If no function calls, it's final text answer
            text_part = next((p.get('text') for p in parts if p.get('text')), None)
            final_answer = text_part if text_part else "Calculations completed, but no written description was returned."
            
            trace.append({"type": "system", "text": "[SYSTEM] Final response retrieved successfully."})
            
            handler.send_json_response(200, {
                "answer": final_answer,
                "trace": trace,
                "widgets": widgets,
                "history": history
            })
            return
            
        raise ValueError("Agent exceeded execution recursion limits.")
    except Exception as e:
        trace.append({"type": "error", "text": f"[ERROR] {str(e)}"})
        handler.send_json_response(500, {
            "error": str(e),
            "trace": trace
        })

# ----------------------------------------------------------------------
# 4. HTTP REQUEST HANDLER
# ----------------------------------------------------------------------

class AgentRequestHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS, GET")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()

    def do_POST(self):
        # Extract API key from authorization header
        auth_header = self.headers.get('Authorization', '')
        api_key = ''
        if auth_header.startswith('Bearer '):
            api_key = auth_header[7:].strip()
            
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        req_body = {}
        if content_length > 0:
            try:
                req_body = json.loads(post_data.decode('utf-8'))
            except Exception:
                self.send_json_response(400, {"error": "Malformed JSON payload."})
                return
            
        if self.path == '/api/validate':
            # Fast endpoint to test if API key is authentic
            valid = validate_api_key(api_key)
            self.send_json_response(200, {"valid": valid})
            return
            
        elif self.path == '/api/chat':
            message = req_body.get("message")
            history = req_body.get("history", [])
            
            if not message:
                self.send_json_response(400, {"error": "Missing 'message' string parameter."})
                return
            if not api_key:
                self.send_json_response(400, {"error": "Missing Gemini API key."})
                return
                
            run_chat_loop(self, message, history, api_key)
            return
        else:
            self.send_json_response(404, {"error": "Endpoint not found."})

    def send_json_response(self, status, data):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

def run(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, AgentRequestHandler)
    print(f"Aether Python Backend running on port {port}...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()

if __name__ == '__main__':
    run()
