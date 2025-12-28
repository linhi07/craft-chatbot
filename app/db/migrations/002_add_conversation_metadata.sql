-- Migration: Add conversation_metadata column to chatbot_conversations table
-- Purpose: Store conversation state, action history, and context for Phase 4 & 5
-- Date: 2025-12-27

-- Add conversation_metadata column as JSONB
ALTER TABLE chatbot_conversations 
ADD COLUMN IF NOT EXISTS conversation_metadata JSONB;

-- Create GIN index for efficient JSONB queries
CREATE INDEX IF NOT EXISTS idx_chatbot_conversations_metadata 
ON chatbot_conversations USING GIN (conversation_metadata);

-- Add comment for documentation
COMMENT ON COLUMN chatbot_conversations.conversation_metadata IS 'Stores conversation state including action history, current recommendations, user preferences, and follow-up context';
