"""SQLAlchemy models for craft villages."""
from sqlalchemy import Column, Integer, String, Text, ForeignKey, ARRAY, Float, DateTime
from sqlalchemy.orm import relationship
from app.db.database import Base
import enum


class Region(enum.Enum):
    NORTHERN_VIETNAM = "NORTHERN_VIETNAM"
    CENTRAL_VIETNAM = "CENTRAL_VIETNAM"
    SOUTHERN_VIETNAM = "SOUTHERN_VIETNAM"


class Scale(enum.Enum):
    VILLAGE = "VILLAGE"
    INDIVIDUAL_ARTIST = "INDIVIDUAL_ARTIST"
    ASSOCIATION = "ASSOCIATION"


class ProductCategory(enum.Enum):
    RAW_MATERIALS = "RAW_MATERIALS"
    CUSTOM_DESIGN = "CUSTOM_DESIGN"
    FASHION_TEXTILE = "FASHION_TEXTILE"
    SCARVES_ACCESSORIES = "SCARVES_ACCESSORIES"
    HOME_DECOR = "HOME_DECOR"


class ProductCharacteristic(enum.Enum):
    HANDWOVEN = "HANDWOVEN"
    MACHINE_MADE = "MACHINE_MADE"
    NATURAL_DYED = "NATURAL_DYED"
    ECO_FRIENDLY = "ECO_FRIENDLY"
    OTHERS = "OTHERS"


class MarketSegment(enum.Enum):
    LUXURY = "LUXURY"
    AFFORDABLE = "AFFORDABLE"
    EXPORT_ORIENTED = "EXPORT_ORIENTED"
    LOCALLY_FOCUSED = "LOCALLY_FOCUSED"


class Material(Base):
    """Material types available."""
    __tablename__ = "materials"
    
    material_id = Column(Integer, primary_key=True)
    material_name = Column(String(255), nullable=False)
    description = Column(Text)


class CraftVillage(Base):
    """Craft village entity matching the updated schema with PostgreSQL arrays."""
    __tablename__ = "craft_villages"
    
    village_id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    village_name = Column(String(255), nullable=False)
    contact_person = Column(String(255))
    phone_number = Column(String(50))
    website_url = Column(String(255))
    description = Column(Text)
    inspirational_story = Column(Text)
    certifications = Column(Text)
    location = Column(String(255))
    
    # Enum fields
    scale = Column(String(50))
    region = Column(String(50))
    
    # Array fields (using PostgreSQL native arrays)
    categories = Column(ARRAY(String), nullable=False, server_default='{}')
    characteristics = Column(ARRAY(String), nullable=False, server_default='{}')
    market_segments = Column(ARRAY(String), nullable=False, server_default='{}')
    
    # Village detail page fields
    profile_image_url = Column(String(500))
    email = Column(String(255))
    craft_type = Column(String(255))
    association_membership = Column(String(255))
    key_products = Column(Text)
    techniques = Column(Text)
    production_capacity = Column(String(500))
    estimated_completion_time = Column(String(255))
    rating = Column(Float)
    
    created_at = Column(DateTime)
    
    # Relationships
    materials = relationship("VillageMaterial", back_populates="village")


class VillageMaterial(Base):
    """Junction table for villages and materials."""
    __tablename__ = "village_materials"
    
    village_material_id = Column(Integer, primary_key=True)
    village_id = Column(Integer, ForeignKey("craft_villages.village_id"))
    material_id = Column(Integer, ForeignKey("materials.material_id"))
    production_capacity = Column(String(255))
    price_range = Column(String(255))
    
    village = relationship("CraftVillage", back_populates="materials")
    material = relationship("Material")

