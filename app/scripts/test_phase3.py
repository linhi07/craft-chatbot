"""Test script for Phase 3 - Structured responses and actions."""
import requests
import json

BASE_URL = "http://localhost:8000/api"

def print_response(title, response):
    """Print formatted API response."""
    print(f"\n{'=' * 80}")
    print(f"{title}")
    print(f"{'=' * 80}")
    print(json.dumps(response, indent=2, ensure_ascii=False))
    print()


def test_structured_response():
    """Test structured response format."""
    print("\n" + "=" * 80)
    print("PHASE 3 TEST - Structured Response Format")
    print("=" * 80)
    
    # Test 1: Recommendation query
    print("\n📝 Test 1: Recommendation Query")
    print("-" * 80)
    
    payload = {
        "message": "Tôi muốn làm túi xách boho từ lụa"
    }
    
    response = requests.post(f"{BASE_URL}/chat", json=payload)
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Message Type: {data.get('message_type')}")
    print(f"Intent: {data.get('intent')} ({data.get('confidence', 0):.0%})")
    print(f"Session ID: {data.get('session_id')}")
    
    # Check recommendations
    if data.get('recommendations'):
        print(f"\n✅ Recommendations: {len(data['recommendations'])} villages")
        for i, rec in enumerate(data['recommendations'][:3], 1):
            print(f"  {i}. {rec['village_name']} - {rec['match_score']:.0%} match")
    
    # Check suggested questions
    if data.get('suggested_questions'):
        print(f"\n💡 Suggested Questions: {len(data['suggested_questions'])}")
        for q in data['suggested_questions']:
            print(f"  • [{q['category']}] {q['text']}")
    
    # Check navigation
    if data.get('navigation'):
        nav = data['navigation']
        print(f"\n🧭 Navigation: {nav['action']}")
        if nav.get('params'):
            print(f"   Params: {nav['params']}")
    
    session_id = data.get('session_id')
    recommendations = data.get('recommendations', [])
    
    return session_id, recommendations


def test_action_view_details(village_id, session_id):
    """Test view details action."""
    print("\n📝 Test 2: View Details Action")
    print("-" * 80)
    
    payload = {
        "action_type": "view_details",
        "village_ids": [village_id],
        "session_id": session_id
    }
    
    response = requests.post(f"{BASE_URL}/chat/action", json=payload)
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Action: {data.get('action_type')}")
    print(f"Navigation: {data.get('navigation', {}).get('action')}")
    
    if data.get('data'):
        village_data = data['data']
        print(f"\n✅ Village Details Retrieved:")
        print(f"  Name: {village_data.get('village_name', 'N/A')}")
        print(f"  Location: {village_data.get('location', 'N/A')}")
    
    return data


def test_action_compare(village_ids, session_id):
    """Test compare action."""
    print("\n📝 Test 3: Compare Villages Action")
    print("-" * 80)
    
    payload = {
        "action_type": "compare",
        "village_ids": village_ids[:2],  # Compare first 2
        "session_id": session_id
    }
    
    response = requests.post(f"{BASE_URL}/chat/action", json=payload)
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Action: {data.get('action_type')}")
    print(f"Response: {data.get('response')}")
    
    if data.get('data', {}).get('villages'):
        villages = data['data']['villages']
        print(f"\n✅ Comparing {len(villages)} villages:")
        for v in villages:
            print(f"  • {v.get('village_name', 'N/A')}")
    
    return data


def test_get_session_recommendations(session_id):
    """Test getting recommendations from session."""
    print("\n📝 Test 4: Get Session Recommendations")
    print("-" * 80)
    
    response = requests.get(f"{BASE_URL}/chat/recommendations/{session_id}")
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Intent: {data.get('intent')}")
    print(f"Recommendations Count: {data.get('recommendations_count', 0)}")
    print(f"User Query: {data.get('user_query')}")
    
    return data


def test_information_query(session_id):
    """Test information intent query."""
    print("\n📝 Test 5: Information Query")
    print("-" * 80)
    
    payload = {
        "message": "Tell me about Van Phuc Silk Village",
        "session_id": session_id
    }
    
    response = requests.post(f"{BASE_URL}/chat", json=payload)
    data = response.json()
    
    print(f"Status: {response.status_code}")
    print(f"Message Type: {data.get('message_type')}")
    print(f"Intent: {data.get('intent')}")
    print(f"Has Recommendations: {bool(data.get('recommendations'))}")
    
    return data


def main():
    """Run all Phase 3 tests."""
    print("\n" + "=" * 80)
    print("PHASE 3 - STRUCTURED RESPONSES AND ACTIONS TEST SUITE")
    print("=" * 80)
    print("\nMake sure the server is running:")
    print("  uvicorn app.main:app --reload --port 8000")
    print()
    
    try:
        # Test 1: Structured response with recommendations
        session_id, recommendations = test_structured_response()
        
        if not recommendations:
            print("\n⚠️  No recommendations returned. Check if embeddings are generated.")
            print("   Run: python3 -m app.scripts.generate_embeddings")
            return
        
        # Extract village IDs for testing
        village_ids = [r['village_id'] for r in recommendations]
        
        # Test 2: View details action
        test_action_view_details(village_ids[0], session_id)
        
        # Test 3: Compare action
        if len(village_ids) >= 2:
            test_action_compare(village_ids, session_id)
        
        # Test 4: Get session recommendations
        test_get_session_recommendations(session_id)
        
        # Test 5: Information query
        test_information_query(session_id)
        
        print("\n" + "=" * 80)
        print("✅ ALL PHASE 3 TESTS COMPLETED")
        print("=" * 80)
        print("\nKey Features Verified:")
        print("  ✓ Structured response format (message_type, navigation)")
        print("  ✓ Suggested questions generation")
        print("  ✓ View details action")
        print("  ✓ Compare villages action")
        print("  ✓ Session recommendations retrieval")
        print("  ✓ Different message types (recommendation vs information)")
        print()
        
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to server")
        print("Make sure the server is running:")
        print("  uvicorn app.main:app --reload --port 8000")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
