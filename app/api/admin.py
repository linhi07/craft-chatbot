"""Admin API endpoints for embedding management."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.services.embeddings import generate_all_embeddings, generate_missing_embeddings, generate_village_embedding

router = APIRouter(prefix="/api/admin", tags=["admin"])


class EmbeddingResponse(BaseModel):
    """Response model for embedding generation."""
    message: str
    count: int


class SingleEmbeddingRequest(BaseModel):
    """Request model for single village embedding."""
    village_id: int


@router.post("/embeddings/generate-all", response_model=EmbeddingResponse)
async def generate_all_embeddings_endpoint():
    """
    Generate embeddings for ALL villages.
    
    This will regenerate embeddings even if they already exist.
    Use for initial setup or complete refresh.
    
    ⚠️ This may take a while for large datasets.
    """
    try:
        count = generate_all_embeddings()
        return EmbeddingResponse(
            message=f"Successfully generated embeddings for {count} villages",
            count=count
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating embeddings: {str(e)}"
        )


@router.post("/embeddings/generate-missing", response_model=EmbeddingResponse)
async def generate_missing_embeddings_endpoint():
    """
    Generate embeddings only for villages with NULL content_embedding.
    
    Use this to fill in new villages without regenerating existing ones.
    More efficient than generate-all for incremental updates.
    """
    try:
        count = generate_missing_embeddings()
        return EmbeddingResponse(
            message=f"Successfully generated {count} missing embeddings",
            count=count
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating embeddings: {str(e)}"
        )


@router.post("/embeddings/generate-single", response_model=EmbeddingResponse)
async def generate_single_embedding_endpoint(request: SingleEmbeddingRequest):
    """
    Generate or regenerate embedding for a specific village.
    
    Use after updating a village's content to refresh its embedding.
    """
    try:
        generate_village_embedding(request.village_id)
        return EmbeddingResponse(
            message=f"Successfully generated embedding for village {request.village_id}",
            count=1
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating embedding: {str(e)}"
        )
