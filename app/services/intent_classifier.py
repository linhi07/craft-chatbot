"""Intent classification and entity extraction for chatbot queries."""
from typing import Optional, List
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from app.config import get_settings
from app.services.vietnamese_nlp import get_vietnamese_nlp
import json

settings = get_settings()


class ExtractedInfo(BaseModel):
    """Structured information extracted from user query."""
    product_type: Optional[str] = Field(None, description="Type of product: bag, scarf, dress, home_decor, textile, accessory")
    style: Optional[List[str]] = Field(None, description="Style/aesthetic: boho, minimalist, vintage, modern, traditional, ethnic, luxury")
    material: Optional[List[str]] = Field(None, description="Material preference: silk, bamboo, hemp, rattan, cotton, lacquer, ceramic, wood")
    region: Optional[str] = Field(None, description="Region preference: NORTHERN_VIETNAM, CENTRAL_VIETNAM, SOUTHERN_VIETNAM")
    market_segment: Optional[str] = Field(None, description="Budget/market: LUXURY, AFFORDABLE, EXPORT_ORIENTED")
    characteristics: Optional[List[str]] = Field(None, description="Product characteristics: HANDWOVEN, NATURAL_DYED, ECO_FRIENDLY, MACHINE_MADE")
    color_preference: Optional[str] = Field(None, description="Color or color family mentioned")
    quantity_intent: Optional[str] = Field(None, description="Scale: bulk, sample, custom_order, small_batch")


class IntentResult(BaseModel):
    """Result of intent classification and entity extraction."""
    intent: str = Field(..., description="RECOMMENDATION, INFORMATION, COMPARISON, GENERAL_CHAT")
    confidence: float = Field(..., description="Confidence score 0.0-1.0")
    extracted_info: ExtractedInfo = Field(default_factory=ExtractedInfo)
    reasoning: str = Field(..., description="Brief explanation of classification")
    original_query: str = Field(..., description="Original user query")


# Vietnamese to English mapping for common terms
VIETNAMESE_MAPPINGS = {
    "product_types": {
        "túi xách": "bag",
        "túi": "bag",
        "cặp": "bag",
        "balo": "backpack",
        "khăn": "scarf",
        "khăn quàng": "scarf",
        "khăn choàng": "shawl",
        "váy": "dress",
        "áo": "shirt",
        "đầm": "dress",
        "quần": "pants",
        "đồ trang trí": "home_decor",
        "trang trí": "decoration",
        "nội thất": "furniture",
        "vải": "textile",
        "vật liệu": "material",
        "nguyên liệu": "raw_material",
    },
    "styles": {
        "boho": "boho",
        "bohemian": "boho",
        "tự do": "boho",
        "tối giản": "minimalist",
        "đơn giản": "minimalist",
        "cổ điển": "vintage",
        "retro": "vintage",
        "hiện đại": "modern",
        "đương đại": "modern",
        "truyền thống": "traditional",
        "dân gian": "traditional",
        "dân tộc": "ethnic",
        "sang trọng": "luxury",
        "cao cấp": "luxury",
    },
    "materials": {
        "lụa": "silk",
        "tơ tằm": "silk",
        "tre": "bamboo",
        "lanh": "hemp",
        "gai": "hemp",
        "mây": "rattan",
        "song": "rattan",
        "bông": "cotton",
        "sơn mài": "lacquer",
        "gốm": "ceramic",
        "sứ": "ceramic",
        "gỗ": "wood",
    },
    "regions": {
        "bắc": "NORTHERN_VIETNAM",
        "miền bắc": "NORTHERN_VIETNAM",
        "hà nội": "NORTHERN_VIETNAM",
        "trung": "CENTRAL_VIETNAM",
        "miền trung": "CENTRAL_VIETNAM",
        "huế": "CENTRAL_VIETNAM",
        "nam": "SOUTHERN_VIETNAM",
        "miền nam": "SOUTHERN_VIETNAM",
        "sài gòn": "SOUTHERN_VIETNAM",
    },
    "characteristics": {
        "thủ công": "HANDWOVEN",
        "dệt tay": "HANDWOVEN",
        "làm tay": "HANDWOVEN",
        "nhuộm tự nhiên": "NATURAL_DYED",
        "thân thiện môi trường": "ECO_FRIENDLY",
        "bền vững": "ECO_FRIENDLY",
        "sinh thái": "ECO_FRIENDLY",
        "máy móc": "MACHINE_MADE",
    }
}


INTENT_CLASSIFICATION_PROMPT = """You are an expert at understanding user intent for a craft village chatbot.

Analyze the user's query and classify it into ONE of these intents:

1. **RECOMMENDATION** - User wants suggestions, ideas, or to find villages
   Examples: "I need silk villages", "tìm làng nghề boho", "suggest eco-friendly crafts"
   
2. **INFORMATION** - User wants details about a specific village/topic
   Examples: "Tell me about Vạn Phúc", "what is silk weaving", "history of bamboo crafts"
   
3. **COMPARISON** - User wants to compare villages or options
   Examples: "compare silk vs hemp", "which is better", "differences between these villages"
   
4. **GENERAL_CHAT** - General conversation, greetings, unclear intent
   Examples: "hello", "thank you", "how are you"

Also extract relevant information from the query:
- Product type (bag, scarf, textile, home_decor, etc.)
- Style preferences (boho, minimalist, traditional, modern, etc.)
- Material preferences (silk, bamboo, hemp, etc.)
- Region (Northern, Central, Southern Vietnam)
- Characteristics (handwoven, eco-friendly, natural dyed, etc.)

User Query: {query}

Provide a JSON response with:
- intent: The classified intent
- confidence: 0.0-1.0 score
- extracted_info: Object with extracted entities
- reasoning: Brief explanation

Response:"""


async def classify_intent(user_message: str) -> IntentResult:
    """
    Classify user intent and extract relevant information.
    
    Args:
        user_message: User's input message
        
    Returns:
        IntentResult with intent, confidence, and extracted information
    """
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash-exp",
        google_api_key=settings.gemini_api_key,
        temperature=0.1,  # Low temperature for consistent classification
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", INTENT_CLASSIFICATION_PROMPT),
    ])
    
    chain = prompt | llm
    
    try:
        response = await chain.ainvoke({"query": user_message})
        content = response.content
        
        # Try to parse JSON from response
        # Gemini might wrap it in markdown code blocks
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        result_dict = json.loads(content)
        
        # Create IntentResult from parsed JSON
        intent_result = IntentResult(
            intent=result_dict.get("intent", "GENERAL_CHAT"),
            confidence=float(result_dict.get("confidence", 0.5)),
            extracted_info=ExtractedInfo(**result_dict.get("extracted_info", {})),
            reasoning=result_dict.get("reasoning", ""),
            original_query=user_message
        )
        
        return intent_result
        
    except Exception as e:
        # Fallback to simple keyword-based classification
        return _fallback_classification(user_message)


def _fallback_classification(user_message: str) -> IntentResult:
    """
    Fallback classification using enhanced Vietnamese NLP.
    Used when LLM classification fails.
    """
    nlp = get_vietnamese_nlp()
    
    # Use pattern-based intent detection
    pattern_intent = nlp.detect_intent_pattern(user_message)
    
    query_lower = user_message.lower()
    
    # Enhanced keyword-based intent detection
    recommendation_keywords = ["tìm", "find", "search", "suggest", "gợi ý", "muốn", "cần", "làm", "make", "show"]
    information_keywords = ["là gì", "what is", "tell me", "thông tin", "chi tiết", "details", "giới thiệu", "about"]
    comparison_keywords = ["so sánh", "compare", "khác nhau", "difference", "better", "tốt hơn", "vs", "versus"]
    
    intent = "GENERAL_CHAT"
    confidence = 0.5
    
    # Use pattern intent if detected
    if pattern_intent:
        intent = pattern_intent.upper()
        confidence = 0.8
    # Otherwise use keywords
    elif any(kw in query_lower for kw in recommendation_keywords):
        intent = "RECOMMENDATION"
        confidence = 0.7
    elif any(kw in query_lower for kw in information_keywords):
        intent = "INFORMATION"
        confidence = 0.7
    elif any(kw in query_lower for kw in comparison_keywords):
        intent = "COMPARISON"
        confidence = 0.7
    
    # Extract entities using enhanced NLP
    extracted_info = _extract_entities_fallback(user_message)
    
    return IntentResult(
        intent=intent,
        confidence=confidence,
        extracted_info=extracted_info,
        reasoning=f"Fallback classification using Vietnamese NLP patterns",
        original_query=user_message
    )


def _extract_entities_fallback(text: str) -> ExtractedInfo:
    """
    Extract entities using enhanced Vietnamese NLP as fallback.
    """
    # Use enhanced Vietnamese NLP module
    nlp = get_vietnamese_nlp()
    entities = nlp.extract_all_entities(text)
    
    extracted = ExtractedInfo()
    
    # Map NLP results to ExtractedInfo
    if entities["product_types"]:
        extracted.product_type = entities["product_types"][0]  # Take first match
    
    if entities["styles"]:
        extracted.style = entities["styles"]
    
    if entities["materials"]:
        extracted.material = entities["materials"]
    
    if entities["region"]:
        extracted.region = entities["region"]
    
    if entities["characteristics"]:
        extracted.characteristics = entities["characteristics"]
    
    if entities["market_segment"]:
        extracted.market_segment = entities["market_segment"]
    
    return extracted


def format_intent_summary(intent_result: IntentResult) -> str:
    """
    Format intent result into a human-readable summary.
    Useful for debugging and logging.
    """
    summary = f"Intent: {intent_result.intent} ({intent_result.confidence:.2f})\n"
    summary += f"Reasoning: {intent_result.reasoning}\n"
    
    if intent_result.extracted_info.product_type:
        summary += f"Product: {intent_result.extracted_info.product_type}\n"
    if intent_result.extracted_info.style:
        summary += f"Style: {', '.join(intent_result.extracted_info.style)}\n"
    if intent_result.extracted_info.material:
        summary += f"Material: {', '.join(intent_result.extracted_info.material)}\n"
    if intent_result.extracted_info.region:
        summary += f"Region: {intent_result.extracted_info.region}\n"
    if intent_result.extracted_info.characteristics:
        summary += f"Characteristics: {', '.join(intent_result.extracted_info.characteristics)}\n"
    
    return summary
