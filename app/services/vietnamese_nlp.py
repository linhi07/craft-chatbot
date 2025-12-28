"""Enhanced Vietnamese NLP for entity extraction and language processing.

This module provides advanced Vietnamese language processing including:
- Comprehensive vocabulary mappings
- Pattern-based extraction
- Phrase recognition
- Synonym handling
- Grammar-aware parsing
"""
from typing import Dict, List, Optional, Set, Tuple
import re


class VietnameseNLP:
    """Vietnamese language processor for craft chatbot."""
    
    # Expanded product type vocabulary
    PRODUCT_TYPES = {
        # Bags and carriers
        "túi": "bag", "túi xách": "bag", "cặp": "bag", "balo": "backpack",
        "giỏ": "basket", "giỏ xách": "basket",
        
        # Scarves and wraps
        "khăn": "scarf", "khăn quàng": "scarf", "khăn choàng": "shawl",
        "khăn lụa": "silk_scarf", "khăn tơ": "silk_scarf",
        
        # Clothing
        "váy": "dress", "đầm": "dress", "áo": "shirt", "áo dài": "ao_dai",
        "quần": "pants", "áo khoác": "jacket", "đồ ngủ": "sleepwear",
        
        # Home decor
        "đồ trang trí": "home_decor", "trang trí": "decoration",
        "tranh": "painting", "bình": "vase", "đèn": "lamp",
        "thảm": "carpet", "gối": "pillow", "rèm": "curtain",
        "nội thất": "furniture", "bàn": "table", "ghế": "chair",
        
        # Textiles
        "vải": "textile", "vật liệu": "material", "nguyên liệu": "raw_material",
        "sợi": "yarn", "chỉ": "thread", "thổ cẩm": "brocade",
        
        # Accessories
        "trang sức": "jewelry", "hoa tai": "earring", "vòng": "bracelet",
        "dây chuyền": "necklace", "nhẫn": "ring",
    }
    
    # Expanded style vocabulary with synonyms
    STYLES = {
        # Modern styles
        "boho": ["boho", "bohemian", "tự do", "phong cách tự do", "du mục"],
        "minimalist": ["tối giản", "đơn giản", "giản dị", "tối thiểu", "minimalist"],
        "vintage": ["cổ điển", "retro", "hoài cổ", "xưa", "vintage"],
        "modern": ["hiện đại", "đương đại", "mới mẻ", "tiên tiến", "modern"],
        
        # Traditional styles
        "traditional": ["truyền thống", "dân gian", "cổ truyền", "truyền thống việt", "traditional"],
        "ethnic": ["dân tộc", "sắc tộc", "bản địa", "ethnic"],
        
        # Luxury styles
        "luxury": ["sang trọng", "cao cấp", "xa xỉ", "đẳng cấp", "hạng sang", "luxury"],
        "rustic": ["mộc mạc", "giản dị", "quê", "rustic"],
        "elegant": ["thanh lịch", "tao nhã", "elegant", "tinh tế"],
    }
    
    # Expanded materials with common phrases
    MATERIALS = {
        "silk": ["lụa", "tơ tằm", "lụa tơ tằm", "tơ", "silk"],
        "bamboo": ["tre", "măng", "bamboo"],
        "hemp": ["lanh", "gai", "삼베", "hemp"],
        "rattan": ["mây", "song", "rattan"],
        "cotton": ["bông", "cotton", "vải bông"],
        "lacquer": ["sơn mài", "sơn ta", "lacquer"],
        "ceramic": ["gốm", "sứ", "đồ gốm", "ceramic", "pottery"],
        "wood": ["gỗ", "gỗ tự nhiên", "wood"],
        "natural_fiber": ["sợi tự nhiên", "xơ tự nhiên"],
        "leather": ["da", "da thật", "leather"],
        "brocade": ["thổ cẩm", "gấm", "brocade"],
    }
    
    # Regional keywords with context
    REGIONS = {
        "NORTHERN_VIETNAM": [
            "bắc", "miền bắc", "hà nội", "hanoi", 
            "phía bắc", "vùng bắc bộ", "đồng bằng bắc bộ",
            "hà tây", "bắc ninh", "bắc giang"
        ],
        "CENTRAL_VIETNAM": [
            "trung", "miền trung", "huế", "hue",
            "phía trung", "trung bộ", "duyên hải miền trung",
            "quảng nam", "đà nẵng", "hội an"
        ],
        "SOUTHERN_VIETNAM": [
            "nam", "miền nam", "sài gòn", "saigon",
            "phía nam", "nam bộ", "đồng bằng sông cửu long",
            "tp hồ chí minh", "hcm", "đồng nai"
        ],
    }
    
    # Product characteristics with variations
    CHARACTERISTICS = {
        "HANDWOVEN": [
            "thủ công", "dệt tay", "làm tay", "thủ công mỹ nghệ",
            "handmade", "handwoven", "thợ thủ công"
        ],
        "NATURAL_DYED": [
            "nhuộm tự nhiên", "màu tự nhiên", "nhuộm thảo mộc",
            "natural dyed", "nhuộm từ thiên nhiên"
        ],
        "ECO_FRIENDLY": [
            "thân thiện môi trường", "bền vững", "sinh thái",
            "eco friendly", "eco", "xanh", "không độc hại",
            "tái chế", "recyclable"
        ],
        "MACHINE_MADE": [
            "máy móc", "sản xuất công nghiệp", "machine made",
            "dệt máy"
        ],
    }
    
    # Market segments
    MARKET_SEGMENTS = {
        "LUXURY": ["cao cấp", "sang trọng", "xa xỉ", "luxury", "premium", "high end"],
        "AFFORDABLE": ["bình dân", "giá rẻ", "phổ thông", "affordable", "rẻ", "tiết kiệm"],
        "EXPORT_ORIENTED": ["xuất khẩu", "export", "international", "quốc tế"],
        "LOCALLY_FOCUSED": ["nội địa", "local", "trong nước", "địa phương"],
    }
    
    # Common Vietnamese question patterns
    QUESTION_PATTERNS = {
        "recommendation": [
            r"tìm.*làng",
            r"gợi ý.*làng",
            r"giới thiệu.*làng",
            r"có.*làng.*nào",
            r"muốn.*tìm",
            r"cần.*làng",
            r"show.*village",
            r"suggest.*village",
        ],
        "information": [
            r"(.*) là gì",
            r"giới thiệu về (.*)",
            r"thông tin về (.*)",
            r"kể.*về (.*)",
            r"what is (.*)",
            r"tell me about (.*)",
        ],
        "comparison": [
            r"so sánh (.*) và (.*)",
            r"(.*) khác (.*) như thế nào",
            r"nên chọn (.*) hay (.*)",
            r"compare (.*) (to|and|with) (.*)",
        ],
    }
    
    def __init__(self):
        """Initialize Vietnamese NLP processor."""
        # Build reverse lookup dictionaries for fast matching
        self._build_lookup_tables()
    
    def _build_lookup_tables(self):
        """Build optimized lookup tables for entity extraction."""
        # Flatten style mappings
        self.style_lookup = {}
        for english, vietnamese_list in self.STYLES.items():
            for viet_term in vietnamese_list:
                self.style_lookup[viet_term.lower()] = english
        
        # Flatten material mappings
        self.material_lookup = {}
        for english, vietnamese_list in self.MATERIALS.items():
            for viet_term in vietnamese_list:
                self.material_lookup[viet_term.lower()] = english
        
        # Flatten characteristic mappings
        self.char_lookup = {}
        for english, vietnamese_list in self.CHARACTERISTICS.items():
            for viet_term in vietnamese_list:
                self.char_lookup[viet_term.lower()] = english
    
    def extract_product_types(self, text: str) -> List[str]:
        """Extract product types from Vietnamese/English text.
        
        Args:
            text: Input text
            
        Returns:
            List of detected product types
        """
        text_lower = text.lower()
        found_types = []
        
        # Check for multi-word phrases first (longest match)
        sorted_products = sorted(self.PRODUCT_TYPES.items(), key=lambda x: len(x[0]), reverse=True)
        
        for viet_term, eng_type in sorted_products:
            if viet_term in text_lower:
                if eng_type not in found_types:
                    found_types.append(eng_type)
        
        return found_types
    
    def extract_styles(self, text: str) -> List[str]:
        """Extract style preferences from text.
        
        Args:
            text: Input text
            
        Returns:
            List of detected styles
        """
        text_lower = text.lower()
        found_styles = []
        
        for english_style, vietnamese_variants in self.STYLES.items():
            for variant in vietnamese_variants:
                if variant.lower() in text_lower:
                    if english_style not in found_styles:
                        found_styles.append(english_style)
                    break
        
        return found_styles
    
    def extract_materials(self, text: str) -> List[str]:
        """Extract material preferences from text.
        
        Args:
            text: Input text
            
        Returns:
            List of detected materials
        """
        text_lower = text.lower()
        found_materials = []
        
        for english_material, vietnamese_variants in self.MATERIALS.items():
            for variant in vietnamese_variants:
                if variant.lower() in text_lower:
                    if english_material not in found_materials:
                        found_materials.append(english_material)
                    break
        
        return found_materials
    
    def extract_region(self, text: str) -> Optional[str]:
        """Extract region preference from text.
        
        Args:
            text: Input text
            
        Returns:
            Region code or None
        """
        text_lower = text.lower()
        
        for region_code, keywords in self.REGIONS.items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    return region_code
        
        return None
    
    def extract_characteristics(self, text: str) -> List[str]:
        """Extract product characteristics from text.
        
        Args:
            text: Input text
            
        Returns:
            List of detected characteristics
        """
        text_lower = text.lower()
        found_chars = []
        
        for char_code, keywords in self.CHARACTERISTICS.items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    if char_code not in found_chars:
                        found_chars.append(char_code)
                    break
        
        return found_chars
    
    def extract_market_segment(self, text: str) -> Optional[str]:
        """Extract market segment from text.
        
        Args:
            text: Input text
            
        Returns:
            Market segment code or None
        """
        text_lower = text.lower()
        
        for segment_code, keywords in self.MARKET_SEGMENTS.items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    return segment_code
        
        return None
    
    def detect_intent_pattern(self, text: str) -> Optional[str]:
        """Detect intent based on Vietnamese question patterns.
        
        Args:
            text: Input text
            
        Returns:
            Intent type or None
        """
        text_lower = text.lower()
        
        for intent_type, patterns in self.QUESTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    return intent_type
        
        return None
    
    def is_vietnamese(self, text: str) -> bool:
        """Check if text contains Vietnamese characters or keywords.
        
        Args:
            text: Input text
            
        Returns:
            True if Vietnamese detected
        """
        # Check for Vietnamese-specific characters
        vietnamese_chars = "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
        
        if any(char in text.lower() for char in vietnamese_chars):
            return True
        
        # Check for common Vietnamese keywords
        vietnamese_keywords = ["làng", "nghề", "thủ công", "tìm", "gợi ý", "về", "của"]
        text_lower = text.lower()
        
        return any(keyword in text_lower for keyword in vietnamese_keywords)
    
    def extract_all_entities(self, text: str) -> Dict[str, any]:
        """Extract all entities from text in one pass.
        
        Args:
            text: Input text
            
        Returns:
            Dictionary with all extracted entities
        """
        return {
            "product_types": self.extract_product_types(text),
            "styles": self.extract_styles(text),
            "materials": self.extract_materials(text),
            "region": self.extract_region(text),
            "characteristics": self.extract_characteristics(text),
            "market_segment": self.extract_market_segment(text),
            "is_vietnamese": self.is_vietnamese(text),
            "intent_pattern": self.detect_intent_pattern(text),
        }


# Singleton instance
_nlp_instance = None


def get_vietnamese_nlp() -> VietnameseNLP:
    """Get singleton Vietnamese NLP instance.
    
    Returns:
        VietnameseNLP instance
    """
    global _nlp_instance
    if _nlp_instance is None:
        _nlp_instance = VietnameseNLP()
    return _nlp_instance
