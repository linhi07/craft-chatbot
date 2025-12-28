#!/bin/bash
# Phase 2 Verification Script - Recommendation Engine
# Run this script to verify Phase 2 implementation

echo "========================================"
echo "Phase 2 Verification - Recommendation Engine"
echo "========================================"
echo ""

# Check if we're in the craft-chatbot directory
if [ ! -f "app/services/recommendation_engine.py" ]; then
    echo "❌ Error: Run this script from the craft-chatbot directory"
    exit 1
fi

echo "✓ Found recommendation_engine.py"
echo ""

# Check if embeddings are generated
echo "📊 Checking if village embeddings exist..."
docker exec vietnam_artisan_db psql -U postgres -d vietnam_artisan -t -c \
  "SELECT COUNT(*) FROM craft_villages WHERE content_embedding IS NOT NULL;" | xargs

EMBEDDING_COUNT=$(docker exec vietnam_artisan_db psql -U postgres -d vietnam_artisan -t -c \
  "SELECT COUNT(*) FROM craft_villages WHERE content_embedding IS NOT NULL;" | xargs)

if [ "$EMBEDDING_COUNT" -eq "0" ]; then
    echo "⚠️  No embeddings found. Generate embeddings first:"
    echo "   python3 -m app.scripts.generate_embeddings"
    echo ""
else
    echo "✓ Found $EMBEDDING_COUNT villages with embeddings"
    echo ""
fi

# Run recommendation tests
echo "🧪 Running Recommendation Engine Tests..."
echo "========================================="
echo ""

echo "Test 1: Vietnamese Query - Silk Boho Bags"
python3 -m app.scripts.test_recommendations "Tôi muốn làm túi xách boho từ lụa" 2>/dev/null || echo "Error running test"
echo ""

echo "Test 2: English Query - Eco-friendly Bamboo"
python3 -m app.scripts.test_recommendations "Find eco-friendly bamboo craft villages" 2>/dev/null || echo "Error running test"
echo ""

echo "Test 3: Manual Extraction Test"
python3 -m app.scripts.test_recommendations --manual 2>/dev/null || echo "Error running test"
echo ""

echo "========================================="
echo "Phase 2 Verification Complete"
echo "========================================="
echo ""
echo "Next Steps:"
echo "1. Review the recommendation results above"
echo "2. Check that scores are between 0.0-1.0"
echo "3. Verify reasons explain the matches"
echo "4. If all tests pass, proceed to Phase 3"
echo ""
echo "To run full test suite:"
echo "  python3 -m app.scripts.test_recommendations"
echo ""
echo "To test API endpoint with recommendations:"
echo "  # Start server:"
echo "  uvicorn app.main:app --reload --port 8000"
echo ""
echo "  # In another terminal:"
echo "  curl -X POST http://localhost:8000/api/chat \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"message\": \"Tôi muốn làm túi xách boho từ lụa\"}' | jq"
echo ""
