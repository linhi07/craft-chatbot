"""Test script for intent classification and entity extraction."""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.intent_classifier import classify_intent, format_intent_summary


# Test cases covering various scenarios
TEST_QUERIES = [
    # Vietnamese - Recommendation intent
    "Tôi muốn làm túi xách boho từ lụa",
    "Tìm làng nghề dệt thủ công ở miền Bắc",
    "Cần vật liệu tre cho sản phẩm thân thiện môi trường",
    "Gợi ý làng nghề truyền thống làm khăn choàng",
    
    # English - Recommendation intent
    "I need silk villages for making boho bags",
    "Find eco-friendly bamboo craft villages",
    "Suggest traditional textile villages in Northern Vietnam",
    "Looking for handwoven hemp materials",
    
    # Vietnamese - Information intent
    "Làng Lụa Vạn Phúc là gì?",
    "Cho tôi biết thêm về làng gốm Bát Tràng",
    "Thông tin chi tiết về sơn mài",
    
    # English - Information intent
    "What is Van Phuc Silk Village?",
    "Tell me about Bat Trang Ceramic Village",
    "Details about lacquerware crafts",
    
    # Vietnamese - Comparison intent
    "So sánh lụa và lanh",
    "Khác nhau giữa tre và mây là gì?",
    "Làng nào tốt hơn cho túi xách cao cấp?",
    
    # English - Comparison intent
    "Compare silk vs hemp villages",
    "What's the difference between rattan and bamboo?",
    "Which village is better for luxury bags?",
    
    # General chat
    "Xin chào",
    "Hello",
    "Cảm ơn bạn",
    "Thank you",
]


async def test_intent_classification():
    """Test intent classification with various queries."""
    print("=" * 80)
    print("INTENT CLASSIFICATION & ENTITY EXTRACTION TEST")
    print("=" * 80)
    print()
    
    for i, query in enumerate(TEST_QUERIES, 1):
        print(f"\n{'=' * 80}")
        print(f"Test {i}/{len(TEST_QUERIES)}")
        print(f"{'=' * 80}")
        print(f"Query: {query}")
        print("-" * 80)
        
        try:
            # Classify intent
            result = await classify_intent(query)
            
            # Print formatted summary
            print(format_intent_summary(result))
            
            # Print raw result for debugging
            print("\nRaw Result:")
            print(f"  Intent: {result.intent}")
            print(f"  Confidence: {result.confidence:.2%}")
            print(f"  Reasoning: {result.reasoning}")
            
            if result.extracted_info.model_dump(exclude_none=True):
                print("\n  Extracted Information:")
                for key, value in result.extracted_info.model_dump(exclude_none=True).items():
                    print(f"    {key}: {value}")
            
            # Determine if classification looks correct
            if result.confidence > 0.6:
                print("\n✅ High confidence classification")
            elif result.confidence > 0.4:
                print("\n⚠️  Medium confidence - may need review")
            else:
                print("\n❌ Low confidence - classification uncertain")
                
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("Testing Complete!")
    print("=" * 80)


async def test_single_query(query: str):
    """Test a single query interactively."""
    print(f"\nTesting query: {query}")
    print("-" * 80)
    
    result = await classify_intent(query)
    print(format_intent_summary(result))
    
    return result


if __name__ == "__main__":
    # Check if running with a specific query
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        asyncio.run(test_single_query(query))
    else:
        # Run full test suite
        asyncio.run(test_intent_classification())
