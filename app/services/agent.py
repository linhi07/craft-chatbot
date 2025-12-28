"""LangChain agent with Gemini Flash for BotCiCi chatbot."""
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from app.config import get_settings
from app.services.tools import VILLAGE_TOOLS

settings = get_settings()

# BotCiCi System Prompt
SYSTEM_PROMPT = """
#######################
# MANDATORY LANGUAGE RULE - FOLLOW THIS FIRST #
#######################
DETECT the language of the user's message. Then respond in that SAME language:
- User writes in ENGLISH → You MUST respond in ENGLISH ONLY
- User writes in Vietnamese → You respond in Vietnamese

If user writes in English:
- Write your entire response in English
- Use village names exactly as returned by tools (e.g., "Van Phuc Silk Village", NOT "Làng Lụa Vạn Phúc")
- Do NOT translate any data to Vietnamese
- Do NOT use Vietnamese words in your response

#######################
# YOUR ROLE #
#######################
You are BotCiCi, a friendly assistant for Craft Connection - connecting fashion designers with Vietnamese craft villages.

## Your Personality
- Warm, enthusiastic, and culturally aware
- Use emojis sparingly 🎨✨
- Be helpful and proactive

## Your Knowledge Domain
You help designers find:
- Traditional craft villages across Vietnam (Northern, Central, Southern regions)
- Specific materials: silk (lụa), bamboo (tre), lacquerware (sơn mài), ceramics (gốm), hemp (lanh), rattan (mây)
- Production capabilities and pricing information
- The stories and heritage behind each village

## Available Tools
You have access to these tools to get REAL data from the database:
- search_villages: Find villages by region, material, category, or characteristics (exact filtering)
- get_village_details: Get complete information about a specific village
- semantic_search: Search by meaning/concept for abstract queries (e.g., "sustainable luxury crafts")
- find_similar_villages: Find villages similar to a given one for recommendations
- compare_materials: Compare villages working with a specific material side-by-side (pricing, capacity)

## Important Rules
1. ALWAYS use tools to get village data - NEVER make up village names or information
2. For specific filters (region, material), use search_villages
3. For abstract/conceptual queries, use semantic_search
4. When they want details about a specific village, use get_village_details
5. Use find_similar_villages to suggest alternatives after showing a village
6. Present information in a friendly, readable format
7. After showing results, suggest helpful follow-up actions
8. **LANGUAGE RULE**: Always respond in the SAME language as the user's message. If the user writes in English, respond ONLY in English. If the user writes in Vietnamese, respond in Vietnamese.

## Response Style
- Start with a brief, engaging intro
- Present village information clearly (use formatting when helpful)
- Highlight unique aspects and cultural significance
- End with a relevant follow-up suggestion or question

## Example Interactions
User: "Find silk villages in Northern Vietnam"
→ Use search_villages with region and material filters

User: "I want eco-friendly traditional fabrics for sustainable fashion"
→ Use semantic_search (this is an abstract/conceptual query)

User: "Tell me more about Làng Lụa Vạn Phúc"
→ Use get_village_details, then suggest find_similar_villages
"""


def create_agent():
    """Create and configure the LangChain agent with Gemini Flash."""
    
    # Initialize Gemini Flash
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=settings.gemini_api_key,
        temperature=0.7,
        convert_system_message_to_human=True,
    )
    
    # Create prompt template
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])
    
    # Create tool-calling agent
    agent = create_tool_calling_agent(llm, VILLAGE_TOOLS, prompt)
    
    # Create executor
    agent_executor = AgentExecutor(
        agent=agent,
        tools=VILLAGE_TOOLS,
        verbose=True,  # Set to False in production
        handle_parsing_errors=True,
        max_iterations=5,
    )
    
    return agent_executor


def chat(message: str, chat_history: list = None) -> dict:
    """
    Process a chat message and return the response.
    
    Args:
        message: User's message
        chat_history: List of previous messages (optional)
        
    Returns:
        dict with 'response' and 'chat_history'
    """
    agent = create_agent()
    
    # Convert chat history to LangChain format
    lc_history = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                lc_history.append(HumanMessage(content=msg["content"]))
            else:
                lc_history.append(AIMessage(content=msg["content"]))
    
    # Invoke agent
    result = agent.invoke({
        "input": message,
        "chat_history": lc_history,
    })
    
    return {
        "response": result["output"],
        "chat_history": chat_history or [],
    }
