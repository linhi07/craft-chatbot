"""LangChain tools for village search and retrieval."""
from langchain_core.tools import tool
from sqlalchemy import select, or_, any_
from sqlalchemy.orm import Session
from typing import Optional
from app.db.database import SessionLocal
from app.models.village import (
    CraftVillage, 
    Material, 
    VillageMaterial,
)


def get_db() -> Session:
    """Get database session."""
    return SessionLocal()


@tool
def search_villages(
    region: Optional[str] = None,
    product_category: Optional[str] = None,
    characteristic: Optional[str] = None,
    material_keyword: Optional[str] = None,
    limit: int = 10
) -> list[dict]:
    """Search craft villages by various filters.
    
    Use this tool when the user wants to find or browse villages matching certain criteria.
    
    Args:
        region: Filter by region. Options: NORTHERN_VIETNAM, CENTRAL_VIETNAM, SOUTHERN_VIETNAM
        product_category: Filter by product type. Options: RAW_MATERIALS, FASHION_TEXTILE, SCARVES_ACCESSORIES, HOME_DECOR, CUSTOM_DESIGN
        characteristic: Filter by characteristic. Options: HANDWOVEN, NATURAL_DYED, ECO_FRIENDLY, MACHINE_MADE, OTHERS
        material_keyword: Search by material name like silk, bamboo, lacquer, ceramic, hemp, rattan, cotton
        limit: Maximum number of results (default 10)
        
    Returns:
        List of villages with basic info: id, name, location, region, description snippet
    """
    db = get_db()
    try:
        # Start with base query
        query = select(CraftVillage)
        
        # Apply region filter
        if region:
            query = query.where(CraftVillage.region == region.upper())
        
        # Apply category filter using PostgreSQL array contains
        if product_category:
            query = query.where(CraftVillage.categories.any(product_category.upper()))
        
        # Apply characteristic filter using PostgreSQL array contains
        if characteristic:
            query = query.where(CraftVillage.characteristics.any(characteristic.upper()))
        
        # Apply material keyword filter
        if material_keyword:
            material_subquery = (
                select(VillageMaterial.village_id)
                .join(Material)
                .where(Material.material_name.ilike(f"%{material_keyword}%"))
            )
            query = query.where(CraftVillage.village_id.in_(material_subquery))
        
        # Execute query
        query = query.limit(limit)
        result = db.execute(query)
        villages = result.scalars().all()
        
        # Format results
        return [
            {
                "village_id": v.village_id,
                "village_name": v.village_name,
                "location": v.location,
                "region": v.region,
                "scale": v.scale,
                "description": v.description[:200] + "..." if v.description and len(v.description) > 200 else v.description,
            }
            for v in villages
        ]
    finally:
        db.close()


@tool
def get_village_details(
    village_id: Optional[int] = None,
    village_name: Optional[str] = None
) -> dict:
    """Get complete details about a specific craft village.
    
    Use this tool when the user wants full information about a village,
    including the inspirational story, contact info, materials, and categories.
    
    Args:
        village_id: The village ID (from previous search results)
        village_name: The village name (partial match supported)
        
    Returns:
        Complete village details including story, contact, materials, categories
    """
    db = get_db()
    try:
        query = select(CraftVillage)
        
        if village_id:
            query = query.where(CraftVillage.village_id == village_id)
        elif village_name:
            query = query.where(CraftVillage.village_name.ilike(f"%{village_name}%"))
        else:
            return {"error": "Please provide either village_id or village_name"}
        
        result = db.execute(query)
        village = result.scalar_one_or_none()
        
        if not village:
            return {"error": "Village not found"}
        
        # Categories, characteristics, and markets are now arrays in the village table
        categories = village.categories or []
        characteristics = village.characteristics or []
        markets = village.market_segments or []
        
        # Get materials with details
        mat_result = db.execute(
            select(Material.material_name, VillageMaterial.production_capacity, VillageMaterial.price_range)
            .join(VillageMaterial)
            .where(VillageMaterial.village_id == village.village_id)
        )
        materials = [
            {
                "material": row[0],
                "production_capacity": row[1],
                "price_range": row[2]
            }
            for row in mat_result
        ]
        
        return {
            "village_id": village.village_id,
            "village_name": village.village_name,
            "location": village.location,
            "region": village.region,
            "scale": village.scale,
            "description": village.description,
            "inspirational_story": village.inspirational_story,
            "certifications": village.certifications,
            "contact_person": village.contact_person,
            "phone_number": village.phone_number,
            "website_url": village.website_url,
            "categories": categories,
            "characteristics": characteristics,
            "market_segments": markets,
            "materials": materials,
        }
    finally:
        db.close()


@tool
def semantic_search(query: str, limit: int = 5) -> list[dict]:
    """Search villages by semantic meaning using AI embeddings.
    
    Use this tool for abstract or conceptual queries where exact keyword matching won't work.
    This tool understands the MEANING of the query, not just keywords.
    
    Good for queries like:
    - "sustainable traditional crafts for eco-conscious fashion"
    - "luxury handmade materials with cultural heritage"
    - "affordable artisan textiles for modern design"
    - "vải thủ công truyền thống thân thiện môi trường"
    
    Args:
        query: Natural language description of what the user is looking for
        limit: Maximum number of results (default 5)
        
    Returns:
        List of villages ranked by semantic similarity, with similarity scores
    """
    from app.services.rag import semantic_search_villages
    
    results = semantic_search_villages(query, limit=limit)
    
    if not results:
        return [{"message": "No villages found matching your description. Try different keywords or use search_villages for exact filtering."}]
    
    return results


@tool  
def find_similar_villages(village_id: int, limit: int = 3) -> list[dict]:
    """Find villages similar to a given village.
    
    Use this tool to suggest alternatives or related villages.
    Great for "you might also like" recommendations.
    
    Args:
        village_id: The reference village ID
        limit: Number of similar villages to find (default 3)
        
    Returns:
        List of similar villages with similarity scores
    """
    from app.services.rag import find_similar_villages as find_similar
    
    results = find_similar(village_id, limit=limit)
    
    if not results:
        return [{"message": "No similar villages found. The reference village may not have embeddings yet."}]
    
    return results


@tool
def compare_materials(material_type: str, limit: int = 5) -> list[dict]:
    """Compare villages that work with a specific material, showing side-by-side details.
    
    Use this tool when the user wants to compare options for a specific material.
    Returns production capacity, pricing, certifications, and market positioning.
    
    Great for queries like:
    - "Compare silk suppliers"
    - "What are my options for bamboo products?"
    - "Show me lacquerware villages side by side"
    
    Args:
        material_type: The material to compare (silk, bamboo, hemp, lacquer, ceramic, rattan, etc.)
        limit: Maximum number of villages to compare (default 5)
        
    Returns:
        List of villages with detailed comparison data, sorted by production capacity
    """
    db = get_db()
    try:
        # Find villages with this material
        query = (
            select(
                CraftVillage.village_id,
                CraftVillage.village_name,
                CraftVillage.location,
                CraftVillage.region,
                CraftVillage.scale,
                CraftVillage.certifications,
                Material.material_name,
                VillageMaterial.production_capacity,
                VillageMaterial.price_range,
            )
            .join(VillageMaterial, CraftVillage.village_id == VillageMaterial.village_id)
            .join(Material, VillageMaterial.material_id == Material.material_id)
            .where(Material.material_name.ilike(f"%{material_type}%"))
            .limit(limit)
        )
        
        result = db.execute(query)
        rows = result.fetchall()
        
        if not rows:
            return [{"message": f"No villages found working with '{material_type}'. Try: silk, bamboo, hemp, lacquer, ceramic, rattan."}]
        
        # Get market segments for each village
        comparisons = []
        for row in rows:
            # Fetch the village object to get array fields
            village = db.execute(
                select(CraftVillage).where(CraftVillage.village_id == row[0])
            ).scalar_one_or_none()
            
            # Market segments and characteristics are now arrays
            market_segments = village.market_segments if village else []
            characteristics = village.characteristics if village else []
            
            comparisons.append({
                "village_id": row[0],
                "village_name": row[1],
                "location": row[2],
                "region": row[3],
                "scale": row[4],
                "material": row[6],
                "production_capacity": row[7],
                "price_range": row[8],
                "certifications": row[5],
                "market_segments": market_segments,
                "characteristics": characteristics,
            })
        
        return comparisons
        
    finally:
        db.close()


# Export tools list for agent
VILLAGE_TOOLS = [
    search_villages, 
    get_village_details, 
    semantic_search,
    find_similar_villages,
    compare_materials,
]
