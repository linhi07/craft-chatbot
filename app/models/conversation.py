"""SQLAlchemy models for chatbot conversations and messages."""
from sqlalchemy import Column, String, Text, ForeignKey, DateTime, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from app.db.database import Base


class ChatbotConversation(Base):
    """Chatbot conversation session."""
    __tablename__ = "chatbot_conversations"
    
    conversation_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id = Column(String(100), nullable=False, index=True)
    # user_id stored without FK constraint - we don't have User model in chatbot service
    user_id = Column(Integer, nullable=True)
    conversation_metadata = Column(JSONB, nullable=True)  # Store conversation state, action history, etc.
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to messages
    messages = relationship("ChatbotMessage", back_populates="conversation", order_by="ChatbotMessage.created_at")
    
    def to_dict(self):
        return {
            "conversation_id": str(self.conversation_id),
            "session_id": self.session_id,
            "user_id": self.user_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "message_count": len(self.messages) if self.messages else 0,
        }


class ChatbotMessage(Base):
    """Individual message within a chatbot conversation."""
    __tablename__ = "chatbot_messages"
    
    message_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("chatbot_conversations.conversation_id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    tool_calls = Column(JSONB, nullable=True)  # Store tool calls made by assistant
    message_metadata = Column(JSONB, nullable=True)  # Store intent, extracted_info, etc.
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationship to conversation
    conversation = relationship("ChatbotConversation", back_populates="messages")
    
    def to_dict(self):
        return {
            "message_id": str(self.message_id),
            "role": self.role,
            "content": self.content,
            "tool_calls": self.tool_calls,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
