"""Action handler service for user actions on recommendations.

This module handles the "choose an action" functionality from the activity diagram:
- View more details about a village
- Compare multiple villages
- Continue conversation with context
"""
from typing import List, Dict, Any, Optional, Literal
from pydantic import BaseModel, Field, validator
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.village import CraftVillage, Material
from app.services.memory import get_memory
import json


class ActionRequest(BaseModel):
    """Request model for user actions."""
    action_type: Literal["view_details", "compare", "continue_chat"]
    village_ids: List[int] = Field(..., min_items=1)
    session_id: str
    context: Optional[Dict[str, Any]] = None  # Additional context from frontend
    
    @validator('village_ids')
    def validate_village_ids(cls, v, values):
        """Validate village IDs based on action type."""
        action_type = values.get('action_type')
        if action_type == 'compare' and len(v) < 2:
            raise ValueError("Compare action requires at least 2 village IDs")
        if action_type == 'compare' and len(v) > 5:
            raise ValueError("Compare action supports maximum 5 villages")
        if action_type == 'view_details' and len(v) != 1:
            raise ValueError("View details action requires exactly 1 village ID")
        return v


class NavigationResult(BaseModel):
    """Navigation hint for frontend."""
    navigate_to: Literal["village_detail", "comparison_view", "chat_view"]
    params: Dict[str, Any]
    open_in: Literal["modal", "new_page", "sidebar"] = "modal"


class ActionResponse(BaseModel):
    """Response model for action handling."""
    success: bool
    action_type: str
    navigation: NavigationResult
    data: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
    conversation_context: Optional[str] = None  # Context to add to chat


class VillageDetail(BaseModel):
    """Detailed village information for view_details action."""
    village_id: int
    name: str
    location: str
    description: Optional[str]
    main_products: List[str]
    materials: List[str]
    characteristics: Optional[List[str]]
    contact_info: Optional[str]
    website: Optional[str]
    image_urls: List[str]
    categories: Optional[List[str]]


class VillageComparison(BaseModel):
    """Comparison data for multiple villages."""
    villages: List[VillageDetail]
    comparison_matrix: Dict[str, List[Any]]  # Feature -> [values for each village]
    similarities: List[str]
    differences: List[str]


class ActionHandler:
    """Handler for user actions on recommendations."""
    
    def __init__(self, db: Session):
        """Initialize action handler.
        
        Args:
            db: Database session
        """
        self.db = db
        self.memory = get_memory()
    
    async def handle_action(self, request: ActionRequest) -> ActionResponse:
        """Handle user action and return appropriate response.
        
        Args:
            request: Action request with type and village IDs
            
        Returns:
            ActionResponse with navigation and data
            
        Raises:
            ValueError: If action type is invalid or data is missing
        """
        # Validate session exists
        conversation = self.memory.get_conversation(request.session_id)
        if not conversation:
            raise ValueError(f"Session {request.session_id} not found")
        
        # Route to appropriate handler
        if request.action_type == "view_details":
            return await self._handle_view_details(request)
        elif request.action_type == "compare":
            return await self._handle_compare(request)
        elif request.action_type == "continue_chat":
            return await self._handle_continue_chat(request)
        else:
            raise ValueError(f"Invalid action type: {request.action_type}")
    
    async def _handle_view_details(self, request: ActionRequest) -> ActionResponse:
        """Handle view details action.
        
        Args:
            request: Action request with single village ID
            
        Returns:
            ActionResponse with village details and navigation
        """
        village_id = request.village_ids[0]
        
        # Fetch village details from database
        village = self.db.query(CraftVillage).filter(
            CraftVillage.village_id == village_id
        ).first()
        
        if not village:
            raise ValueError(f"Village {village_id} not found")
        
        # Fetch materials
        materials = [
            vm.material.material_name 
            for vm in village.materials 
            if vm.material
        ]
        
        # Fetch categories (now a direct array field)
        categories = village.categories or []
        
        # Fetch main products (from products table if exists, otherwise from main_products field)
        main_products = []
        if hasattr(village, 'main_products') and village.main_products:
            try:
                # If it's stored as JSON string
                if isinstance(village.main_products, str):
                    main_products = json.loads(village.main_products)
                # If it's already a list
                elif isinstance(village.main_products, list):
                    main_products = village.main_products
            except (json.JSONDecodeError, TypeError):
                main_products = [str(village.main_products)]
        
        # Create detailed response
        detail = VillageDetail(
            village_id=village.village_id,
            name=village.village_name,
            location=village.location or "Unknown",
            description=village.description,
            main_products=main_products or ["Handicrafts"],
            materials=materials,
            characteristics=village.characteristics or [],
            contact_info=getattr(village, 'contact_info', None),
            website=getattr(village, 'website', None),
            image_urls=getattr(village, 'image_urls', []),
            categories=categories
        )
        
        # Store action in conversation metadata
        await self._log_action(request.session_id, "view_details", village_id, village.village_name)
        
        # Create navigation result
        navigation = NavigationResult(
            navigate_to="village_detail",
            params={"village_id": village_id},
            open_in="modal"
        )
        
        return ActionResponse(
            success=True,
            action_type="view_details",
            navigation=navigation,
            data=detail.dict(),
            message=f"Showing details for {village.village_name}",
            conversation_context=f"User viewed details for {village.village_name} (ID: {village_id})"
        )
    
    async def _handle_compare(self, request: ActionRequest) -> ActionResponse:
        """Handle compare villages action.
        
        Args:
            request: Action request with 2-5 village IDs
            
        Returns:
            ActionResponse with comparison data and navigation
        """
        # Fetch all villages
        villages = self.db.query(CraftVillage).filter(
            CraftVillage.village_id.in_(request.village_ids)
        ).all()
        
        if len(villages) != len(request.village_ids):
            found_ids = [v.village_id for v in villages]
            missing_ids = set(request.village_ids) - set(found_ids)
            raise ValueError(f"Villages not found: {missing_ids}")
        
        # Build comparison data
        village_details = []
        for village in villages:
            materials = [vm.material.material_name for vm in village.materials if vm.material]
            categories = village.categories or []
            
            # Get main products
            main_products = []
            if hasattr(village, 'main_products') and village.main_products:
                try:
                    if isinstance(village.main_products, str):
                        main_products = json.loads(village.main_products)
                    elif isinstance(village.main_products, list):
                        main_products = village.main_products
                except (json.JSONDecodeError, TypeError):
                    main_products = [str(village.main_products)]
            
            village_details.append(VillageDetail(
                village_id=village.village_id,
                name=village.village_name,
                location=village.location or "Unknown",
                description=village.description,
                main_products=main_products or ["Handicrafts"],
                materials=materials,
                characteristics=village.characteristics or [],
                contact_info=getattr(village, 'contact_info', None),
                website=getattr(village, 'website', None),
                image_urls=getattr(village, 'image_urls', []),
                categories=categories
            ))
        
        # Build comparison matrix
        comparison_matrix = self._build_comparison_matrix(village_details)
        
        # Identify similarities and differences
        similarities, differences = self._analyze_comparison(village_details)
        
        comparison = VillageComparison(
            villages=village_details,
            comparison_matrix=comparison_matrix,
            similarities=similarities,
            differences=differences
        )
        
        # Store action in conversation metadata
        village_names = ", ".join([v.village_name for v in villages])
        await self._log_action(
            request.session_id, 
            "compare", 
            request.village_ids, 
            village_names
        )
        
        # Create navigation result
        navigation = NavigationResult(
            navigate_to="comparison_view",
            params={"village_ids": request.village_ids},
            open_in="new_page"
        )
        
        return ActionResponse(
            success=True,
            action_type="compare",
            navigation=navigation,
            data=comparison.dict(),
            message=f"Comparing {len(villages)} villages",
            conversation_context=f"User compared villages: {village_names}"
        )
    
    async def _handle_continue_chat(self, request: ActionRequest) -> ActionResponse:
        """Handle continue chat action.
        
        Args:
            request: Action request with village ID(s) for context
            
        Returns:
            ActionResponse with chat navigation and context
        """
        # Fetch village names for context
        villages = self.db.query(CraftVillage).filter(
            CraftVillage.village_id.in_(request.village_ids)
        ).all()
        
        village_names = [v.village_name for v in villages]
        
        # Build context message
        if len(villages) == 1:
            context_msg = f"User is interested in {village_names[0]} and wants to continue chatting"
        else:
            context_msg = f"User is interested in these villages: {', '.join(village_names)} and wants to continue chatting"
        
        # Store action in conversation metadata
        await self._log_action(
            request.session_id,
            "continue_chat",
            request.village_ids,
            ", ".join(village_names)
        )
        
        # Create navigation result
        navigation = NavigationResult(
            navigate_to="chat_view",
            params={
                "session_id": request.session_id,
                "focus_villages": request.village_ids
            },
            open_in="sidebar"
        )
        
        return ActionResponse(
            success=True,
            action_type="continue_chat",
            navigation=navigation,
            data={
                "village_names": village_names,
                "context": context_msg
            },
            message="Opening chat with village context",
            conversation_context=context_msg
        )
    
    def _build_comparison_matrix(self, villages: List[VillageDetail]) -> Dict[str, List[Any]]:
        """Build comparison matrix for villages.
        
        Args:
            villages: List of village details
            
        Returns:
            Dictionary mapping features to lists of values
        """
        return {
            "Name": [v.name for v in villages],
            "Location": [v.location for v in villages],
            "Materials": [", ".join(v.materials) if v.materials else "N/A" for v in villages],
            "Main Products": [", ".join(v.main_products) for v in villages],
            "Categories": [", ".join(v.categories) if v.categories else "N/A" for v in villages],
            "Characteristics": [", ".join(v.characteristics) if v.characteristics else "N/A" for v in villages]
        }
    
    def _analyze_comparison(self, villages: List[VillageDetail]) -> tuple[List[str], List[str]]:
        """Analyze similarities and differences between villages.
        
        Args:
            villages: List of village details
            
        Returns:
            Tuple of (similarities list, differences list)
        """
        similarities = []
        differences = []
        
        # Check material similarities
        all_materials = set()
        material_sets = []
        for v in villages:
            village_materials = set(v.materials)
            material_sets.append(village_materials)
            all_materials.update(village_materials)
        
        if material_sets:
            common_materials = material_sets[0].intersection(*material_sets[1:]) if len(material_sets) > 1 else material_sets[0]
            if common_materials:
                similarities.append(f"All use {', '.join(common_materials)}")
            
            unique_materials = all_materials - common_materials
            if unique_materials:
                differences.append(f"Different materials: {', '.join(unique_materials)}")
        
        # Check location similarities
        locations = [v.location for v in villages]
        if len(set(locations)) == 1:
            similarities.append(f"All located in {locations[0]}")
        else:
            differences.append(f"Different locations: {', '.join(set(locations))}")
        
        # Check category similarities
        all_categories = set()
        for v in villages:
            if v.categories:
                all_categories.update(v.categories)
        
        category_sets = [set(v.categories) if v.categories else set() for v in villages]
        if category_sets:
            common_categories = category_sets[0].intersection(*category_sets[1:]) if len(category_sets) > 1 else category_sets[0]
            if common_categories:
                similarities.append(f"All produce {', '.join(common_categories)}")
            
            unique_categories = all_categories - common_categories
            if unique_categories:
                differences.append(f"Different categories: {', '.join(unique_categories)}")
        
        return similarities, differences
    
    async def _log_action(self, session_id: str, action_type: str, village_ids: Any, village_names: str):
        """Log action to conversation metadata.
        
        Args:
            session_id: Conversation session ID
            action_type: Type of action performed
            village_ids: Village ID(s) involved
            village_names: Village name(s) for readability
        """
        # Get current conversation
        conversation = self.memory.get_conversation(session_id)
        if not conversation:
            return
        
        # Get or initialize action history in conversation_metadata
        metadata = conversation.conversation_metadata or {}
        if 'action_history' not in metadata:
            metadata['action_history'] = []
        
        # Add new action
        action_log = {
            "action_type": action_type,
            "village_ids": village_ids if isinstance(village_ids, list) else [village_ids],
            "village_names": village_names,
            "timestamp": conversation.created_at.isoformat()
        }
        metadata['action_history'].append(action_log)
        
        # Update conversation metadata
        conversation.conversation_metadata = metadata
        self.memory.db.commit()


def get_action_handler() -> ActionHandler:
    """Get action handler instance.
    
    Returns:
        ActionHandler instance with database session
    """
    db = next(get_db())
    return ActionHandler(db)
