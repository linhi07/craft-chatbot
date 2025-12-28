"""Test script for recommendation engine."""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.recommendation_engine import get_recommendation_engine
from app.services.intent_classifier import classify_intent, ExtractedInfo


# Test queries for recommendations
TEST_QUERIES = [
    # Vietnamese queries
    "Tôi muốn làm túi xách boho từ lụa",
    "Tìm làng nghề dệt thủ công ở miền Bắc",
    "Cần vật liệu tre cho sản phẩm thân thiện môi trường",
    "Gợi ý làng nghề truyền thống làm khăn choàng lụa",
    
    # English queries
    "I need silk villages for making boho bags",
    "Find eco-friendly bamboo craft villages",
    "Suggest traditional textile villages in Northern Vietnam",
    "Looking for handwoven hemp materials for sustainable fashion",
]


async def test_recommendations():
    """Test recommendation engine with various queries."""
    print("=" * 80)
    print("RECOMMENDATION ENGINE TEST")
    print("=" * 80)
    print()
    
    engine = get_recommendation_engine()
    
    try:
        for i, query in enumerate(TEST_QUERIES, 1):
            print(f"\n{'=' * 80}")
            print(f"Test {i}/{len(TEST_QUERIES)}")
            print(f"{'=' * 80}")
            print(f"Query: {query}")
            print("-" * 80)
            
            try:
                # Step 1: Classify intent
                intent_result = await classify_intent(query)
                print(f"\nIntent: {intent_result.intent} (confidence: {intent_result.confidence:.0%})")
                
                # Step 2: Get recommendations
                print(f"\nGenerating recommendations...")
                recommendations = engine.get_recommendations(
                    extracted_info=intent_result.extracted_info,
                    query_text=query,
                    limit=5,
                    min_score=0.3
                )
                
                print(f"\n✅ Found {len(recommendations)} recommendations")
                print("=" * 80)
                
                # Display recommendations
                for j, rec in enumerate(recommendations, 1):
                    print(f"\n{j}. {rec.village_name} ⭐ {rec.match_score:.0%}")
                    print(f"   📍 {rec.location} ({rec.region.replace('_', ' ').title()})")
                    print(f"   📏 Scale: {rec.scale}")
                    
                    if rec.materials:
                        print(f"   🧵 Materials: {', '.join(rec.materials[:3])}")
                    
                    if rec.reasons:
                        print(f"   💡 Why recommended:")
                        for reason in rec.reasons:
                            print(f"      • {reason.description} (weight: {reason.weight:.0%})")
                    
                    print(f"   📝 {rec.description[:150]}...")
                    
                    if rec.suggested_actions:
                        actions = ', '.join(rec.suggested_actions)
                        print(f"   🎯 Actions: {actions}")
                
                # Show extracted info
                print(f"\n{'─' * 80}")
                print("Extracted Information:")
                extracted_dict = intent_result.extracted_info.model_dump(exclude_none=True)
                if extracted_dict:
                    for key, value in extracted_dict.items():
                        print(f"  {key}: {value}")
                else:
                    print("  No specific filters extracted")
                    
            except Exception as e:
                print(f"\n❌ Error: {str(e)}")
                import traceback
                traceback.print_exc()
        
        print("\n" + "=" * 80)
        print("Testing Complete!")
        print("=" * 80)
        
    finally:
        engine.close()


async def test_single_query(query: str):
    """Test recommendations for a single query."""
    print(f"\nTesting query: {query}")
    print("-" * 80)
    
    engine = get_recommendation_engine()
    
    try:
        # Classify intent
        intent_result = await classify_intent(query)
        print(f"Intent: {intent_result.intent} ({intent_result.confidence:.0%})")
        
        # Get recommendations
        recommendations = engine.get_recommendations(
            extracted_info=intent_result.extracted_info,
            query_text=query,
            limit=5
        )
        
        print(f"\nFound {len(recommendations)} recommendations:\n")
        
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. {rec.village_name} - {rec.match_score:.0%} match")
            print(f"   {rec.location}")
            if rec.reasons:
                for reason in rec.reasons[:3]:  # Show top 3 reasons
                    print(f"   • {reason.description}")
            print()
        
        return recommendations
        
    finally:
        engine.close()


async def test_with_manual_extraction():
    """Test with manually created ExtractedInfo."""
    print("\n" + "=" * 80)
    print("MANUAL EXTRACTION TEST")
    print("=" * 80)
    
    # Create manual extraction
    extracted_info = ExtractedInfo(
        product_type="bag",
        style=["boho"],
        material=["silk"],
        region="NORTHERN_VIETNAM",
        characteristics=["HANDWOVEN", "ECO_FRIENDLY"]
    )
    
    print("\nManual ExtractedInfo:")
    print(extracted_info.model_dump(exclude_none=True))
    print()
    
    engine = get_recommendation_engine()
    
    try:
        recommendations = engine.get_recommendations(
            extracted_info=extracted_info,
            query_text="boho silk bags from Northern Vietnam",
            limit=5
        )
        
        print(f"\nFound {len(recommendations)} recommendations\n")
        
        for i, rec in enumerate(recommendations, 1):
            print(f"{i}. {rec.village_name} ({rec.match_score:.0%})")
            for reason in rec.reasons:
                print(f"   - {reason.description}")
            print()
            
    finally:
        engine.close()


if __name__ == "__main__":
    import sys
    
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--manual":
            # Test with manual extraction
            asyncio.run(test_with_manual_extraction())
        else:
            # Test single query
            query = " ".join(sys.argv[1:])
            asyncio.run(test_single_query(query))
    else:
        # Run full test suite
        asyncio.run(test_recommendations())
