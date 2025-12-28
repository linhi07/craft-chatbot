"""Test suite for Phase 6: Enhanced Vietnamese Language Support.

This script tests:
1. Vietnamese entity extraction
2. Multi-word phrase recognition
3. Bilingual support (Vietnamese + English)
4. Pattern-based intent detection
5. Comprehensive vocabulary coverage
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from app.services.vietnamese_nlp import get_vietnamese_nlp
from app.services.intent_classifier import classify_intent


async def test_vietnamese_entity_extraction():
    """Test Vietnamese entity extraction."""
    print("\n" + "="*60)
    print("TEST 1: Vietnamese Entity Extraction")
    print("="*60)
    
    nlp = get_vietnamese_nlp()
    
    test_cases = [
        ("Tìm làng nghề lụa ở miền bắc", {
            "materials": ["silk"],
            "region": "NORTHERN_VIETNAM"
        }),
        ("Túi xách boho thủ công", {
            "product_types": ["bag"],
            "styles": ["boho"],
            "characteristics": ["HANDWOVEN"]
        }),
        ("Khăn lụa cao cấp nhuộm tự nhiên", {
            "product_types": ["silk_scarf"],
            "market_segment": "LUXURY",
            "characteristics": ["NATURAL_DYED"]
        }),
        ("Đồ trang trí gỗ truyền thống miền trung", {
            "product_types": ["home_decor"],
            "materials": ["wood"],
            "styles": ["traditional"],
            "region": "CENTRAL_VIETNAM"
        }),
    ]
    
    passed = 0
    failed = 0
    
    for query, expected in test_cases:
        entities = nlp.extract_all_entities(query)
        
        test_passed = True
        for key, expected_values in expected.items():
            if key == "region" or key == "market_segment":
                if entities[key] != expected_values:
                    print(f"  ❌ '{query}'")
                    print(f"     Expected {key}: {expected_values}, got: {entities[key]}")
                    test_passed = False
            else:
                # For lists, check if all expected values are present
                actual = entities.get(key, [])
                for val in expected_values:
                    if val not in actual:
                        print(f"  ❌ '{query}'")
                        print(f"     Missing {key}: {val}")
                        test_passed = False
        
        if test_passed:
            print(f"  ✓ '{query}' - All entities extracted correctly")
            passed += 1
        else:
            failed += 1
    
    print(f"\nEntity Extraction: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n✅ Vietnamese entity extraction test PASSED")
        return True
    else:
        print("\n❌ Vietnamese entity extraction test FAILED")
        return False


async def test_bilingual_support():
    """Test bilingual Vietnamese + English support."""
    print("\n" + "="*60)
    print("TEST 2: Bilingual Support")
    print("="*60)
    
    test_cases = [
        "I need silk bags từ miền bắc",
        "Tìm bamboo crafts in Hanoi",
        "Show me eco-friendly làng nghề",
        "Boho style túi xách handmade",
    ]
    
    passed = 0
    failed = 0
    
    for query in test_cases:
        try:
            result = await classify_intent(query)
            
            has_extracted_info = (
                result.extracted_info.product_type or
                result.extracted_info.material or
                result.extracted_info.style or
                result.extracted_info.region
            )
            
            if has_extracted_info:
                print(f"  ✓ '{query}'")
                print(f"     Intent: {result.intent}, Confidence: {result.confidence:.2f}")
                if result.extracted_info.product_type:
                    print(f"     Product: {result.extracted_info.product_type}")
                if result.extracted_info.material:
                    print(f"     Material: {result.extracted_info.material}")
                passed += 1
            else:
                print(f"  ❌ '{query}' - No entities extracted")
                failed += 1
                
        except Exception as e:
            print(f"  ❌ '{query}' - Error: {e}")
            failed += 1
    
    print(f"\nBilingual Tests: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n✅ Bilingual support test PASSED")
        return True
    else:
        print("\n❌ Bilingual support test FAILED")
        return False


async def test_pattern_detection():
    """Test Vietnamese pattern-based intent detection."""
    print("\n" + "="*60)
    print("TEST 3: Pattern-Based Intent Detection")
    print("="*60)
    
    nlp = get_vietnamese_nlp()
    
    test_cases = [
        ("Tìm làng nghề lụa", "recommendation"),
        ("Có làng nghề nào ở Hà Nội", "recommendation"),
        ("Gợi ý làng nghề cho tôi", "recommendation"),
        ("Lụa là gì", "information"),
        ("Giới thiệu về làng Vạn Phúc", "information"),
        ("So sánh lụa và bông", "comparison"),
        ("Khác nhau giữa lụa tơ tằm và lụa nhân tạo", "comparison"),
    ]
    
    passed = 0
    failed = 0
    
    for query, expected_intent in test_cases:
        detected_intent = nlp.detect_intent_pattern(query)
        
        if detected_intent == expected_intent:
            print(f"  ✓ '{query}' → {detected_intent}")
            passed += 1
        else:
            print(f"  ❌ '{query}' - Expected: {expected_intent}, Got: {detected_intent}")
            failed += 1
    
    print(f"\nPattern Detection: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n✅ Pattern detection test PASSED")
        return True
    else:
        print("\n❌ Pattern detection test FAILED")
        return False


async def test_comprehensive_vocabulary():
    """Test comprehensive Vietnamese vocabulary coverage."""
    print("\n" + "="*60)
    print("TEST 4: Comprehensive Vocabulary Coverage")
    print("="*60)
    
    nlp = get_vietnamese_nlp()
    
    vocabulary_tests = {
        "Product Types": [
            ("túi xách", "bag"),
            ("khăn quàng", "scarf"),
            ("đồ trang trí", "home_decor"),
            ("gối", "pillow"),
        ],
        "Styles": [
            ("tối giản", "minimalist"),
            ("sang trọng", "luxury"),
            ("truyền thống", "traditional"),
            ("mộc mạc", "rustic"),
        ],
        "Materials": [
            ("lụa tơ tằm", "silk"),
            ("thổ cẩm", "brocade"),
            ("gỗ tự nhiên", "wood"),
        ],
        "Characteristics": [
            ("thủ công mỹ nghệ", "HANDWOVEN"),
            ("nhuộm thảo mộc", "NATURAL_DYED"),
            ("tái chế", "ECO_FRIENDLY"),
        ],
    }
    
    total_passed = 0
    total_failed = 0
    
    for category, tests in vocabulary_tests.items():
        print(f"\n  {category}:")
        for viet_term, expected_eng in tests:
            entities = nlp.extract_all_entities(viet_term)
            
            found = False
            for key, values in entities.items():
                if isinstance(values, list):
                    if expected_eng in values:
                        found = True
                        break
                elif values == expected_eng:
                    found = True
                    break
            
            if found:
                print(f"    ✓ '{viet_term}' → {expected_eng}")
                total_passed += 1
            else:
                print(f"    ❌ '{viet_term}' - Expected to find: {expected_eng}")
                total_failed += 1
    
    print(f"\nVocabulary Tests: {total_passed} passed, {total_failed} failed")
    
    if total_failed == 0:
        print("\n✅ Comprehensive vocabulary test PASSED")
        return True
    else:
        print("\n❌ Comprehensive vocabulary test FAILED")
        return False


async def test_language_detection():
    """Test Vietnamese language detection."""
    print("\n" + "="*60)
    print("TEST 5: Language Detection")
    print("="*60)
    
    nlp = get_vietnamese_nlp()
    
    test_cases = [
        ("Tìm làng nghề lụa", True),
        ("I need silk bags", False),
        ("Khăn quàng cổ truyền thống", True),
        ("Show me traditional scarves", False),
        ("Gợi ý làng nghề ở Việt Nam", True),
    ]
    
    passed = 0
    failed = 0
    
    for query, expected_vietnamese in test_cases:
        is_vietnamese = nlp.is_vietnamese(query)
        
        if is_vietnamese == expected_vietnamese:
            lang = "Vietnamese" if is_vietnamese else "English"
            print(f"  ✓ '{query}' → {lang}")
            passed += 1
        else:
            expected_lang = "Vietnamese" if expected_vietnamese else "English"
            detected_lang = "Vietnamese" if is_vietnamese else "English"
            print(f"  ❌ '{query}' - Expected: {expected_lang}, Got: {detected_lang}")
            failed += 1
    
    print(f"\nLanguage Detection: {passed} passed, {failed} failed")
    
    if failed == 0:
        print("\n✅ Language detection test PASSED")
        return True
    else:
        print("\n❌ Language detection test FAILED")
        return False


async def main():
    """Run all Phase 6 tests."""
    print("\n" + "="*60)
    print("PHASE 6: ENHANCED VIETNAMESE LANGUAGE SUPPORT - TEST SUITE")
    print("="*60)
    
    tests = [
        ("Vietnamese Entity Extraction", test_vietnamese_entity_extraction),
        ("Bilingual Support", test_bilingual_support),
        ("Pattern Detection", test_pattern_detection),
        ("Comprehensive Vocabulary", test_comprehensive_vocabulary),
        ("Language Detection", test_language_detection),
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
        print("\n🎉 All Phase 6 tests PASSED!")
        print("\n✨ Phase 4, 5, and 6 implementation COMPLETE!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) FAILED")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
