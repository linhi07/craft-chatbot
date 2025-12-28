"""Conversation state tracker for multi-turn conversations.

This module implements Phase 5: Multi-Turn Conversation Enhancement
- Tracks recommendations shown to user
- Stores user preferences extracted from queries
- Maintains context across conversation turns
- Enables follow-up reference handling ("the second one", "similar but cheaper")
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from datetime import datetime
from app.services.memory import get_memory
from app.services.recommendation_engine import VillageRecommendation


class UserPreferences(BaseModel):
    """Extracted user preferences from conversation."""
    product_types: List[str] = []
    styles: List[str] = []
    materials: List[str] = []
    regions: List[str] = []
    characteristics: List[str] = []
    price_range: Optional[str] = None
    market_segment: Optional[str] = None


class RecommendationState(BaseModel):
    """State of current recommendations."""
    recommendations: List[Dict[str, Any]] = []  # Serialized VillageRecommendation
    query: str
    timestamp: str
    intent: str
    shown_count: int = 0


class ConversationContext(BaseModel):
    """Complete conversation context for state tracking."""
    current_recommendations: Optional[RecommendationState] = None
    user_preferences: UserPreferences = UserPreferences()
    viewed_villages: List[int] = []
    compared_villages: List[List[int]] = []  # List of comparison sets
    interaction_count: int = 0


class ConversationStateTracker:
    """Tracks and manages conversation state across turns."""
    
    def __init__(self, session_id: str):
        """Initialize state tracker for a session.
        
        Args:
            session_id: Conversation session ID
        """
        self.session_id = session_id
        self.memory = get_memory()
    
    def get_context(self) -> ConversationContext:
        """Get current conversation context.
        
        Returns:
            ConversationContext with all tracked state
        """
        conversation = self.memory.get_conversation(self.session_id)
        
        if not conversation or not conversation.conversation_metadata:
            return ConversationContext()
        
        metadata = conversation.conversation_metadata
        
        # Parse context from metadata
        context_data = metadata.get('conversation_context', {})
        
        try:
            return ConversationContext(**context_data)
        except Exception:
            # If parsing fails, return fresh context
            return ConversationContext()
    
    def update_recommendations(
        self,
        recommendations: List[VillageRecommendation],
        query: str,
        intent: str
    ):
        """Store new recommendations in conversation state.
        
        Args:
            recommendations: List of village recommendations
            query: User's query that generated these recommendations
            intent: Detected intent
        """
        context = self.get_context()
        
        # Serialize recommendations
        serialized_recs = [rec.model_dump() for rec in recommendations]
        
        # Update recommendation state
        context.current_recommendations = RecommendationState(
            recommendations=serialized_recs,
            query=query,
            timestamp=datetime.utcnow().isoformat(),
            intent=intent,
            shown_count=len(recommendations)
        )
        
        context.interaction_count += 1
        
        self._save_context(context)
    
    def update_preferences(self, extracted_info: Dict[str, Any]):
        """Update user preferences from extracted entities.
        
        Args:
            extracted_info: Dictionary with extracted entities
        """
        context = self.get_context()
        
        # Merge new preferences (avoid duplicates)
        if extracted_info.get('product_type'):
            if extracted_info['product_type'] not in context.user_preferences.product_types:
                context.user_preferences.product_types.append(extracted_info['product_type'])
        
        for style in extracted_info.get('styles', []):
            if style not in context.user_preferences.styles:
                context.user_preferences.styles.append(style)
        
        for material in extracted_info.get('materials', []):
            if material not in context.user_preferences.materials:
                context.user_preferences.materials.append(material)
        
        if extracted_info.get('region'):
            if extracted_info['region'] not in context.user_preferences.regions:
                context.user_preferences.regions.append(extracted_info['region'])
        
        for char in extracted_info.get('characteristics', []):
            if char not in context.user_preferences.characteristics:
                context.user_preferences.characteristics.append(char)
        
        if extracted_info.get('price_range'):
            context.user_preferences.price_range = extracted_info['price_range']
        
        if extracted_info.get('market_segment'):
            context.user_preferences.market_segment = extracted_info['market_segment']
        
        self._save_context(context)
    
    def record_view(self, village_id: int):
        """Record that user viewed a village.
        
        Args:
            village_id: ID of viewed village
        """
        context = self.get_context()
        
        if village_id not in context.viewed_villages:
            context.viewed_villages.append(village_id)
        
        self._save_context(context)
    
    def record_comparison(self, village_ids: List[int]):
        """Record that user compared villages.
        
        Args:
            village_ids: List of village IDs compared
        """
        context = self.get_context()
        
        # Add to comparison history if not already present
        if village_ids not in context.compared_villages:
            context.compared_villages.append(village_ids)
        
        self._save_context(context)
    
    def get_recommendation_by_index(self, index: int) -> Optional[Dict[str, Any]]:
        """Get a specific recommendation by index (1-based).
        
        Args:
            index: Index of recommendation (1 = first, 2 = second, etc.)
            
        Returns:
            Recommendation dict or None if index out of range
        """
        context = self.get_context()
        
        if not context.current_recommendations:
            return None
        
        recs = context.current_recommendations.recommendations
        
        # Convert 1-based index to 0-based
        array_index = index - 1
        
        if 0 <= array_index < len(recs):
            return recs[array_index]
        
        return None
    
    def get_all_recommendations(self) -> List[Dict[str, Any]]:
        """Get all current recommendations.
        
        Returns:
            List of recommendation dicts
        """
        context = self.get_context()
        
        if not context.current_recommendations:
            return []
        
        return context.current_recommendations.recommendations
    
    def generate_context_summary(self) -> str:
        """Generate natural language summary of conversation context.
        
        Returns:
            String summarizing the conversation state
        """
        context = self.get_context()
        
        parts = []
        
        # Preferences summary
        if context.user_preferences.product_types:
            parts.append(f"interested in {', '.join(context.user_preferences.product_types)}")
        
        if context.user_preferences.styles:
            parts.append(f"prefers {', '.join(context.user_preferences.styles)} style")
        
        if context.user_preferences.materials:
            parts.append(f"looking for {', '.join(context.user_preferences.materials)}")
        
        if context.user_preferences.regions:
            parts.append(f"focused on {', '.join(context.user_preferences.regions)}")
        
        # Recommendations summary
        if context.current_recommendations:
            rec_count = context.current_recommendations.shown_count
            parts.append(f"shown {rec_count} village recommendations")
        
        # Action summary
        if context.viewed_villages:
            parts.append(f"viewed {len(context.viewed_villages)} village details")
        
        if context.compared_villages:
            parts.append(f"compared villages {len(context.compared_villages)} times")
        
        if not parts:
            return "No prior context"
        
        return "User " + ", ".join(parts) + "."
    
    def _save_context(self, context: ConversationContext):
        """Save context to conversation metadata.
        
        Args:
            context: ConversationContext to save
        """
        conversation = self.memory.get_conversation(self.session_id)
        
        if not conversation:
            return
        
        # Get or create metadata
        metadata = conversation.conversation_metadata or {}
        
        # Store context
        metadata['conversation_context'] = context.model_dump()
        
        # Update conversation
        conversation.conversation_metadata = metadata
        self.memory.db.commit()
    
    def close(self):
        """Close memory connection."""
        self.memory.close()


def get_state_tracker(session_id: str) -> ConversationStateTracker:
    """Get conversation state tracker instance.
    
    Args:
        session_id: Conversation session ID
        
    Returns:
        ConversationStateTracker instance
    """
    return ConversationStateTracker(session_id)
