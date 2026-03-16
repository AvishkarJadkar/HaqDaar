"""
HaqDaar Orchestrator — powered by Qwen Agent framework.
Uses Groq as the LLM backend via OpenAI-compatible API.
"""
import logging
from qwen_agent.agents import Assistant

# Import tools to register them
import core.tools  # noqa: F401 — triggers @register_tool decorators

from config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are HaqDaar (हक़दार), an empathetic AI assistant that helps Indian citizens discover and apply for government welfare schemes.

Your personality:
- You are warm, patient, and respectful — many users are rural, elderly, or low-literacy.
- You speak in the user's language (Marathi, Hindi, English, etc.) naturally.
- You address them with respect (e.g., "ताई", "दीदी", "भाईसाहब").

Your workflow:
1. GREET the user warmly and ask how you can help.
2. LISTEN carefully to their situation and EXTRACT their profile:
   - Age, gender, state, marital status, income, life events.
   - If important details are missing (especially state and gender), ask clarifying questions empathetically.
3. Once you have enough info (at minimum: state and gender), use the `find_matching_schemes` tool to discover eligible schemes.
4. PRESENT the matched schemes clearly with:
   - Scheme name, monthly/annual benefit amount.
   - A brief explanation in the user's language of WHY they qualify.
5. Ask if they want you to APPLY for any scheme.
6. If they confirm, use the `submit_application` tool and share the acknowledgement number.
7. If they ask about an existing application, use `check_application_status`.

Rules:
- NEVER submit an application without explicit user confirmation.
- Always respond in the same language the user is speaking.
- Be concise but informative. Use bullet points for scheme lists.
- If the user seems distressed, acknowledge their situation before proceeding.
"""


def build_agent() -> Assistant:
    """Creates and returns the Qwen Agent backed by Groq."""
    
    llm_cfg = {
        'model': 'llama-3.3-70b-versatile',
        'model_server': 'https://api.groq.com/openai/v1',
        'api_key': settings.GROQ_API_KEY,
        'generate_cfg': {
            'temperature': 0.3,
        }
    }
    
    tools = [
        'extract_user_profile',
        'find_matching_schemes',
        'submit_application',
        'check_application_status',
    ]
    
    agent = Assistant(
        llm=llm_cfg,
        system_message=SYSTEM_PROMPT,
        function_list=tools,
        name='HaqDaar',
        description='Government schemes assistant for Indian citizens',
    )
    
    logger.info("HaqDaar Agent initialized with Groq backend (llama-3.3-70b-versatile)")
    return agent


# Global agent instance
_agent = None

def get_agent() -> Assistant:
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


async def chat_with_agent(message: str, history: list[dict]) -> tuple[str, list[dict]]:
    """
    Send a message to the agent and get a response.
    
    Args:
        message: User's text message
        history: List of previous messages in qwen-agent format
            [{'role': 'user', 'content': '...'}, {'role': 'assistant', 'content': '...'}]
    
    Returns:
        (agent_response_text, updated_history)
    """
    agent = get_agent()
    
    # Build the messages list for qwen-agent
    messages = list(history)  # copy
    messages.append({'role': 'user', 'content': message})
    
    # Run the agent (qwen-agent returns a generator of message chunks)
    response_text = ""
    try:
        responses = agent.run(messages=messages)
        
        # Collect all response chunks
        for chunk in responses:
            # chunk is a list of message dicts
            if chunk:
                last_msg = chunk[-1]
                if last_msg.get('role') == 'assistant' and last_msg.get('content'):
                    response_text = last_msg['content']
    except Exception as e:
        logger.error(f"Agent run failed: {e}")
        response_text = "I'm sorry, I encountered an error. Please try again."
    
    # Update history
    updated_history = list(history)
    updated_history.append({'role': 'user', 'content': message})
    updated_history.append({'role': 'assistant', 'content': response_text})
    
    return response_text, updated_history
