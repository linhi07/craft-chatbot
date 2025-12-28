"""Chat API endpoints with conversation memory."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any, Literal
import uuid
from app.services.agent import chat
from app.services.memory import get_memory
from app.services.intent_classifier import classify_intent, IntentResult, ExtractedInfo
from app.services.recommendation_engine import get_recommendation_engine, VillageRecommendation
from app.services.action_handler import (
    get_action_handler, 
    ActionRequest, 
    ActionResponse as ActionHandlerResponse,
    NavigationResult
)
from app.services.conversation_state import get_state_tracker
from app.services.followup_handler import get_followup_handler

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str
    session_id: Optional[str] = None
    user_id: Optional[int] = None


class SuggestedQuestion(BaseModel):
    """Suggested follow-up question."""
    text: str
    category: str  # "explore", "compare", "details"


class NavigationHint(BaseModel):
    """Hint for frontend navigation."""
    action: Literal["none", "show_recommendations", "show_village_detail", "show_comparison"]
    params: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """Enhanced response model for chat endpoint."""
    message_type: Literal["chat", "recommendation", "information", "comparison"] = "chat"
    response: str
    session_id: str
    intent: Optional[str] = None
    confidence: Optional[float] = None
    extracted_info: Optional[Dict[str, Any]] = None
    recommendations: Optional[List[VillageRecommendation]] = None
    suggested_questions: Optional[List[SuggestedQuestion]] = None
    navigation: Optional[NavigationHint] = None


class ChatHistoryItem(BaseModel):
    """Single message in chat history."""
    role: str
    content: str


class ChatHistoryResponse(BaseModel):
    """Response model for chat history endpoint."""
    session_id: str
    messages: List[ChatHistoryItem]


def _extract_village_id_from_query(query: str) -> Optional[int]:
    """
    Extract village ID from query if user is asking about a specific village.
    
    Args:
        query: User's message
        
    Returns:
        Village ID if found, None otherwise
    """
    from app.models.village import CraftVillage
    from sqlalchemy import select
    from app.db.database import SessionLocal
    
    # Normalize query
    query_lower = query.lower()
    
    # Common patterns for village information requests
    info_patterns = [
        'tell me about',
        'what is',
        'describe',
        'information about',
        'details about',
        'cho tôi biết về',
        'thông tin về',
        'giới thiệu về'
    ]
    
    # Check if this is an information request
    if not any(pattern in query_lower for pattern in info_patterns):
        return None
    
    # Try to find village by name in query
    # Get all villages and check if name appears in query
    db = SessionLocal()
    try:
        result = db.execute(select(CraftVillage.village_id, CraftVillage.village_name))
        villages = result.all()
        
        for village_id, village_name in villages:
            # Check both full name and partial matches
            if village_name.lower() in query_lower:
                return village_id
    finally:
        db.close()
    
    return None


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    """
    Send a message to BotCiCi and get a response.
    
    The chatbot supports multi-turn conversations:
    - First message: Leave session_id empty, one will be generated
    - Follow-up messages: Include the session_id from previous response
    
    The chatbot can:
    - Search for craft villages by region, material, or characteristics
    - Provide detailed information about specific villages
    - Help designers find the right artisan partners
    - Remember previous messages in the conversation
    
    Args:
        request: ChatRequest with message and optional session_id
        
    Returns:
        ChatResponse with AI response and session_id
    """
    memory = get_memory()
    state_tracker = None
    followup_handler = None
    
    try:
        # Generate session_id if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Get or create conversation
        conversation = memory.get_or_create_conversation(
            session_id=session_id,
            user_id=request.user_id
        )
        
        # Initialize state tracker and follow-up handler (Phase 5)
        state_tracker = get_state_tracker(session_id)
        followup_handler = get_followup_handler(session_id)
        
        # Get chat history for context
        chat_history = memory.get_chat_history(session_id, limit=10)
        
        # Detect follow-up references (Phase 5)
        followup_ref = followup_handler.detect_follow_up(request.message)
        
        # If follow-up detected, resolve it
        resolved_query = request.message
        intent_result = None
        
        if followup_ref:
            resolved_query, resolved_info = followup_handler.resolve_reference(followup_ref)
            if resolved_query and resolved_info:
                # Create intent result from resolved reference
                intent_result = IntentResult(
                    intent="RECOMMENDATION" if resolved_info.product_type or resolved_info.materials else "INFORMATION",
                    confidence=0.95,  # High confidence for resolved references
                    extracted_info=resolved_info
                )
        
        # If not a follow-up or couldn't resolve, classify normally
        if not intent_result:
            intent_result = await classify_intent(request.message)
        
        # Update user preferences in state tracker (Phase 5)
        if intent_result.extracted_info:
            state_tracker.update_preferences(
                intent_result.extracted_info.model_dump(exclude_none=True)
            )
        
        # Generate recommendations if intent is RECOMMENDATION
        recommendations = None
        if intent_result.intent == "RECOMMENDATION" and intent_result.confidence > 0.5:
            engine = get_recommendation_engine()
            try:
                recommendations = engine.get_recommendations(
                    extracted_info=intent_result.extracted_info,
                    query_text=resolved_query,  # Use resolved query if follow-up
                    limit=5,
                    min_score=0.3
                )
                
                # Store recommendations in state tracker (Phase 5)
                if recommendations:
                    state_tracker.update_recommendations(
                        recommendations=recommendations,
                        query=request.message,  # Store original query
                        intent=intent_result.intent
                    )
            finally:
                engine.close()
        
        # Get conversation context summary for agent (Phase 5)
        context_summary = state_tracker.generate_context_summary()
        
        # Enhance chat history with context summary
        enhanced_history = chat_history.copy()
        if context_summary and context_summary != "No prior context":
            enhanced_history.insert(0, {
                "role": "system",
                "content": f"Context: {context_summary}"
            })
        
        # Save user message with metadata
        memory.add_message(
            conversation, 
            role="user", 
            content=request.message,
            message_metadata={
                "intent": intent_result.intent,
                "confidence": intent_result.confidence,
                "extracted_info": intent_result.extracted_info.model_dump(exclude_none=True),
                "recommendations_count": len(recommendations) if recommendations else 0,
                "is_followup": followup_ref is not None,
                "followup_type": followup_ref.reference_type if followup_ref else None
            }
        )
        
        # Get response from agent with enhanced history (Phase 5)
        result = chat(resolved_query, chat_history=enhanced_history)
        
        # Save assistant response
        memory.add_message(conversation, role="assistant", content=result["response"])
        
        # Determine message type and generate suggested questions
        message_type = "chat"
        suggested_questions = []
        navigation = NavigationHint(action="none")
        
        # Enhance extracted_info with village_id for INFORMATION intent
        extracted_info_dict = intent_result.extracted_info.model_dump(exclude_none=True)
        
        # For INFORMATION intent about a specific village, try to extract village_id
        if intent_result.intent == "INFORMATION":
            message_type = "information"
            village_id = _extract_village_id_from_query(request.message)
            if village_id:
                extracted_info_dict['village_id'] = village_id
                navigation = NavigationHint(
                    action="show_village_detail",
                    params={"village_id": village_id}
                )
        
        if intent_result.intent == "RECOMMENDATION" and recommendations:
            message_type = "recommendation"
            navigation = NavigationHint(
                action="show_recommendations",
                params={"count": len(recommendations)}
            )
            # Generate contextual follow-up questions
            suggested_questions = _generate_suggested_questions(
                intent_result.extracted_info,
                recommendations
            )
        elif intent_result.intent == "INFORMATION":
            message_type = "information"
        elif intent_result.intent == "COMPARISON":
            message_type = "comparison"
        
        return ChatResponse(
            message_type=message_type,
            response=result["response"],
            session_id=session_id,
            intent=intent_result.intent,
            confidence=intent_result.confidence,
            extracted_info=extracted_info_dict,
            recommendations=recommendations,
            suggested_questions=suggested_questions,
            navigation=navigation
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing chat: {str(e)}"
        )
    finally:
        memory.close()
        if state_tracker:
            state_tracker.close()
        if followup_handler:
            followup_handler.close()


@router.get("/chat/history/{session_id}", response_model=ChatHistoryResponse)
async def get_chat_history_endpoint(session_id: str, limit: int = 20) -> ChatHistoryResponse:
    """
    Get chat history for a session.
    
    Args:
        session_id: The session ID to retrieve history for
        limit: Maximum number of messages to return (default 20)
        
    Returns:
        ChatHistoryResponse with session_id and list of messages
    """
    memory = get_memory()
    try:
        history = memory.get_chat_history(session_id, limit=limit)
        
        return ChatHistoryResponse(
            session_id=session_id,
            messages=[ChatHistoryItem(role=m["role"], content=m["content"]) for m in history]
        )
    finally:
        memory.close()


@router.delete("/chat/history/{session_id}")
async def delete_chat_history_endpoint(session_id: str):
    """
    Delete a conversation and all its messages.
    
    Args:
        session_id: The session ID to delete
        
    Returns:
        Success message
    """
    from sqlalchemy import delete
    from app.models.conversation import ChatbotMessage
    
    memory = get_memory()
    try:
        conversation = memory.get_conversation_by_session(session_id)
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Explicitly delete messages first to avoid FK constraint issues
        memory.db.execute(
            delete(ChatbotMessage).where(
                ChatbotMessage.conversation_id == conversation.conversation_id
            )
        )
        
        # Then delete the conversation
        memory.db.delete(conversation)
        memory.db.commit()
        
        return {"message": f"Deleted conversation for session {session_id}"}
    except Exception as e:
        memory.db.rollback()
        raise HTTPException(status_code=500, detail=f"Error deleting conversation: {str(e)}")
    finally:
        memory.close()


# Helper functions
def _generate_suggested_questions(
    extracted_info: ExtractedInfo,
    recommendations: List[VillageRecommendation]
) -> List[SuggestedQuestion]:
    """Generate contextual follow-up questions based on recommendations."""
    questions = []
    
    # If we have recommendations, suggest exploring them
    if recommendations and len(recommendations) > 0:
        top_village = recommendations[0]
        
        # Suggest viewing details
        questions.append(SuggestedQuestion(
            text=f"Tell me more about {top_village.village_name}",
            category="details"
        ))
        
        # Suggest comparison if multiple results
        if len(recommendations) >= 2:
            questions.append(SuggestedQuestion(
                text=f"Compare {recommendations[0].village_name} and {recommendations[1].village_name}",
                category="compare"
            ))
        
        # Suggest exploring similar options
        if extracted_info.material:
            material = extracted_info.material[0]
            questions.append(SuggestedQuestion(
                text=f"Show me more {material} villages with different styles",
                category="explore"
            ))
        
        # Suggest different region
        if extracted_info.region:
            other_regions = {
                "NORTHERN_VIETNAM": "Central or Southern",
                "CENTRAL_VIETNAM": "Northern or Southern", 
                "SOUTHERN_VIETNAM": "Northern or Central"
            }
            other = other_regions.get(extracted_info.region, "other")
            if extracted_info.material:
                questions.append(SuggestedQuestion(
                    text=f"Are there {extracted_info.material[0]} villages in {other} Vietnam?",
                    category="explore"
                ))
    
    return questions[:3]  # Return max 3 suggestions


# Action endpoints (models imported from action_handler service)

@router.post("/chat/action")
async def handle_action_endpoint(request: ActionRequest) -> ActionHandlerResponse:
    """
    Handle user's selected action on recommendations.
    
    Supports:
    - view_details: Get detailed info about a specific village
    - compare: Compare 2-5 villages side-by-side  
    - continue_chat: Continue conversation with village context
    
    Args:
        request: ActionRequest with action type, village IDs, and session
        
    Returns:
        ActionResponse with data, navigation hints, and conversation context
        
    Raises:
        HTTPException: If validation fails or villages not found
    """
    handler = get_action_handler()
    state_tracker = None
    
    try:
        state_tracker = get_state_tracker(request.session_id)
        
        result = await handler.handle_action(request)
        
        # Update state tracker based on action (Phase 5)
        if request.action_type == "view_details":
            state_tracker.record_view(request.village_ids[0])
        elif request.action_type == "compare":
            state_tracker.record_comparison(request.village_ids)
        
        # If there's conversation context, add it to memory
        if result.conversation_context:
            memory = get_memory()
            try:
                conversation = memory.get_conversation(request.session_id)
                if conversation:
                    memory.add_message(
                        conversation,
                        role="system",
                        content=result.conversation_context,
                        message_metadata={
                            "action_type": request.action_type,
                            "village_ids": request.village_ids
                        }
                    )
            finally:
                memory.close()
        
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error handling action: {str(e)}")
    finally:
        if state_tracker:
            state_tracker.close()



@router.get("/chat/recommendations/{session_id}")
async def get_session_recommendations(session_id: str):
    """
    Get the recommendations from the last message in a session.
    
    Useful for retrieving recommendations after page reload.
    
    Args:
        session_id: The session ID
        
    Returns:
        Dict with recommendations if available
    """
    memory = get_memory()
    try:
        # Get the last user message with recommendations
        from sqlalchemy import select, desc
        from app.models.conversation import ChatbotConversation, ChatbotMessage
        
        conversation = memory.get_conversation_by_session(session_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Find last message with recommendations
        result = memory.db.execute(
            select(ChatbotMessage)
            .where(ChatbotMessage.conversation_id == conversation.conversation_id)
            .where(ChatbotMessage.role == "user")
            .where(ChatbotMessage.message_metadata.isnot(None))
            .order_by(desc(ChatbotMessage.created_at))
            .limit(1)
        )
        
        message = result.scalar_one_or_none()
        
        if not message or not message.message_metadata:
            return {"recommendations": None, "message": "No recommendations found"}
        
        metadata = message.message_metadata
        
        return {
            "session_id": session_id,
            "intent": metadata.get("intent"),
            "extracted_info": metadata.get("extracted_info"),
            "recommendations_count": metadata.get("recommendations_count", 0),
            "user_query": message.content
        }
        
    finally:
        memory.close()
