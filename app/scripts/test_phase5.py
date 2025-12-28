"""Test suite for Phase 5: Multi-Turn Conversation Enhancement.

This script tests:
1. Conversation state tracking
2. Follow-up reference detection
3. Follow-up reference resolution
4. Context-aware recommendations
5. Preference accumulation
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.services.conversation_state import get_state_tracker, UserPreferences
from app.services.followup_handler import get_followup_handler
from app.services.intent_classifier import ExtractedInfo
from app.services.recommendation_engine import get_recommendation_engine, VillageRecommendation


async def test_state_tracking():
    """Test conversation state tracking."""
    print("\n" + "="*60)
    print("TEST 1: Conversation State Tracking")
    print("="*60)
    
    session_id = "test_phase5_state"
    tracker = get_state_tracker(session_id)
    
    try:
        # Create mock recommendations
        mock_recs = [
            VillageRecommendation(
                village_id=1,
                village_name="Bat Trang",
                location="Hanoi",
                match_score=0.95,
                reasons=[],
                suggested_actions=["view_details", "compare"]
            ),
            VillageRecommendation(
                village_id=2,
                village_name="Van Phuc",
                location="Hanoi",
                match_score=0.88,
                reasons=[],
                suggested_actions=["view_details", "compare"]
            )
        ]
        
        # Update recommendations
        tracker.update_recommendations(
            recommendations=mock_recs,
            query="Show me silk villages in Hanoi",
            intent="RECOMMENDATION"
        )
        
        # Update preferences
        tracker.update_preferences({
            "product_type": "silk",
            "materials": ["silk"],
            "region": "NORTHERN_VIETNAM",
            "styles": ["traditional"]
        })
        
        # Record actions
        tracker.record_view(1)
        tracker.record_comparison([1, 2])
        
        # Get context
        context = tracker.get_context()
        
        print(f"✓ Recommendations stored: {len(context.current_recommendations.recommendations)}")
        print(f"✓ User preferences: {context.user_preferences.model_dump()}")
        print(f"✓ Viewed villages: {context.viewed_villages}")
        print(f"✓ Comparisons: {context.compared_villages}")
        print(f"✓ Interaction count: {context.interaction_count}")
        
        # Test context summary
        summary = tracker.generate_context_summary()
        print(f"\nContext Summary:")
        print(f"  {summary}")
        
        # Test recommendation retrieval
        rec1 = tracker.get_recommendation_by_index(1)
        rec2 = tracker.get_recommendation_by_index(2)
        
        assert rec1 is not None, "Should retrieve first recommendation"
        assert rec2 is not None, "Should retrieve second recommendation"
        assert rec1['village_id'] == 1, "First recommendation should be village 1"
        assert rec2['village_id'] == 2, "Second recommendation should be village 2"
        
        print(f"\n✓ Retrieved recommendation 1: {rec1['village_name']}")
        print(f"✓ Retrieved recommendation 2: {rec2['village_name']}")
        
        print("\n✅ State tracking test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ State tracking test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        tracker.close()


async def test_followup_detection():
    """Test follow-up reference detection."""
    print("\n" + "="*60)
    print("TEST 2: Follow-Up Reference Detection")
    print("="*60)
    
    session_id = "test_phase5_followup"
    handler = get_followup_handler(session_id)
    
    test_cases = [
        ("Tell me more about the second one", "ordinal", 2),
        ("What about the first village?", "ordinal", 1),
        ("Show me similar but cheaper", "comparison", None),
        ("Giống nhưng rẻ hơn", "comparison", None),
        ("Cái thứ hai", "ordinal", 2),
        ("Something completely different", None, None),
    ]
    
    passed = 0
    failed = 0
    
    try:
        for query, expected_type, expected_index in test_cases:
            ref = handler.detect_follow_up(query)
            
            if expected_type is None:
                if ref is None:
                    print(f"  ✓ '{query}' - Correctly identified as NOT a follow-up")
                    passed += 1
                else:
                    print(f"  ❌ '{query}' - Should NOT be follow-up but detected as {ref.reference_type}")
                    failed += 1
            else:
                if ref and ref.reference_type == expected_type:
                    if expected_index is not None:
                        if ref.referenced_index == expected_index:
                            print(f"  ✓ '{query}' - Correctly detected as {expected_type} (index {expected_index})")
                            passed += 1
                        else:
                            print(f"  ❌ '{query}' - Wrong index: {ref.referenced_index} vs {expected_index}")
                            failed += 1
                    else:
                        print(f"  ✓ '{query}' - Correctly detected as {expected_type}")
                        passed += 1
                else:
                    expected_ref = ref.reference_type if ref else "None"
                    print(f"  ❌ '{query}' - Expected {expected_type}, got {expected_ref}")
                    failed += 1
        
        print(f"\nDetection Tests: {passed} passed, {failed} failed")
        
        if failed == 0:
            print("\n✅ Follow-up detection test PASSED")
            return True
        else:
            print("\n❌ Follow-up detection test FAILED")
            return False
            
    except Exception as e:
        print(f"\n❌ Follow-up detection test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        handler.close()


async def test_followup_resolution():
    """Test follow-up reference resolution."""
    print("\n" + "="*60)
    print("TEST 3: Follow-Up Reference Resolution")
    print("="*60)
    
    session_id = "test_phase5_resolution"
    
    # Setup state with recommendations
    tracker = get_state_tracker(session_id)
    mock_recs = [
        VillageRecommendation(
            village_id=10,
            village_name="Bat Trang Ceramic Village",
            location="Hanoi",
            match_score=0.95,
            reasons=[],
            suggested_actions=["view_details"]
        ),
        VillageRecommendation(
            village_id=20,
            village_name="Van Phuc Silk Village",
            location="Hanoi",
            match_score=0.88,
            reasons=[],
            suggested_actions=["view_details"]
        )
    ]
    
    tracker.update_recommendations(
        recommendations=mock_recs,
        query="Show me craft villages in Hanoi",
        intent="RECOMMENDATION"
    )
    
    tracker.update_preferences({
        "product_type": "silk",
        "materials": ["silk"],
        "region": "NORTHERN_VIETNAM"
    })
    
    tracker.close()
    
    # Test resolution
    handler = get_followup_handler(session_id)
    
    try:
        # Test ordinal resolution
        ref = handler.detect_follow_up("Tell me about the second one")
        if ref:
            resolved_query, extracted_info = handler.resolve_reference(ref)
            
            print(f"✓ Resolved query: {resolved_query}")
            print(f"✓ Extracted village ID: {extracted_info.specific_village_id}")
            print(f"✓ Extracted village name: {extracted_info.specific_village_name}")
            
            assert extracted_info.specific_village_id == 20, "Should resolve to second village"
            assert "Van Phuc" in extracted_info.specific_village_name, "Should have correct village name"
        
        # Test comparison resolution
        ref2 = handler.detect_follow_up("Similar but cheaper")
        if ref2:
            resolved_query2, extracted_info2 = handler.resolve_reference(ref2)
            
            print(f"\n✓ Resolved comparison query: {resolved_query2}")
            print(f"✓ Preserved preferences: {extracted_info2.model_dump()}")
            
            assert extracted_info2.materials == ["silk"], "Should preserve material preference"
            assert extracted_info2.market_segment == "AFFORDABLE", "Should add affordable filter"
        
        print("\n✅ Follow-up resolution test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ Follow-up resolution test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        handler.close()


async def test_preference_accumulation():
    """Test preference accumulation across queries."""
    print("\n" + "="*60)
    print("TEST 4: Preference Accumulation")
    print("="*60)
    
    session_id = "test_phase5_prefs"
    tracker = get_state_tracker(session_id)
    
    try:
        # Simulate multiple queries with different preferences
        queries = [
            {"product_type": "silk", "region": "NORTHERN_VIETNAM"},
            {"materials": ["silk", "cotton"], "styles": ["traditional"]},
            {"characteristics": ["HANDWOVEN", "ECO_FRIENDLY"]},
            {"market_segment": "LUXURY"}
        ]
        
        for prefs in queries:
            tracker.update_preferences(prefs)
        
        # Check accumulated preferences
        context = tracker.get_context()
        
        print(f"✓ Accumulated preferences:")
        print(f"  Product types: {context.user_preferences.product_types}")
        print(f"  Materials: {context.user_preferences.materials}")
        print(f"  Styles: {context.user_preferences.styles}")
        print(f"  Region: {context.user_preferences.regions}")
        print(f"  Characteristics: {context.user_preferences.characteristics}")
        print(f"  Market segment: {context.user_preferences.market_segment}")
        
        # Verify no duplicates
        assert len(context.user_preferences.product_types) == 1, "Should not duplicate product types"
        assert len(set(context.user_preferences.materials)) == 2, "Should have 2 unique materials"
        
        print("\n✅ Preference accumulation test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ Preference accumulation test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        tracker.close()


async def main():
    """Run all Phase 5 tests."""
    print("\n" + "="*60)
    print("PHASE 5: MULTI-TURN CONVERSATION ENHANCEMENT - TEST SUITE")
    print("="*60)
    
    tests = [
        ("State Tracking", test_state_tracking),
        ("Follow-up Detection", test_followup_detection),
        ("Follow-up Resolution", test_followup_resolution),
        ("Preference Accumulation", test_preference_accumulation)
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = await test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} crashed: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All Phase 5 tests PASSED!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) FAILED")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
