"""Test suite for Phase 4: Action Routing System.

This script tests:
1. View details action
2. Compare villages action
3. Continue chat action
4. Action validation
5. Action history logging
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.services.action_handler import ActionHandler, ActionRequest
from app.db.database import SessionLocal


async def test_view_details():
    """Test view details action."""
    print("\n" + "="*60)
    print("TEST 1: View Details Action")
    print("="*60)
    
    db = SessionLocal()
    handler = ActionHandler(db)
    
    # First, we need a session_id - create a quick conversation
    from app.services.memory import get_memory
    memory = get_memory()
    conversation = memory.get_or_create_conversation(
        session_id="test_phase4_view",
        user_id=1
    )
    memory.close()
    
    try:
        # Test viewing details for village ID 1
        request = ActionRequest(
            action_type="view_details",
            village_ids=[1],
            session_id="test_phase4_view"
        )
        
        result = await handler.handle_action(request)
        
        print(f"✓ Action Type: {result.action_type}")
        print(f"✓ Success: {result.success}")
        print(f"✓ Message: {result.message}")
        print(f"✓ Navigation: {result.navigation.navigate_to}")
        print(f"✓ Open in: {result.navigation.open_in}")
        
        if result.data:
            village = result.data
            print(f"\nVillage Details:")
            print(f"  - Name: {village.get('name')}")
            print(f"  - Location: {village.get('location')}")
            print(f"  - Materials: {', '.join(village.get('materials', []))}")
            print(f"  - Products: {', '.join(village.get('main_products', []))}")
        
        print("\n✅ View details test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ View details test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


async def test_compare_villages():
    """Test compare villages action."""
    print("\n" + "="*60)
    print("TEST 2: Compare Villages Action")
    print("="*60)
    
    db = SessionLocal()
    handler = ActionHandler(db)
    
    # Create a session
    from app.services.memory import get_memory
    memory = get_memory()
    conversation = memory.get_or_create_conversation(
        session_id="test_phase4_compare",
        user_id=1
    )
    memory.close()
    
    try:
        # Test comparing 3 villages
        request = ActionRequest(
            action_type="compare",
            village_ids=[1, 2, 3],
            session_id="test_phase4_compare"
        )
        
        result = await handler.handle_action(request)
        
        print(f"✓ Action Type: {result.action_type}")
        print(f"✓ Success: {result.success}")
        print(f"✓ Message: {result.message}")
        print(f"✓ Navigation: {result.navigation.navigate_to}")
        print(f"✓ Open in: {result.navigation.open_in}")
        
        if result.data:
            comparison = result.data
            villages = comparison.get('villages', [])
            print(f"\nComparing {len(villages)} villages:")
            for v in villages:
                print(f"  - {v.get('name')} ({v.get('location')})")
            
            similarities = comparison.get('similarities', [])
            if similarities:
                print(f"\nSimilarities:")
                for s in similarities:
                    print(f"  • {s}")
            
            differences = comparison.get('differences', [])
            if differences:
                print(f"\nDifferences:")
                for d in differences:
                    print(f"  • {d}")
        
        print("\n✅ Compare villages test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ Compare villages test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


async def test_continue_chat():
    """Test continue chat action."""
    print("\n" + "="*60)
    print("TEST 3: Continue Chat Action")
    print("="*60)
    
    db = SessionLocal()
    handler = ActionHandler(db)
    
    # Create a session
    from app.services.memory import get_memory
    memory = get_memory()
    conversation = memory.get_or_create_conversation(
        session_id="test_phase4_chat",
        user_id=1
    )
    memory.close()
    
    try:
        # Test continuing chat with village context
        request = ActionRequest(
            action_type="continue_chat",
            village_ids=[1, 2],
            session_id="test_phase4_chat"
        )
        
        result = await handler.handle_action(request)
        
        print(f"✓ Action Type: {result.action_type}")
        print(f"✓ Success: {result.success}")
        print(f"✓ Message: {result.message}")
        print(f"✓ Navigation: {result.navigation.navigate_to}")
        print(f"✓ Context: {result.conversation_context}")
        
        if result.data:
            print(f"\nVillages in context: {', '.join(result.data.get('village_names', []))}")
        
        print("\n✅ Continue chat test PASSED")
        return True
        
    except Exception as e:
        print(f"\n❌ Continue chat test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


async def test_action_validation():
    """Test action validation rules."""
    print("\n" + "="*60)
    print("TEST 4: Action Validation")
    print("="*60)
    
    db = SessionLocal()
    handler = ActionHandler(db)
    
    # Create a session
    from app.services.memory import get_memory
    memory = get_memory()
    conversation = memory.get_or_create_conversation(
        session_id="test_phase4_validation",
        user_id=1
    )
    memory.close()
    
    test_cases = [
        {
            "name": "View details requires exactly 1 village",
            "should_fail": True,
            "request": {
                "action_type": "view_details",
                "village_ids": [1, 2],  # Too many
                "session_id": "test_phase4_validation"
            }
        },
        {
            "name": "Compare requires at least 2 villages",
            "should_fail": True,
            "request": {
                "action_type": "compare",
                "village_ids": [1],  # Too few
                "session_id": "test_phase4_validation"
            }
        },
        {
            "name": "Compare allows maximum 5 villages",
            "should_fail": True,
            "request": {
                "action_type": "compare",
                "village_ids": [1, 2, 3, 4, 5, 6],  # Too many
                "session_id": "test_phase4_validation"
            }
        }
    ]
    
    passed = 0
    failed = 0
    
    for test in test_cases:
        try:
            request = ActionRequest(**test["request"])
            result = await handler.handle_action(request)
            
            if test["should_fail"]:
                print(f"  ❌ {test['name']}: Should have failed but didn't")
                failed += 1
            else:
                print(f"  ✓ {test['name']}: Passed")
                passed += 1
                
        except ValueError as e:
            if test["should_fail"]:
                print(f"  ✓ {test['name']}: Correctly rejected - {str(e)}")
                passed += 1
            else:
                print(f"  ❌ {test['name']}: Should not have failed - {str(e)}")
                failed += 1
        except Exception as e:
            print(f"  ❌ {test['name']}: Unexpected error - {str(e)}")
            failed += 1
    
    db.close()
    
    print(f"\nValidation Tests: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n✅ Action validation test PASSED")
        return True
    else:
        print("\n❌ Action validation test FAILED")
        return False


async def test_action_history():
    """Test action history logging."""
    print("\n" + "="*60)
    print("TEST 5: Action History Logging")
    print("="*60)
    
    db = SessionLocal()
    handler = ActionHandler(db)
    
    # Create a session
    from app.services.memory import get_memory
    memory = get_memory()
    conversation = memory.get_or_create_conversation(
        session_id="test_phase4_history",
        user_id=1
    )
    memory.close()
    
    try:
        # Perform multiple actions
        actions = [
            ActionRequest(
                action_type="view_details",
                village_ids=[1],
                session_id="test_phase4_history"
            ),
            ActionRequest(
                action_type="compare",
                village_ids=[1, 2],
                session_id="test_phase4_history"
            ),
            ActionRequest(
                action_type="continue_chat",
                village_ids=[1],
                session_id="test_phase4_history"
            )
        ]
        
        for request in actions:
            await handler.handle_action(request)
        
        # Check action history
        memory = get_memory()
        conversation = memory.get_conversation("test_phase4_history")
        
        if conversation and conversation.conversation_metadata:
            action_history = conversation.conversation_metadata.get('action_history', [])
            print(f"✓ Logged {len(action_history)} actions")
            
            for i, action in enumerate(action_history, 1):
                print(f"\n  Action {i}:")
                print(f"    Type: {action['action_type']}")
                print(f"    Villages: {action['village_names']}")
                print(f"    IDs: {action['village_ids']}")
            
            if len(action_history) == len(actions):
                print("\n✅ Action history test PASSED")
                memory.close()
                return True
            else:
                print(f"\n❌ Expected {len(actions)} actions, found {len(action_history)}")
                memory.close()
                return False
        else:
            print("\n❌ No action history found")
            memory.close()
            return False
        
    except Exception as e:
        print(f"\n❌ Action history test FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


async def main():
    """Run all Phase 4 tests."""
    print("\n" + "="*60)
    print("PHASE 4: ACTION ROUTING SYSTEM - TEST SUITE")
    print("="*60)
    
    tests = [
        ("View Details", test_view_details),
        ("Compare Villages", test_compare_villages),
        ("Continue Chat", test_continue_chat),
        ("Action Validation", test_action_validation),
        ("Action History", test_action_history)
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
        print("\n🎉 All Phase 4 tests PASSED!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) FAILED")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
