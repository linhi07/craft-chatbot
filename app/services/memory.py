"""Conversation memory service with PostgreSQL persistence."""
from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import Optional
from datetime import datetime
import uuid
from app.db.database import SessionLocal
from app.models.conversation import ChatbotConversation, ChatbotMessage


class ConversationMemory:
    """
    Manages conversation history with PostgreSQL persistence.
    
    Provides:
    - Create/retrieve conversations by session_id
    - Add messages to conversations
    - Get chat history for LangChain memory
    """
    
    def __init__(self, db: Session = None):
        self._db = db
        self._owns_db = False
    
    @property
    def db(self) -> Session:
        if self._db is None:
            self._db = SessionLocal()
            self._owns_db = True
        return self._db
    
    def close(self):
        if self._owns_db and self._db:
            self._db.close()
            self._db = None
    
    def get_or_create_conversation(self, session_id: str, user_id: int = None) -> ChatbotConversation:
        """Get existing conversation or create a new one."""
        # Try to find existing
        conversation = self.db.query(ChatbotConversation).filter(
            ChatbotConversation.session_id == session_id
        ).first()
        
        if conversation:
            # Update last activity
            conversation.updated_at = datetime.utcnow()
            self.db.commit()
            return conversation
        
        # Create new conversation
        conversation = ChatbotConversation(
            session_id=session_id,
            user_id=user_id
        )
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation
    
    def add_message(
        self, 
        conversation: ChatbotConversation, 
        role: str, 
        content: str,
        tool_calls: dict = None,
        message_metadata: dict = None
    ) -> ChatbotMessage:
        """Add a message to the conversation."""
        message = ChatbotMessage(
            conversation_id=conversation.conversation_id,
            role=role,
            content=content,
            tool_calls=tool_calls,
            message_metadata=message_metadata
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message
    
    def get_chat_history(self, session_id: str, limit: int = 20) -> list[dict]:
        """
        Get chat history for a session in LangChain-compatible format.
        
        Returns list of {"role": "user"|"assistant", "content": "..."}
        """
        conversation = self.db.query(ChatbotConversation).filter(
            ChatbotConversation.session_id == session_id
        ).first()
        
        if not conversation:
            return []
        
        # Get messages ordered by created_at, limited
        messages = (
            self.db.query(ChatbotMessage)
            .filter(ChatbotMessage.conversation_id == conversation.conversation_id)
            .filter(ChatbotMessage.role.in_(["user", "assistant"]))  # Exclude system messages
            .order_by(ChatbotMessage.created_at.desc())
            .limit(limit)
            .all()
        )
        
        # Reverse to get chronological order
        messages = list(reversed(messages))
        
        return [{"role": m.role, "content": m.content} for m in messages]
    
    def get_conversation_by_session(self, session_id: str) -> Optional[ChatbotConversation]:
        """Get conversation by session ID."""
        return self.db.query(ChatbotConversation).filter(
            ChatbotConversation.session_id == session_id
        ).first()
    
    def get_conversation(self, session_id: str) -> Optional[ChatbotConversation]:
        """Alias for get_conversation_by_session for backwards compatibility."""
        return self.get_conversation_by_session(session_id)


def get_memory() -> ConversationMemory:
    """Factory function to create ConversationMemory instance."""
    return ConversationMemory()
