"""Embedding service using sentence-transformers for Vietnamese text."""
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Optional
import numpy as np
from app.db.database import SessionLocal
from app.models.village import (
    CraftVillage,
    VillageMaterial,
    Material,
)

# Use English-optimized model (faster, better for English-only data)
MODEL_NAME = "all-MiniLM-L6-v2"
_model: Optional[SentenceTransformer] = None


def get_model() -> SentenceTransformer:
    """Get or initialize the embedding model (singleton)."""
    global _model
    if _model is None:
        print(f"🔄 Loading embedding model: {MODEL_NAME}")
        _model = SentenceTransformer(MODEL_NAME)
        print(f"✅ Model loaded: {MODEL_NAME}")
    return _model


def build_embedding_text(
    village_name: str,
    description: str = None,
    inspirational_story: str = None,
    location: str = None,
    region: str = None,
    scale: str = None,
    certifications: str = None,
    categories: list[str] = None,
    characteristics: list[str] = None,
    market_segments: list[str] = None,
    materials: list[str] = None,
    # New fields for enhanced semantic search
    craft_type: str = None,
    key_products: str = None,
    techniques: str = None,
    production_capacity: str = None,
    estimated_completion_time: str = None,
) -> str:
    """
    Build combined text for embedding from village data.
    
    Includes all searchable fields to enable semantic matching on:
    - Village name and description
    - Story and cultural context
    - Location and region
    - Product categories and characteristics
    - Materials and market positioning
    - Craft type, products, techniques, and production info
    """
    parts = [
        village_name,
        description or "",
        inspirational_story or "",
        f"Location: {location}" if location else "",
        f"Region: {region}" if region else "",
        f"Scale: {scale}" if scale else "",
        f"Certifications: {certifications}" if certifications else "",
        f"Product Categories: {', '.join(categories)}" if categories else "",
        f"Characteristics: {', '.join(characteristics)}" if characteristics else "",
        f"Market Segments: {', '.join(market_segments)}" if market_segments else "",
        f"Materials: {', '.join(materials)}" if materials else "",
        # New fields for village detail
        f"Craft Type: {craft_type}" if craft_type else "",
        f"Key Products: {key_products}" if key_products else "",
        f"Techniques: {techniques}" if techniques else "",
        f"Production Capacity: {production_capacity}" if production_capacity else "",
        f"Estimated Completion Time: {estimated_completion_time}" if estimated_completion_time else "",
    ]
    return " ".join(filter(None, parts))


def generate_embedding(content: str) -> list[float]:
    """Generate embedding vector for text."""
    model = get_model()
    embedding = model.encode(content)
    return embedding.tolist()


def generate_village_embedding(village_id: int, db: Session = None) -> list[float]:
    """Generate and save embedding for a specific village."""
    close_db = False
    if db is None:
        db = SessionLocal()
        close_db = True
    
    try:
        # Get village
        village = db.query(CraftVillage).filter(
            CraftVillage.village_id == village_id
        ).first()
        
        if not village:
            raise ValueError(f"Village not found: {village_id}")
        
        # Get related data from arrays and relationships
        categories = village.categories or []
        characteristics = village.characteristics or []
        markets = village.market_segments or []
        
        materials = [m.material_name for m in db.query(Material).join(
            VillageMaterial
        ).filter(
            VillageMaterial.village_id == village_id
        ).all()]
        
        # Build embedding text
        content_text = build_embedding_text(
            village_name=village.village_name,
            description=village.description,
            inspirational_story=village.inspirational_story,
            location=village.location,
            region=village.region,
            scale=village.scale,
            certifications=village.certifications,
            categories=categories,
            characteristics=characteristics,
            market_segments=markets,
            materials=materials,
            # New fields for enhanced semantic search
            craft_type=village.craft_type,
            key_products=village.key_products,
            techniques=village.techniques,
            production_capacity=village.production_capacity,
            estimated_completion_time=village.estimated_completion_time,
        )
        
        # Generate embedding
        embedding = generate_embedding(content_text)
        
        # Save to database using raw SQL (pgvector format)
        embedding_str = "[" + ",".join(map(str, embedding)) + "]"
        db.execute(
            text("UPDATE craft_villages SET content_embedding = :embedding WHERE village_id = :id"),
            {"embedding": embedding_str, "id": village_id}
        )
        db.commit()
        
        return embedding
        
    finally:
        if close_db:
            db.close()


def generate_all_embeddings() -> int:
    """Generate embeddings for all villages. Returns count of villages processed."""
    db = SessionLocal()
    try:
        # Get all village IDs
        villages = db.query(CraftVillage.village_id).all()
        count = 0
        
        for (village_id,) in villages:
            generate_village_embedding(village_id, db)
            count += 1
            print(f"  ✅ Generated embedding for village {village_id}")
        
        print(f"🎉 Generated embeddings for {count} villages")
        return count
        
    finally:
        db.close()


def generate_missing_embeddings() -> int:
    """Generate embeddings only for villages with null content_embedding."""
    db = SessionLocal()
    try:
        # Get villages without embeddings
        result = db.execute(
            text("SELECT village_id FROM craft_villages WHERE content_embedding IS NULL")
        )
        village_ids = [row[0] for row in result]
        
        count = 0
        for village_id in village_ids:
            generate_village_embedding(village_id, db)
            count += 1
            print(f"  ✅ Generated embedding for village {village_id}")
        
        print(f"🎉 Generated {count} missing embeddings")
        return count
        
    finally:
        db.close()
