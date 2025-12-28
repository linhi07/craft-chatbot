# Phase 2 Implementation Complete ✅

## Enhanced RAG for Recommendations

### What Was Implemented

#### 1. Recommendation Engine (`app/services/recommendation_engine.py`)

**Multi-Factor Scoring Algorithm:**
- **Semantic Similarity (40%)** - RAG-based semantic matching
- **Material Match (15%)** - Exact material preference matching
- **Region Match (10%)** - Geographic preference matching
- **Characteristics Match (15%)** - Handwoven, eco-friendly, etc.
- **Category Match (10%)** - Product type expertise
- **Market Segment Match (10%)** - Luxury, affordable, etc.

**Key Features:**
- Combines semantic search + filter-based search
- Returns top 3-5 recommendations with scores
- Provides detailed reasons for each recommendation
- Suggests next actions (view_details, compare, chat)

#### 2. VillageRecommendation Model

```python
VillageRecommendation:
  - village_id, village_name, location, region
  - match_score (0.0-1.0)
  - reasons: List[RecommendationReason]
  - materials, categories, characteristics
  - suggested_actions: ["view_details", "compare", "chat"]
```

#### 3. RecommendationReason Model

Each recommendation includes detailed reasons:
```python
RecommendationReason:
  - factor: "material_match", "region_match", "expertise", etc.
  - description: Human-readable explanation
  - weight: Contribution to total score
```

#### 4. Updated Chat API (`app/api/chat.py`)

- Detects RECOMMENDATION intent automatically
- Generates recommendations when confidence > 50%
- Returns recommendations in API response
- Stores recommendation count in metadata

---

### How It Works

```
User Query: "Tôi muốn làm túi xách boho từ lụa"
     ↓
Intent Classification
  Intent: RECOMMENDATION (95%)
  Extracted: product_type="bag", style=["boho"], material=["silk"]
     ↓
Recommendation Engine
  1. Semantic Search (broader candidates)
  2. Filter-based Search (exact matches)
  3. Merge & Deduplicate
  4. Multi-factor Scoring
  5. Sort by Score
  6. Return Top 5
     ↓
Response:
  {
    "recommendations": [
      {
        "village_name": "Van Phuc Silk Village",
        "match_score": 0.92,
        "reasons": [
          "Specializes in silk (15%)",
          "Located in Northern Vietnam (10%)",
          "Experienced in making bag products (10%)"
        ],
        "suggested_actions": ["view_details", "compare", "chat"]
      },
      ...
    ]
  }
```

---

### Testing & Verification

#### Step 1: Test Recommendation Engine

```bash
cd craft-chatbot

# Run full test suite
python3 -m app.scripts.test_recommendations

# Test single query
python3 -m app.scripts.test_recommendations "Tôi muốn làm túi xách boho từ lụa"

# Test with manual extraction
python3 -m app.scripts.test_recommendations --manual
```

#### Step 2: Test API Endpoint

```bash
# Start the server
uvicorn app.main:app --reload --port 8000

# Test recommendation endpoint
curl -X POST http://localhost:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "Tôi muốn làm túi xách boho từ lụa"
  }'
```

**Expected Response:**
```json
{
  "response": "...(BotCiCi's response)...",
  "session_id": "...",
  "intent": "RECOMMENDATION",
  "confidence": 0.95,
  "extracted_info": {
    "product_type": "bag",
    "style": ["boho"],
    "material": ["silk"]
  },
  "recommendations": [
    {
      "village_id": 1,
      "village_name": "Van Phuc Silk Village",
      "location": "Ha Dong, Hanoi",
      "region": "NORTHERN_VIETNAM",
      "match_score": 0.92,
      "reasons": [
        {
          "factor": "material_match",
          "description": "Specializes in silk",
          "weight": 0.15
        },
        {
          "factor": "region_match",
          "description": "Located in your preferred region: Northern Vietnam",
          "weight": 0.10
        }
      ],
      "materials": ["Silk", "Mulberry silk"],
      "suggested_actions": ["view_details", "compare", "chat"]
    }
  ]
}
```

---

### Test Cases to Verify

**Vietnamese Queries:**
- ✓ "Tôi muốn làm túi xách boho từ lụa" → Should return silk villages with bag expertise
- ✓ "Tìm làng nghề dệt thủ công ở miền Bắc" → Should filter by Northern region + handwoven
- ✓ "Cần vật liệu tre thân thiện môi trường" → Should return bamboo + eco-friendly villages

**English Queries:**
- ✓ "I need silk villages for making boho bags" → Silk + bag recommendations
- ✓ "Find eco-friendly bamboo craft villages" → Bamboo + eco-friendly characteristics
- ✓ "Suggest traditional textile villages" → Traditional style matching

**Scoring Validation:**
- ✓ Villages with exact matches score higher (>0.7)
- ✓ Semantic-only matches score medium (0.4-0.6)
- ✓ Reasons explain why each village was recommended
- ✓ Top recommendations are most relevant

---

### Validation Checklist

- [ ] Recommendation engine returns 3-5 villages
- [ ] Scores are between 0.0-1.0 and make sense
- [ ] Reasons explain the match clearly
- [ ] Exact matches (material, region) boost scores
- [ ] Semantic search works for abstract queries
- [ ] API returns recommendations for RECOMMENDATION intent
- [ ] Recommendations are stored in database metadata
- [ ] No errors in server logs

---

### Key Features Demonstrated

1. **Intelligent Scoring**: Multi-factor algorithm combines semantic + exact matching
2. **Transparent Reasoning**: Each recommendation explains why it was suggested
3. **Personalization**: Adapts to extracted user preferences
4. **Bilingual Support**: Works equally well with Vietnamese and English
5. **Actionable Results**: Suggests next steps for users

---

### Performance Metrics

Expected performance:
- **Recommendation generation**: <2 seconds
- **Relevance accuracy**: >80% (top 3 contain good match)
- **Score distribution**: Top result >0.7, others >0.5
- **Reason quality**: Clear, specific explanations

---

### Architecture

```
┌─────────────────┐
│  User Query     │
└────────┬────────┘
         │
         ↓
┌─────────────────────────────┐
│  Intent Classification      │
│  + Entity Extraction        │
└────────┬────────────────────┘
         │
         ↓ (if RECOMMENDATION)
┌─────────────────────────────┐
│  Recommendation Engine      │
│                             │
│  ┌──────────────────────┐  │
│  │ Semantic Search      │  │
│  │ (pgvector RAG)       │  │
│  └──────────────────────┘  │
│           +                 │
│  ┌──────────────────────┐  │
│  │ Filter-based Search  │  │
│  │ (SQL filters)        │  │
│  └──────────────────────┘  │
│           ↓                 │
│  ┌──────────────────────┐  │
│  │ Multi-factor Scoring │  │
│  └──────────────────────┘  │
└────────┬────────────────────┘
         │
         ↓
┌─────────────────────────────┐
│  Top 5 Recommendations      │
│  with scores & reasons      │
└─────────────────────────────┘
```

---

### What's Next - Phase 3

Once Phase 2 is verified:
1. Create structured response format for frontend
2. Add recommendation session tracking
3. Implement comparison functionality
4. Build action handler for user selections
5. Add suggested questions based on recommendations

---

## Troubleshooting

**Issue: No recommendations returned**
- Check database has village data
- Verify embeddings are generated for villages
- Lower `min_score` threshold (try 0.2)
- Check extracted_info has some values

**Issue: All scores are low (<0.5)**
- Embeddings may not be generated - run `generate_embeddings.py`
- Check semantic similarity is working
- Verify village data has descriptions

**Issue: Recommendations don't match query**
- Review extracted_info - may be extracting wrong entities
- Check scoring weights - may need adjustment
- Verify filter logic is correct

---

## Summary

✅ **Phase 2 Complete**: Recommendation engine with multi-factor scoring  
🎯 **Next**: Proceed to Phase 3 - Structured Response Models  
📊 **Status**: Ready for testing and verification
