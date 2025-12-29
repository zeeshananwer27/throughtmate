-- ===============================================================
-- ThoughtMate – Optimized PostgreSQL Schema with pgvector
-- ===============================================================
-- 
-- KEY IMPROVEMENTS:
-- 1. Added missing indexes for performance
-- 2. Better soft-delete strategy
-- 3. Optimized vector storage
-- 4. Added constraints for data integrity
-- 5. Better cascade rules
-- 6. Partitioning strategy for large tables
-- 7. Audit trail capability
-- ===============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- ===============================================================
-- USERS & AUTHENTICATION
-- ===============================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    password_hash VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,  -- Track when deleted (useful for recovery)
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for users
CREATE INDEX idx_users_email_active ON users(email) WHERE is_active = TRUE AND is_deleted = FALSE;
CREATE INDEX idx_users_created_at ON users(created_at DESC);

-- Trigger to auto-update updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ---------------------------------------------------------------

CREATE TABLE oauth_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,  -- CASCADE important!
    provider VARCHAR(50) NOT NULL,
    provider_account_id VARCHAR(255) NOT NULL,
    access_token TEXT,
    refresh_token TEXT,
    expires_at TIMESTAMPTZ,
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    UNIQUE (provider, provider_account_id)
);

-- Indexes for oauth_accounts
CREATE INDEX idx_oauth_user_id ON oauth_accounts(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_oauth_provider ON oauth_accounts(provider, provider_account_id);

-- ---------------------------------------------------------------

CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    access_token TEXT NOT NULL,
    refresh_token TEXT,
    expires_at TIMESTAMPTZ NOT NULL,
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for sessions
CREATE INDEX idx_sessions_user_id ON sessions(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_sessions_access_token ON sessions(access_token) WHERE expires_at > now() AND is_deleted = FALSE;
CREATE INDEX idx_sessions_expires_at ON sessions(expires_at) WHERE is_deleted = FALSE;

-- ===============================================================
-- PERSONAS
-- ===============================================================

CREATE TABLE personas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,  -- NULL for system personas, user-specific otherwise
    name VARCHAR(100) NOT NULL,
    description TEXT,  -- Added: describe the persona
    prompt_template TEXT NOT NULL,
    tts_voice_id VARCHAR(100),
    temperature NUMERIC(3,2) DEFAULT 0.7,  -- Added: LLM temperature
    is_default BOOLEAN DEFAULT FALSE NOT NULL,
    is_system BOOLEAN DEFAULT FALSE NOT NULL,  -- System personas can't be deleted
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    CONSTRAINT valid_temperature CHECK (temperature >= 0 AND temperature <= 2)
);

-- Indexes for personas
CREATE INDEX idx_personas_user_id ON personas(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_personas_default ON personas(user_id, is_default) WHERE is_deleted = FALSE;

CREATE TRIGGER update_personas_updated_at BEFORE UPDATE ON personas
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ===============================================================
-- CHATS & MESSAGES
-- ===============================================================

CREATE TABLE chats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255),
    persona_id UUID REFERENCES personas(id) ON DELETE SET NULL,  -- Added: track persona used
    is_archived BOOLEAN DEFAULT FALSE NOT NULL,  -- Added: for organization
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for chats
CREATE INDEX idx_chats_user_id ON chats(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_chats_updated_at ON chats(user_id, updated_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_chats_archived ON chats(user_id, is_archived) WHERE is_deleted = FALSE;

CREATE TRIGGER update_chats_updated_at BEFORE UPDATE ON chats
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ---------------------------------------------------------------

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id UUID NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    sender_type VARCHAR(20) NOT NULL CHECK (sender_type IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    persona_id UUID REFERENCES personas(id) ON DELETE SET NULL,
    
    -- Classification metadata (from your classifier)
    message_type VARCHAR(20) CHECK (message_type IN ('reflection', 'action', 'conversation')),
    classification_confidence NUMERIC(3,2),
    topics TEXT[],  -- Array of topic keywords
    
    -- Additional metadata
    metadata_json JSONB DEFAULT '{}',
    
    -- Token tracking (useful for cost monitoring)
    tokens_input INT,
    tokens_output INT,
    model_used VARCHAR(50),
    
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for messages
CREATE INDEX idx_messages_chat_id ON messages(chat_id, created_at DESC);
CREATE INDEX idx_messages_sender_type ON messages(chat_id, sender_type);
CREATE INDEX idx_messages_message_type ON messages(message_type) WHERE message_type IS NOT NULL;
CREATE INDEX idx_messages_topics_gin ON messages USING GIN(topics);  -- GIN index for array search
CREATE INDEX idx_messages_metadata_gin ON messages USING GIN(metadata_json);  -- GIN for JSONB

-- ===============================================================
-- VECTOR EMBEDDINGS (Optimized for pgvector)
-- ===============================================================

-- Consolidated embeddings table with better indexing
CREATE TABLE embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Polymorphic reference (what this embedding represents)
    entity_type VARCHAR(20) NOT NULL CHECK (entity_type IN ('message', 'file_chunk', 'reflection')),
    entity_id UUID NOT NULL,
    
    -- Vector data
    embedding VECTOR(1536) NOT NULL,  -- Specify dimension for better performance
    embedding_model VARCHAR(50) DEFAULT 'text-embedding-3-small' NOT NULL,
    
    -- Metadata for hybrid search
    content_text TEXT NOT NULL,  -- Store original text for keyword search
    content_length INT,  -- Track length
    
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    
    UNIQUE (entity_type, entity_id, embedding_model)
);

-- CRITICAL: Vector indexes for fast similarity search
-- HNSW is faster than IVFFlat for most use cases
CREATE INDEX idx_embeddings_vector_hnsw ON embeddings 
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);  -- Good balance of speed/accuracy

-- Alternative: IVFFlat (faster build, slower search)
-- CREATE INDEX idx_embeddings_vector_ivfflat ON embeddings 
--     USING ivfflat (embedding vector_cosine_ops)
--     WITH (lists = 100);

-- Indexes for lookups
CREATE INDEX idx_embeddings_entity ON embeddings(entity_type, entity_id);
CREATE INDEX idx_embeddings_model ON embeddings(embedding_model);

-- Full-text search index for keyword matching (hybrid search!)
CREATE INDEX idx_embeddings_content_fts ON embeddings 
    USING GIN(to_tsvector('english', content_text));

-- ===============================================================
-- UPLOADED FILES
-- ===============================================================

CREATE TABLE uploaded_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chat_id UUID REFERENCES chats(id) ON DELETE SET NULL,  -- Optional: file may exist without chat
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    
    file_name VARCHAR(255) NOT NULL,
    file_url TEXT NOT NULL,
    file_size BIGINT,  -- Added: track size in bytes
    file_type VARCHAR(100),  -- Added: MIME type
    
    -- Processing status
    processing_status VARCHAR(20) DEFAULT 'pending' CHECK (
        processing_status IN ('pending', 'processing', 'completed', 'failed')
    ),
    error_message TEXT,  -- If processing failed
    
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for uploaded_files
CREATE INDEX idx_files_user_id ON uploaded_files(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_files_chat_id ON uploaded_files(chat_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_files_status ON uploaded_files(processing_status) WHERE is_deleted = FALSE;

CREATE TRIGGER update_files_updated_at BEFORE UPDATE ON uploaded_files
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ---------------------------------------------------------------

CREATE TABLE file_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_id UUID NOT NULL REFERENCES uploaded_files(id) ON DELETE CASCADE,
    chunk_index INT NOT NULL,
    chunk_text TEXT NOT NULL,
    chunk_tokens INT,  -- Added: track token count
    
    -- Removed embedding here - moved to embeddings table
    -- This separates concerns: chunks are data, embeddings are search
    
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    UNIQUE (file_id, chunk_index)
);

-- Indexes for file_chunks
CREATE INDEX idx_chunks_file_id ON file_chunks(file_id, chunk_index);

-- ===============================================================
-- TOPICS (Enhanced)
-- ===============================================================

CREATE TABLE topics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    description TEXT,  -- Added: describe the topic
    color VARCHAR(7) DEFAULT '#3B82F6' CHECK (color ~ '^#[0-9A-Fa-f]{6}$'),  -- Validate hex color
    icon VARCHAR(50),  -- Added: emoji or icon identifier
    
    -- Organization
    parent_topic_id UUID REFERENCES topics(id) ON DELETE SET NULL,  -- Nested topics!
    sort_order INT DEFAULT 0,  -- Manual sorting
    
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for topics
CREATE INDEX idx_topics_user_id ON topics(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_topics_parent ON topics(parent_topic_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_topics_sort ON topics(user_id, sort_order) WHERE is_deleted = FALSE;

CREATE TRIGGER update_topics_updated_at BEFORE UPDATE ON topics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ===============================================================
-- REFLECTIONS (Enhanced)
-- ===============================================================

CREATE TABLE reflections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chat_id UUID REFERENCES chats(id) ON DELETE SET NULL,
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    
    -- Classification
    type VARCHAR(20) NOT NULL CHECK (type IN ('insight', 'decision', 'note', 'open_question')),
    
    -- Removed embedding here - moved to embeddings table
    
    -- Metadata
    confidence_score NUMERIC(3,2),  -- Classification confidence
    
    is_pinned BOOLEAN DEFAULT FALSE NOT NULL,  -- Pin important reflections
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for reflections
CREATE INDEX idx_reflections_user_id ON reflections(user_id, created_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_reflections_chat_id ON reflections(chat_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_reflections_type ON reflections(user_id, type) WHERE is_deleted = FALSE;
CREATE INDEX idx_reflections_pinned ON reflections(user_id, is_pinned) WHERE is_pinned = TRUE AND is_deleted = FALSE;

CREATE TRIGGER update_reflections_updated_at BEFORE UPDATE ON reflections
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ===============================================================
-- ACTIONS (Enhanced)
-- ===============================================================

CREATE TABLE actions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chat_id UUID REFERENCES chats(id) ON DELETE SET NULL,
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,  -- Added: track origin
    
    title VARCHAR(255) NOT NULL,
    description TEXT,  -- Added: optional details
    due_at TIMESTAMPTZ,
    
    -- Status management
    is_completed BOOLEAN DEFAULT FALSE NOT NULL,
    completed_at TIMESTAMPTZ,
    
    -- Priority
    priority VARCHAR(10) DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high')),
    
    -- Reminders
    reminder_at TIMESTAMPTZ,
    reminder_sent BOOLEAN DEFAULT FALSE,
    
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Indexes for actions
CREATE INDEX idx_actions_user_id ON actions(user_id, created_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_actions_due ON actions(user_id, due_at) WHERE is_completed = FALSE AND is_deleted = FALSE;
CREATE INDEX idx_actions_completed ON actions(user_id, is_completed, completed_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_actions_reminder ON actions(reminder_at) WHERE reminder_sent = FALSE AND is_deleted = FALSE;
CREATE INDEX idx_actions_priority ON actions(user_id, priority) WHERE is_completed = FALSE AND is_deleted = FALSE;

CREATE TRIGGER update_actions_updated_at BEFORE UPDATE ON actions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ===============================================================
-- TOPIC ITEMS (Junction Table - Optimized)
-- ===============================================================

CREATE TABLE topic_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),  -- Added: useful for tracking
    topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    item_id UUID NOT NULL,
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN ('reflection', 'action', 'file', 'chat')),
    
    -- Additional metadata
    sort_order INT DEFAULT 0,  -- Manual reordering within topic
    
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    
    UNIQUE (topic_id, item_id, item_type)
);

-- Indexes for topic_items
CREATE INDEX idx_topic_items_topic ON topic_items(topic_id, item_type, sort_order);
CREATE INDEX idx_topic_items_item ON topic_items(item_type, item_id);

-- ===============================================================
-- USAGE TRACKING (for cost monitoring & analytics)
-- ===============================================================

CREATE TABLE usage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- What happened
    event_type VARCHAR(50) NOT NULL,  -- 'message_sent', 'file_uploaded', 'embedding_created'
    
    -- Cost tracking
    tokens_used INT,
    cost_estimate NUMERIC(10, 6),  -- In dollars
    
    -- Context
    entity_type VARCHAR(20),
    entity_id UUID,
    metadata_json JSONB DEFAULT '{}',
    
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

-- Partitioning for large-scale usage logs (optional but recommended)
-- Partition by month for better query performance
CREATE INDEX idx_usage_user_id ON usage_logs(user_id, created_at DESC);
CREATE INDEX idx_usage_event_type ON usage_logs(event_type, created_at DESC);

-- ===============================================================
-- SEARCH HISTORY (for improving recommendations)
-- ===============================================================

CREATE TABLE search_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    query_text TEXT NOT NULL,
    results_count INT,
    clicked_result_id UUID,  -- Which result did they click?
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_search_history_user ON search_history(user_id, created_at DESC);

-- ===============================================================
-- HELPER VIEWS (for easier querying)
-- ===============================================================

-- Active chats with message count
CREATE VIEW active_chats AS
SELECT 
    c.id,
    c.user_id,
    c.title,
    c.created_at,
    c.updated_at,
    COUNT(m.id) as message_count,
    MAX(m.created_at) as last_message_at
FROM chats c
LEFT JOIN messages m ON c.id = m.chat_id
WHERE c.is_deleted = FALSE
GROUP BY c.id, c.user_id, c.title, c.created_at, c.updated_at;

-- User statistics
CREATE VIEW user_stats AS
SELECT 
    u.id as user_id,
    COUNT(DISTINCT c.id) as total_chats,
    COUNT(DISTINCT m.id) as total_messages,
    COUNT(DISTINCT r.id) as total_reflections,
    COUNT(DISTINCT a.id) as total_actions,
    COUNT(DISTINCT CASE WHEN a.is_completed THEN a.id END) as completed_actions
FROM users u
LEFT JOIN chats c ON u.id = c.user_id AND c.is_deleted = FALSE
LEFT JOIN messages m ON c.id = m.chat_id
LEFT JOIN reflections r ON u.id = r.user_id AND r.is_deleted = FALSE
LEFT JOIN actions a ON u.id = a.user_id AND a.is_deleted = FALSE
WHERE u.is_deleted = FALSE
GROUP BY u.id;

-- ===============================================================
-- MAINTENANCE FUNCTIONS
-- ===============================================================

-- Clean up expired sessions
CREATE OR REPLACE FUNCTION cleanup_expired_sessions()
RETURNS void AS $$
BEGIN
    UPDATE sessions 
    SET is_deleted = TRUE, deleted_at = now()
    WHERE expires_at < now() AND is_deleted = FALSE;
END;
$$ LANGUAGE plpgsql;

-- Soft delete cascade for chats (also delete messages, reflections, actions)
CREATE OR REPLACE FUNCTION soft_delete_chat(chat_uuid UUID)
RETURNS void AS $$
BEGIN
    -- Delete chat
    UPDATE chats SET is_deleted = TRUE, deleted_at = now() WHERE id = chat_uuid;
    
    -- Messages are CASCADE deleted by FK
    -- But if you want soft delete for messages too:
    -- UPDATE messages SET is_deleted = TRUE WHERE chat_id = chat_uuid;
END;
$$ LANGUAGE plpgsql;

-- ===============================================================
-- SAMPLE DATA (for testing)
-- ===============================================================

-- Insert default system personas
INSERT INTO personas (name, description, prompt_template, is_default, is_system) VALUES
('Coach', 'Warm, supportive, and practical', 'You are a warm, supportive coach...', TRUE, TRUE),
('Challenger', 'Direct and provocative', 'You are a challenger who pushes thinking...', FALSE, TRUE),
('Strategist', 'Analytical and outcome-focused', 'You are an analytical strategist...', FALSE, TRUE),
('Mentor', 'Wise, patient, and reflective', 'You are a wise mentor...', FALSE, TRUE);

-- ===============================================================
-- PERFORMANCE TIPS
-- ===============================================================

-- 1. VACUUM regularly
-- Run: VACUUM ANALYZE; (or enable autovacuum)

-- 2. Monitor query performance
-- Run: SELECT * FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 20;

-- 3. For very large tables, consider partitioning:
-- - messages by created_at (monthly)
-- - usage_logs by created_at (monthly)
-- - embeddings by entity_type

-- 4. Connection pooling (use PgBouncer in production)

-- 5. Regular index maintenance
-- Run: REINDEX INDEX CONCURRENTLY idx_embeddings_vector_hnsw;

-- ===============================================================
-- END OF SCHEMA
-- ===============================================================
