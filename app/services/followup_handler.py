"""Follow-up reference handler for conversational queries.

This module detects and resolves follow-up references like:
- "Tell me more about the second one"
- "What about the first village?"
- "Similar but cheaper"
- "Show me more in the same region"
"""
from typing import Optional, Dict, Any, List, Tuple
from pydantic import BaseModel
import re
from app.services.conversation_state import get_state_tracker
from app.services.intent_classifier import ExtractedInfo


class FollowUpReference(BaseModel):
    """Detected follow-up reference in user query."""
    reference_type: str  # "ordinal", "comparison", "filter_modification"
    referenced_index: Optional[int] = None  # For ordinal references (1-based)
    modification: Optional[Dict[str, Any]] = None  # For filter modifications
    original_query: str


class FollowUpHandler:
    """Handles follow-up references in conversation."""
    
    # Patterns for ordinal references
    ORDINAL_PATTERNS = [
        (r'\b(first|1st)\b', 1),
        (r'\b(second|2nd)\b', 2),
        (r'\b(third|3rd)\b', 3),
        (r'\b(fourth|4th)\b', 4),
        (r'\b(fifth|5th)\b', 5),
        (r'\bthứ nhất\b', 1),
        (r'\bthứ hai\b', 2),
        (r'\bthứ ba\b', 3),
        (r'\bcái đầu tiên\b', 1),
        (r'\bcái thứ hai\b', 2),
    ]
    
    # Patterns for comparison references
    COMPARISON_PATTERNS = [
        r'\bsimilar but',
        r'\blike (this|that) but',
        r'\bsame .+ but',
        r'\btương tự nhưng',
        r'\bgiống nhưng',
    ]
    
    # Filter modification keywords
    FILTER_MODIFICATIONS = {
        'cheaper': {'price_direction': 'lower'},
        'expensive': {'price_direction': 'higher'},
        'luxury': {'price_direction': 'higher', 'market_segment': 'LUXURY'},
        'affordable': {'price_direction': 'lower', 'market_segment': 'AFFORDABLE'},
        'rẻ hơn': {'price_direction': 'lower'},
        'đắt hơn': {'price_direction': 'higher'},
        'cao cấp': {'price_direction': 'higher', 'market_segment': 'LUXURY'},
    }
    
    def __init__(self, session_id: str):
        """Initialize follow-up handler.
        
        Args:
            session_id: Conversation session ID
        """
        self.session_id = session_id
        self.state_tracker = get_state_tracker(session_id)
    
    def detect_follow_up(self, query: str) -> Optional[FollowUpReference]:
        """Detect if query contains follow-up reference.
        
        Args:
            query: User's query
            
        Returns:
            FollowUpReference if detected, None otherwise
        """
        query_lower = query.lower()
        
        # Check for ordinal references
        for pattern, index in self.ORDINAL_PATTERNS:
            if re.search(pattern, query_lower):
                return FollowUpReference(
                    reference_type="ordinal",
                    referenced_index=index,
                    original_query=query
                )
        
        # Check for comparison + modification
        for pattern in self.COMPARISON_PATTERNS:
            if re.search(pattern, query_lower):
                modification = self._extract_modification(query_lower)
                return FollowUpReference(
                    reference_type="comparison",
                    modification=modification,
                    original_query=query
                )
        
        # Check for simple modifications (e.g., "show me cheaper options")
        modification = self._extract_modification(query_lower)
        if modification and self._has_previous_recommendations():
            return FollowUpReference(
                reference_type="filter_modification",
                modification=modification,
                original_query=query
            )
        
        return None
    
    def resolve_reference(
        self,
        reference: FollowUpReference
    ) -> Tuple[Optional[str], Optional[ExtractedInfo]]:
        """Resolve follow-up reference to concrete query and filters.
        
        Args:
            reference: Detected follow-up reference
            
        Returns:
            Tuple of (resolved_query, extracted_info) or (None, None) if can't resolve
        """
        if reference.reference_type == "ordinal":
            return self._resolve_ordinal(reference)
        
        elif reference.reference_type == "comparison":
            return self._resolve_comparison(reference)
        
        elif reference.reference_type == "filter_modification":
            return self._resolve_modification(reference)
        
        return None, None
    
    def _resolve_ordinal(
        self,
        reference: FollowUpReference
    ) -> Tuple[Optional[str], Optional[ExtractedInfo]]:
        """Resolve ordinal reference (e.g., "the second one").
        
        Args:
            reference: Ordinal reference
            
        Returns:
            Tuple of (query, extracted_info) for the referenced village
        """
        recommendation = self.state_tracker.get_recommendation_by_index(
            reference.referenced_index
        )
        
        if not recommendation:
            return None, None
        
        # Build query for this specific village
        village_name = recommendation.get('village_name')
        village_id = recommendation.get('village_id')
        
        resolved_query = f"Tell me more about {village_name}"
        
        # Create extracted info pointing to this village
        extracted_info = ExtractedInfo(
            product_type=None,
            styles=[],
            materials=[],
            region=None,
            characteristics=[],
            specific_village_id=village_id,
            specific_village_name=village_name
        )
        
        return resolved_query, extracted_info
    
    def _resolve_comparison(
        self,
        reference: FollowUpReference
    ) -> Tuple[Optional[str], Optional[ExtractedInfo]]:
        """Resolve comparison reference (e.g., "similar but cheaper").
        
        Args:
            reference: Comparison reference
            
        Returns:
            Tuple of (query, extracted_info) with modified filters
        """
        # Get user's accumulated preferences
        context = self.state_tracker.get_context()
        prefs = context.user_preferences
        
        # Apply modifications
        modification = reference.modification or {}
        
        # Build resolved query
        parts = []
        if prefs.product_types:
            parts.append(prefs.product_types[0])
        if prefs.styles:
            parts.append(f"{prefs.styles[0]} style")
        
        if modification.get('price_direction') == 'lower':
            parts.append("affordable")
        elif modification.get('price_direction') == 'higher':
            parts.append("luxury")
        
        resolved_query = " ".join(parts) if parts else "Show me villages"
        
        # Build extracted info with preferences + modifications
        extracted_info = ExtractedInfo(
            product_type=prefs.product_types[0] if prefs.product_types else None,
            styles=prefs.styles,
            materials=prefs.materials,
            region=prefs.regions[0] if prefs.regions else None,
            characteristics=prefs.characteristics,
            market_segment=modification.get('market_segment')
        )
        
        return resolved_query, extracted_info
    
    def _resolve_modification(
        self,
        reference: FollowUpReference
    ) -> Tuple[Optional[str], Optional[ExtractedInfo]]:
        """Resolve filter modification (e.g., "show cheaper options").
        
        Args:
            reference: Filter modification reference
            
        Returns:
            Tuple of (query, extracted_info) with modified filters
        """
        # Same as comparison but without requiring prior specific reference
        return self._resolve_comparison(reference)
    
    def _extract_modification(self, query_lower: str) -> Optional[Dict[str, Any]]:
        """Extract filter modification keywords from query.
        
        Args:
            query_lower: Lowercased query
            
        Returns:
            Dict with modifications or None
        """
        for keyword, modification in self.FILTER_MODIFICATIONS.items():
            if keyword in query_lower:
                return modification
        
        return None
    
    def _has_previous_recommendations(self) -> bool:
        """Check if there are previous recommendations in context.
        
        Returns:
            True if recommendations exist
        """
        recs = self.state_tracker.get_all_recommendations()
        return len(recs) > 0
    
    def close(self):
        """Close state tracker connection."""
        self.state_tracker.close()


def get_followup_handler(session_id: str) -> FollowUpHandler:
    """Get follow-up handler instance.
    
    Args:
        session_id: Conversation session ID
        
    Returns:
        FollowUpHandler instance
    """
    return FollowUpHandler(session_id)
