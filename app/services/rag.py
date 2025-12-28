"""RAG service for semantic search using pgvector."""
from sqlalchemy import text
from typing import Optional
from app.db.database import SessionLocal
from app.services.embeddings import generate_embedding


def semantic_search_villages(
    query: str,
    limit: int = 5,
    similarity_threshold: float = 0.3
) -> list[dict]:
    """
    Search villages by semantic similarity using pgvector.
    
    Args:
        query: Natural language search query
        limit: Maximum number of results
        similarity_threshold: Minimum similarity score (0-1)
        
    Returns:
        List of villages ordered by similarity, with similarity scores
    """
    db = SessionLocal()
    try:
        # Generate embedding for query
        query_embedding = generate_embedding(query)
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
        
        # Search using cosine similarity
        # Note: pgvector uses <=> for cosine distance (1 - similarity)
        # We need to use string formatting for the vector literal since
        # SQLAlchemy parameter binding doesn't work with ::vector cast
        sql = text(f"""
            SELECT 
                village_id,
                village_name,
                location,
                region,
                scale,
                description,
                1 - (content_embedding <=> '{embedding_str}'::vector) as similarity
            FROM craft_villages
            WHERE content_embedding IS NOT NULL
            ORDER BY content_embedding <=> '{embedding_str}'::vector
            LIMIT :limit
        """)
        
        result = db.execute(sql, {"limit": limit})
        
        villages = []
        for row in result:
            similarity = float(row[6]) if row[6] else 0
            
            # Filter by threshold
            if similarity < similarity_threshold:
                continue
                
            villages.append({
                "village_id": row[0],
                "village_name": row[1],
                "location": row[2],
                "region": row[3],
                "scale": row[4],
                "description": row[5][:200] + "..." if row[5] and len(row[5]) > 200 else row[5],
                "similarity_score": round(similarity, 3),
            })
        
        return villages
        
    finally:
        db.close()


def find_similar_villages(village_id: int, limit: int = 5) -> list[dict]:
    """
    Find villages similar to a given village.
    
    Useful for "you might also like" recommendations.
    
    Args:
        village_id: The reference village ID
        limit: Maximum number of similar villages to return
        
    Returns:
        List of similar villages with similarity scores
    """
    db = SessionLocal()
    try:
        # Get the reference village's embedding
        result = db.execute(
            text("""
                SELECT content_embedding 
                FROM craft_villages 
                WHERE village_id = :id
            """),
            {"id": village_id}
        )
        row = result.fetchone()
        
        if not row or not row[0]:
            return []
        
        # Search for similar villages (excluding the reference)
        result = db.execute(
            text("""
                SELECT 
                    village_id,
                    village_name,
                    location,
                    region,
                    1 - (content_embedding <=> (
                        SELECT content_embedding 
                        FROM craft_villages 
                        WHERE village_id = :ref_id
                    )) as similarity
                FROM craft_villages
                WHERE village_id != :ref_id
                  AND content_embedding IS NOT NULL
                ORDER BY content_embedding <=> (
                    SELECT content_embedding 
                    FROM craft_villages 
                    WHERE village_id = :ref_id
                )
                LIMIT :limit
            """),
            {"ref_id": village_id, "limit": limit}
        )
        
        return [
            {
                "village_id": row[0],
                "village_name": row[1],
                "location": row[2],
                "region": row[3],
                "similarity_score": round(float(row[4]), 3) if row[4] else 0,
            }
            for row in result
        ]
        
    finally:
        db.close()
