-- Migration: Add message_metadata column to chatbot_messages
-- Date: 2025-12-27
-- Description: Add message_metadata JSONB column to store intent classification and extracted entities

-- Add message_metadata column
ALTER TABLE chatbot_messages 
ADD COLUMN IF NOT EXISTS message_metadata JSONB;

-- Add index for faster queries on message_metadata fields
CREATE INDEX IF NOT EXISTS idx_chatbot_messages_message_metadata 
ON chatbot_messages USING gin(message_metadata);

-- Add comment
COMMENT ON COLUMN chatbot_messages.message_metadata IS 'Store intent classification, extracted entities, and other metadata';
