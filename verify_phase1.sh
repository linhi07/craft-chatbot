#!/bin/bash
# Phase 1 Verification Script - Intent Classification & Entity Extraction
# Run this script to verify Phase 1 implementation

echo "========================================"
echo "Phase 1 Verification - Intent Classification"
echo "========================================"
echo ""

# Check if we're in the craft-chatbot directory
if [ ! -f "app/services/intent_classifier.py" ]; then
    echo "❌ Error: Run this script from the craft-chatbot directory"
    exit 1
fi

echo "✓ Found intent_classifier.py"
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found. Copy .env.example to .env and configure it."
    echo "   Required: GEMINI_API_KEY"
    exit 1
fi

echo "✓ Found .env configuration"
echo ""

# Apply database migration
echo "📊 Applying database migration..."
if [ -f "app/db/migrations/001_add_metadata_column.sql" ]; then
    echo "   Migration file found: 001_add_metadata_column.sql"
    echo "   Run manually: psql -d <your_database> -f app/db/migrations/001_add_metadata_column.sql"
else
    echo "❌ Migration file not found"
fi
echo ""

# Run intent classification tests
echo "🧪 Running Intent Classification Tests..."
echo "========================================="
echo ""

# Test with a simple query
echo "Test 1: Vietnamese Recommendation Query"
python3 -m app.scripts.test_intent_classification "Tôi muốn làm túi xách boho từ lụa"
echo ""

echo "Test 2: English Recommendation Query"
python3 -m app.scripts.test_intent_classification "I need eco-friendly bamboo villages"
echo ""

echo "Test 3: Information Query"
python3 -m app.scripts.test_intent_classification "Tell me about Van Phuc Silk Village"
echo ""

echo "Test 4: Comparison Query"
python3 -m app.scripts.test_intent_classification "Compare silk vs hemp villages"
echo ""

echo "========================================="
echo "Phase 1 Verification Complete"
echo "========================================="
echo ""
echo "Next Steps:"
echo "1. Review the test results above"
echo "2. Check intent classification accuracy"
echo "3. Verify extracted entities are correct"
echo "4. If all tests pass, proceed to Phase 2"
echo ""
echo "To run full test suite:"
echo "  python3 -m app.scripts.test_intent_classification"
echo ""
echo "To test API endpoint:"
echo "  curl -X POST http://localhost:8000/api/chat \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"message\": \"Tôi muốn làm túi xách boho từ lụa\"}'"
echo ""
