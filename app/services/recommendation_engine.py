"""Recommendation engine for craft villages with multi-factor scoring."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from sqlalchemy import select, or_, and_
from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.models.village import (
    CraftVillage, 
    Material, 
    VillageMaterial,
)
from app.services.embeddings import generate_embedding
from app.services.rag import semantic_search_villages
from app.services.intent_classifier import ExtractedInfo


class RecommendationReason(BaseModel):
    """Reason why a village is recommended."""
    factor: str = Field(..., description="Match factor: style_match, material_match, region_match, expertise, eco_friendly")
    description: str = Field(..., description="Human-readable explanation")
    weight: float = Field(..., description="Weight contribution to total score")


class VillageRecommendation(BaseModel):
    """A village recommendation with score and reasoning."""
    village_id: int
    village_name: str
    location: str
    region: str
    scale: str
    description: str
    match_score: float = Field(..., description="Overall match score 0.0-1.0")
    reasons: List[RecommendationReason] = Field(default_factory=list)
    materials: List[str] = Field(default_factory=list)
    categories: List[str] = Field(default_factory=list)
    characteristics: List[str] = Field(default_factory=list)
    suggested_actions: List[str] = Field(default_factory=list, description="Suggested next actions")


class RecommendationEngine:
    """
    Multi-factor recommendation engine for craft villages.
    
    Scoring Algorithm:
    - Semantic similarity (40%)
    - Exact match bonuses (30%)
    - Characteristics match (20%)
    - Popularity/rating (10%)
    """
    
    def __init__(self):
        self.db: Optional[Session] = None
        
    def get_db(self) -> Session:
        if self.db is None:
            self.db = SessionLocal()
        return self.db
    
    def close(self):
        if self.db:
            self.db.close()
            self.db = None
    
    def get_recommendations(
        self,
        extracted_info: ExtractedInfo,
        query_text: str,
        limit: int = 5,
        min_score: float = 0.3
    ) -> List[VillageRecommendation]:
        """
        Get personalized village recommendations based on extracted information.
        
        Combines semantic search with filter-based search and applies
        multi-factor scoring algorithm.
        
        Args:
            extracted_info: Extracted entities from user query
            query_text: Original query text for semantic search
            limit: Maximum number of recommendations
            min_score: Minimum score threshold
            
        Returns:
            List of VillageRecommendation objects, sorted by score
        """
        try:
            db = self.get_db()
            
            # Step 1: Get semantic search results (broader set)
            semantic_results = semantic_search_villages(
                query=query_text,
                limit=limit * 3,  # Get more candidates for scoring
                similarity_threshold=0.2  # Lower threshold, we'll re-score
            )
            
            # Step 2: Get filter-based results
            filter_results = self._get_filter_based_results(extracted_info, limit * 2)
            
            # Step 3: Merge and deduplicate
            village_ids = set()
            all_candidates = []
            
            # Add semantic results
            for result in semantic_results:
                if result['village_id'] not in village_ids:
                    village_ids.add(result['village_id'])
                    all_candidates.append({
                        'village_id': result['village_id'],
                        'semantic_score': result['similarity_score'],
                        'source': 'semantic'
                    })
            
            # Add filter results
            for result in filter_results:
                if result['village_id'] not in village_ids:
                    village_ids.add(result['village_id'])
                    all_candidates.append({
                        'village_id': result['village_id'],
                        'semantic_score': 0.5,  # Default score
                        'source': 'filter'
                    })
            
            # Step 4: Score each candidate
            recommendations = []
            for candidate in all_candidates:
                recommendation = self._score_village(
                    candidate['village_id'],
                    extracted_info,
                    candidate['semantic_score']
                )
                
                if recommendation and recommendation.match_score >= min_score:
                    recommendations.append(recommendation)
            
            # Step 5: Sort by score and limit
            recommendations.sort(key=lambda x: x.match_score, reverse=True)
            recommendations = recommendations[:limit]
            
            # Step 6: Add suggested actions
            for rec in recommendations:
                rec.suggested_actions = ["view_details", "compare", "chat"]
            
            return recommendations
            
        finally:
            pass  # Keep session open for now
    
    def _get_filter_based_results(
        self,
        extracted_info: ExtractedInfo,
        limit: int
    ) -> List[Dict[str, Any]]:
        """Get villages using exact filter matching."""
        db = self.get_db()
        query = select(CraftVillage)
        
        filters_applied = False
        
        # Apply region filter
        if extracted_info.region:
            query = query.where(CraftVillage.region == extracted_info.region)
            filters_applied = True
        
        # Apply material filter
        if extracted_info.material:
            material_subquery = (
                select(VillageMaterial.village_id)
                .join(Material)
                .where(
                    or_(*[
                        Material.material_name.ilike(f"%{mat}%")
                        for mat in extracted_info.material
                    ])
                )
            )
            query = query.where(CraftVillage.village_id.in_(material_subquery))
            filters_applied = True
        
        # Apply characteristics filter using array overlap
        if extracted_info.characteristics:
            # Cast to text arrays for comparison (characteristics is enum array type)
            from sqlalchemy import cast, ARRAY, String, func
            query = query.where(
                cast(CraftVillage.characteristics, ARRAY(String)).op('&&')(
                    cast(extracted_info.characteristics, ARRAY(String))
                )
            )
            filters_applied = True
        
        # If no filters applied, return empty
        if not filters_applied:
            return []
        
        query = query.limit(limit)
        result = db.execute(query)
        villages = result.scalars().all()
        
        return [
            {
                'village_id': v.village_id,
                'village_name': v.village_name,
            }
            for v in villages
        ]
    
    def _score_village(
        self,
        village_id: int,
        extracted_info: ExtractedInfo,
        semantic_score: float
    ) -> Optional[VillageRecommendation]:
        """
        Score a single village using multi-factor algorithm.
        
        Scoring breakdown:
        - Semantic similarity: 40%
        - Material match: 15%
        - Region match: 10%
        - Characteristics match: 15%
        - Category match: 10%
        - Market segment match: 10%
        """
        db = self.get_db()
        
        # Get village details
        village = db.execute(
            select(CraftVillage).where(CraftVillage.village_id == village_id)
        ).scalar_one_or_none()
        
        if not village:
            return None
        
        # Get related data
        materials = db.execute(
            select(Material.material_name)
            .join(VillageMaterial)
            .where(VillageMaterial.village_id == village_id)
        ).scalars().all()
        
        # Get village data from arrays
        categories = village.categories or []
        characteristics = village.characteristics or []
        market_segments = village.market_segments or []
        
        # Calculate scores
        scores = {}
        reasons = []
        
        # 1. Semantic similarity (40%)
        semantic_weight = 0.40
        scores['semantic'] = semantic_score * semantic_weight
        if semantic_score > 0.6:
            reasons.append(RecommendationReason(
                factor="semantic_match",
                description=f"Strong semantic match to your query ({semantic_score:.0%})",
                weight=scores['semantic']
            ))
        
        # 2. Material match (15%)
        material_weight = 0.15
        material_score = 0.0
        if extracted_info.material and materials:
            matches = [
                mat for mat in materials
                if any(ext_mat.lower() in mat.lower() for ext_mat in extracted_info.material)
            ]
            if matches:
                material_score = len(matches) / len(extracted_info.material)
                reasons.append(RecommendationReason(
                    factor="material_match",
                    description=f"Specializes in {', '.join(matches)}",
                    weight=material_score * material_weight
                ))
        scores['material'] = material_score * material_weight
        
        # 3. Region match (10%)
        region_weight = 0.10
        region_score = 0.0
        if extracted_info.region and village.region == extracted_info.region:
            region_score = 1.0
            region_name = village.region.replace('_', ' ').title()
            reasons.append(RecommendationReason(
                factor="region_match",
                description=f"Located in your preferred region: {region_name}",
                weight=region_weight
            ))
        scores['region'] = region_score * region_weight
        
        # 4. Characteristics match (15%)
        char_weight = 0.15
        char_score = 0.0
        if extracted_info.characteristics and characteristics:
            matches = [
                char for char in characteristics
                if char in extracted_info.characteristics
            ]
            if matches:
                char_score = len(matches) / len(extracted_info.characteristics)
                char_names = [c.replace('_', ' ').lower() for c in matches]
                reasons.append(RecommendationReason(
                    factor="characteristics_match",
                    description=f"Offers {', '.join(char_names)} products",
                    weight=char_score * char_weight
                ))
        scores['characteristics'] = char_score * char_weight
        
        # 5. Category match (10%)
        category_weight = 0.10
        category_score = 0.0
        if extracted_info.product_type and categories:
            # Map product types to categories
            product_category_map = {
                'bag': ['FASHION_TEXTILE', 'CUSTOM_DESIGN'],
                'scarf': ['SCARVES_ACCESSORIES', 'FASHION_TEXTILE'],
                'textile': ['FASHION_TEXTILE', 'RAW_MATERIALS'],
                'home_decor': ['HOME_DECOR'],
            }
            expected_categories = product_category_map.get(extracted_info.product_type, [])
            if any(cat in categories for cat in expected_categories):
                category_score = 1.0
                reasons.append(RecommendationReason(
                    factor="expertise",
                    description=f"Experienced in making {extracted_info.product_type} products",
                    weight=category_weight
                ))
        scores['category'] = category_score * category_weight
        
        # 6. Market segment match (10%)
        market_weight = 0.10
        market_score = 0.0
        if extracted_info.market_segment and market_segments:
            if extracted_info.market_segment in [m for m in market_segments]:
                market_score = 1.0
                market_name = extracted_info.market_segment.replace('_', ' ').lower()
                reasons.append(RecommendationReason(
                    factor="market_match",
                    description=f"Serves {market_name} market segment",
                    weight=market_weight
                ))
        scores['market'] = market_score * market_weight
        
        # Calculate total score
        total_score = sum(scores.values())
        
        # Normalize to 0-1 range
        total_score = min(1.0, max(0.0, total_score))
        
        # Create recommendation
        return VillageRecommendation(
            village_id=village.village_id,
            village_name=village.village_name,
            location=village.location,
            region=village.region,
            scale=village.scale,
            description=village.description[:200] + "..." if village.description and len(village.description) > 200 else village.description or "",
            match_score=round(total_score, 3),
            reasons=reasons,
            materials=list(materials),
            categories=list(categories),
            characteristics=list(characteristics),
        )


# Singleton instance
_recommendation_engine: Optional[RecommendationEngine] = None


def get_recommendation_engine() -> RecommendationEngine:
    """Get or create the recommendation engine singleton."""
    global _recommendation_engine
    if _recommendation_engine is None:
        _recommendation_engine = RecommendationEngine()
    return _recommendation_engine
