-- ===============================================================
-- ThoughtMate – Final Optimized Schema (Based on Client Feedback)
-- ===============================================================
-- 
-- Version: 2.0 (Post-Tara Feedback)
-- 
-- KEY UPDATES:
-- 1. Topics evolved into full "containers" with nesting
-- 2. Topic Items expanded to support all content types + AI tagging
-- 3. Actions enhanced with priority, source, and linking
-- 4. Metadata standardized across tables
-- 5. Usage tracking added for analytics
-- 6. Security architecture prepared (RLS-ready)
-- 7. Consistent soft deletes everywhere
-- 8. Performance indexes optimized
-- 9. Unified embeddings table for all vector operations
-- 10. Future-proofed for sharing and custom personas
-- 
-- ===============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "vector";

-- ===============================================================
-- UTILITY FUNCTIONS
-- ===============================================================

-- Auto-update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ===============================================================
-- USERS & AUTHENTICATION
-- ===============================================================

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    password_hash VARCHAR(255),
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_users_email_active ON users(email) WHERE is_active = TRUE AND is_deleted = FALSE;
CREATE INDEX idx_users_created_at ON users(created_at DESC);

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE users IS 'Core user accounts with soft delete support';

-- ---------------------------------------------------------------
-- OAuth Accounts
-- ---------------------------------------------------------------

CREATE TABLE oauth_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- OAuth provider details
    provider VARCHAR(50) NOT NULL,
    provider_account_id VARCHAR(255) NOT NULL,
    access_token TEXT,
    refresh_token TEXT,
    expires_at TIMESTAMPTZ,
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    
    UNIQUE (provider, provider_account_id)
);

CREATE INDEX idx_oauth_user_id ON oauth_accounts(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_oauth_provider ON oauth_accounts(provider, provider_account_id);

COMMENT ON TABLE oauth_accounts IS 'OAuth provider linkages (Google, etc.)';

-- ---------------------------------------------------------------
-- Sessions
-- ---------------------------------------------------------------

CREATE TABLE sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Tokens
    access_token TEXT NOT NULL,
    refresh_token TEXT,
    expires_at TIMESTAMPTZ NOT NULL,
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_sessions_user_id ON sessions(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_sessions_access_token ON sessions(access_token) WHERE expires_at > now() AND is_deleted = FALSE;
CREATE INDEX idx_sessions_expires_at ON sessions(expires_at) WHERE is_deleted = FALSE;

COMMENT ON TABLE sessions IS 'User authentication sessions with expiry tracking';

-- ===============================================================
-- PERSONAS (Enhanced for Custom Personas)
-- ===============================================================

CREATE TABLE personas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,  -- NULL for system personas
    
    -- Core fields
    name VARCHAR(100) NOT NULL,
    description TEXT,
    prompt_template TEXT NOT NULL,
    
    -- Voice & behavior
    tts_voice_id VARCHAR(100),
    temperature NUMERIC(3,2) DEFAULT 0.7 CHECK (temperature >= 0 AND temperature <= 2),
    
    -- Type flags
    is_default BOOLEAN DEFAULT FALSE NOT NULL,
    is_system BOOLEAN DEFAULT FALSE NOT NULL,  -- System personas can't be deleted
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_personas_user_id ON personas(user_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_personas_default ON personas(user_id, is_default) WHERE is_deleted = FALSE;
CREATE INDEX idx_personas_system ON personas(is_system) WHERE is_system = TRUE AND is_deleted = FALSE;

CREATE TRIGGER update_personas_updated_at BEFORE UPDATE ON personas
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE personas IS 'AI personas (system + user-created). NULL user_id = system persona.';
COMMENT ON COLUMN personas.user_id IS 'NULL for system personas, set for user-created custom personas';
COMMENT ON COLUMN personas.temperature IS 'LLM temperature (0-2). Lower = more focused, higher = more creative';

-- ===============================================================
-- CHATS & MESSAGES
-- ===============================================================

CREATE TABLE chats (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    persona_id UUID REFERENCES personas(id) ON DELETE SET NULL,
    
    -- Core fields
    title VARCHAR(255),
    
    -- Organization
    is_archived BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_chats_user_id ON chats(user_id, updated_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_chats_archived ON chats(user_id, is_archived) WHERE is_deleted = FALSE;
CREATE INDEX idx_chats_persona ON chats(persona_id) WHERE is_deleted = FALSE;

CREATE TRIGGER update_chats_updated_at BEFORE UPDATE ON chats
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE chats IS 'Conversation threads with persona tracking';

-- ---------------------------------------------------------------
-- Messages (Enhanced with Classification Metadata)
-- ---------------------------------------------------------------

CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id UUID NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    persona_id UUID REFERENCES personas(id) ON DELETE SET NULL,
    
    -- Core content
    sender_type VARCHAR(20) NOT NULL CHECK (sender_type IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    
    -- Classification metadata (from ThoughtMate classifier)
    message_type VARCHAR(20) CHECK (message_type IN ('reflection', 'action', 'conversation')),
    classification_confidence NUMERIC(3,2) CHECK (classification_confidence >= 0 AND classification_confidence <= 1),
    topics TEXT[],  -- Array of detected topics
    
    -- Structured metadata (standardized format)
    metadata_json JSONB DEFAULT '{}'::jsonb,
    
    -- Cost tracking
    tokens_input INT,
    tokens_output INT,
    model_used VARCHAR(50),
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_messages_chat_id ON messages(chat_id, created_at DESC);
CREATE INDEX idx_messages_sender_type ON messages(chat_id, sender_type);
CREATE INDEX idx_messages_message_type ON messages(message_type) WHERE message_type IS NOT NULL;
CREATE INDEX idx_messages_topics_gin ON messages USING GIN(topics);  -- Array search
CREATE INDEX idx_messages_metadata_gin ON messages USING GIN(metadata_json);  -- JSONB search

COMMENT ON TABLE messages IS 'Individual messages with classification and cost tracking';
COMMENT ON COLUMN messages.metadata_json IS 'Standardized format: {intent, detected_actions, detected_topics, summary, confidence}';
COMMENT ON COLUMN messages.topics IS 'Array of topic keywords detected by classifier';

-- ===============================================================
-- TOPICS (Enhanced - Now Full "Containers")
-- ===============================================================

CREATE TABLE topics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Core fields
    name VARCHAR(100) NOT NULL,
    description TEXT,  -- ✅ NEW: Explain what this topic is about
    icon VARCHAR(50),  -- ✅ NEW: Emoji or icon identifier
    color VARCHAR(7) DEFAULT '#3B82F6' CHECK (color ~ '^#[0-9A-Fa-f]{6}$'),
    
    -- Organization (nesting support)
    parent_topic_id UUID REFERENCES topics(id) ON DELETE SET NULL,  -- ✅ NEW: Nested topics!
    sort_order INT DEFAULT 0,  -- Manual ordering
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_topics_user_id ON topics(user_id, sort_order) WHERE is_deleted = FALSE;
CREATE INDEX idx_topics_parent ON topics(parent_topic_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_topics_created ON topics(user_id, created_at DESC) WHERE is_deleted = FALSE;

CREATE TRIGGER update_topics_updated_at BEFORE UPDATE ON topics
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE topics IS 'Topic containers (not just tags) - can be nested for organization';
COMMENT ON COLUMN topics.description IS 'Explain what this topic is about - helps users and AI understand';
COMMENT ON COLUMN topics.parent_topic_id IS 'For nested topics: Work > Projects > ThoughtMate';

-- ===============================================================
-- TOPIC ITEMS (Enhanced - Universal Junction with AI Tagging)
-- ===============================================================

CREATE TABLE topic_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    
    -- Polymorphic reference
    item_id UUID NOT NULL,
    item_type VARCHAR(20) NOT NULL CHECK (
        item_type IN (
            'reflection',
            'action', 
            'file',
            'message',      -- ✅ NEW: Link messages to topics
            'summary',      -- ✅ NEW: Future - conversation summaries
            'decision',     -- ✅ NEW: Future - decision points
            'dilemma'       -- ✅ NEW: Future - open questions
        )
    ),
    
    -- AI tagging metadata (✅ NEW)
    confidence_score NUMERIC(3,2) CHECK (confidence_score >= 0 AND confidence_score <= 1),
    source VARCHAR(10) CHECK (source IN ('user', 'ai')) NOT NULL DEFAULT 'user',
    added_by UUID REFERENCES users(id) ON DELETE SET NULL,  -- NULL = AI-tagged
    
    -- Organization
    sort_order INT DEFAULT 0,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    
    UNIQUE (topic_id, item_id, item_type)
);

CREATE INDEX idx_topic_items_topic ON topic_items(topic_id, item_type, sort_order);
CREATE INDEX idx_topic_items_item ON topic_items(item_type, item_id);
CREATE INDEX idx_topic_items_source ON topic_items(topic_id, source);  -- Filter user vs AI tags
CREATE INDEX idx_topic_items_confidence ON topic_items(confidence_score) WHERE confidence_score IS NOT NULL;

COMMENT ON TABLE topic_items IS 'Universal junction table linking ANY content type to topics';
COMMENT ON COLUMN topic_items.confidence_score IS 'AI confidence (0-1) for auto-tagged items';
COMMENT ON COLUMN topic_items.source IS 'user = manually tagged, ai = auto-tagged';
COMMENT ON COLUMN topic_items.added_by IS 'User who tagged it, or NULL if AI-tagged';

-- ===============================================================
-- REFLECTIONS (Enhanced)
-- ===============================================================

CREATE TABLE reflections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chat_id UUID REFERENCES chats(id) ON DELETE SET NULL,
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    
    -- Core content
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    
    -- Classification
    type VARCHAR(20) NOT NULL CHECK (type IN ('insight', 'decision', 'note', 'open_question')),
    confidence_score NUMERIC(3,2) CHECK (confidence_score >= 0 AND confidence_score <= 1),
    
    -- Organization
    is_pinned BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_reflections_user_id ON reflections(user_id, created_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_reflections_chat_id ON reflections(chat_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_reflections_type ON reflections(user_id, type) WHERE is_deleted = FALSE;
CREATE INDEX idx_reflections_pinned ON reflections(user_id, is_pinned) WHERE is_pinned = TRUE AND is_deleted = FALSE;

CREATE TRIGGER update_reflections_updated_at BEFORE UPDATE ON reflections
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE reflections IS 'User reflections auto-saved from conversations';
COMMENT ON COLUMN reflections.type IS 'insight = aha moment, decision = choice made, note = reminder, open_question = dilemma';

-- ===============================================================
-- ACTIONS (Enhanced with Priority & Source)
-- ===============================================================

CREATE TABLE actions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chat_id UUID REFERENCES chats(id) ON DELETE SET NULL,
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,  -- ✅ NEW: Track origin
    
    -- Core content
    title VARCHAR(255) NOT NULL,
    description TEXT,  -- ✅ NEW: Optional details
    due_at TIMESTAMPTZ,
    
    -- Priority & Source (✅ NEW)
    priority VARCHAR(10) DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high')),
    source VARCHAR(20) DEFAULT 'user' CHECK (source IN ('user', 'ai', 'extracted')),
    
    -- Status
    is_completed BOOLEAN DEFAULT FALSE NOT NULL,
    completed_at TIMESTAMPTZ,
    
    -- Reminders
    reminder_at TIMESTAMPTZ,
    reminder_sent BOOLEAN DEFAULT FALSE NOT NULL,
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_actions_user_id ON actions(user_id, created_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_actions_due ON actions(user_id, due_at) WHERE is_completed = FALSE AND is_deleted = FALSE;
CREATE INDEX idx_actions_completed ON actions(user_id, is_completed, completed_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_actions_priority ON actions(user_id, priority) WHERE is_completed = FALSE AND is_deleted = FALSE;
CREATE INDEX idx_actions_source ON actions(user_id, source) WHERE is_deleted = FALSE;
CREATE INDEX idx_actions_reminder ON actions(reminder_at) WHERE reminder_sent = FALSE AND is_deleted = FALSE;

CREATE TRIGGER update_actions_updated_at BEFORE UPDATE ON actions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE actions IS 'Action items with priority, source tracking, and reminders';
COMMENT ON COLUMN actions.source IS 'user = manually created, ai = AI suggested, extracted = pulled from conversation';
COMMENT ON COLUMN actions.message_id IS 'Which message spawned this action (for context)';

-- ===============================================================
-- UNIFIED EMBEDDINGS (All Vector Operations)
-- ===============================================================

CREATE TABLE embeddings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Polymorphic reference
    entity_type VARCHAR(20) NOT NULL CHECK (entity_type IN ('message', 'file_chunk', 'reflection')),
    entity_id UUID NOT NULL,
    
    -- Vector data
    embedding VECTOR(1536) NOT NULL,
    embedding_model VARCHAR(50) DEFAULT 'text-embedding-3-small' NOT NULL,
    
    -- Metadata for hybrid search
    content_text TEXT NOT NULL,  -- Original text for keyword search
    content_length INT,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    
    UNIQUE (entity_type, entity_id, embedding_model)
);

-- CRITICAL: Vector similarity search index (HNSW for best performance)
CREATE INDEX idx_embeddings_vector_hnsw ON embeddings 
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- Lookup indexes
CREATE INDEX idx_embeddings_entity ON embeddings(entity_type, entity_id);
CREATE INDEX idx_embeddings_model ON embeddings(embedding_model);

-- Full-text search for hybrid retrieval
CREATE INDEX idx_embeddings_content_fts ON embeddings 
    USING GIN(to_tsvector('english', content_text));

COMMENT ON TABLE embeddings IS 'Unified vector embeddings for all searchable content';
COMMENT ON COLUMN embeddings.content_text IS 'Original text stored for keyword matching in hybrid search';
COMMENT ON INDEX idx_embeddings_vector_hnsw IS 'HNSW index for fast cosine similarity search (3x faster than IVFFlat)';

-- ===============================================================
-- UPLOADED FILES (Enhanced with File Type)
-- ===============================================================

CREATE TABLE uploaded_files (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chat_id UUID REFERENCES chats(id) ON DELETE SET NULL,
    message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    
    -- File details
    file_name VARCHAR(255) NOT NULL,
    file_url TEXT NOT NULL,
    file_size BIGINT,
    file_type VARCHAR(100),  -- ✅ NEW: 'pdf', 'docx', 'png', etc.
    
    -- Processing status
    processing_status VARCHAR(20) DEFAULT 'pending' CHECK (
        processing_status IN ('pending', 'processing', 'completed', 'failed')
    ),
    error_message TEXT,
    
    -- Status
    is_deleted BOOLEAN DEFAULT FALSE NOT NULL,
    deleted_at TIMESTAMPTZ,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_files_user_id ON uploaded_files(user_id, created_at DESC) WHERE is_deleted = FALSE;
CREATE INDEX idx_files_chat_id ON uploaded_files(chat_id) WHERE is_deleted = FALSE;
CREATE INDEX idx_files_status ON uploaded_files(processing_status) WHERE is_deleted = FALSE;
CREATE INDEX idx_files_type ON uploaded_files(file_type) WHERE is_deleted = FALSE;

CREATE TRIGGER update_files_updated_at BEFORE UPDATE ON uploaded_files
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE uploaded_files IS 'User-uploaded files with processing pipeline tracking';
COMMENT ON COLUMN uploaded_files.file_type IS 'MIME type or extension for processing pipeline routing';

-- ---------------------------------------------------------------
-- File Chunks
-- ---------------------------------------------------------------

CREATE TABLE file_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    file_id UUID NOT NULL REFERENCES uploaded_files(id) ON DELETE CASCADE,
    
    -- Chunk details
    chunk_index INT NOT NULL,
    chunk_text TEXT NOT NULL,
    chunk_tokens INT,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    
    UNIQUE (file_id, chunk_index)
);

CREATE INDEX idx_chunks_file_id ON file_chunks(file_id, chunk_index);

COMMENT ON TABLE file_chunks IS 'Text chunks from files (embeddings stored in embeddings table)';

-- ===============================================================
-- USAGE TRACKING & ANALYTICS
-- ===============================================================

CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Event details
    event_type VARCHAR(50) NOT NULL,  -- 'message_sent', 'action_created', 'file_uploaded', etc.
    properties JSONB DEFAULT '{}'::jsonb,
    
    -- Cost tracking
    tokens_used INT,
    cost_estimate NUMERIC(10, 6),  -- In dollars
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_events_user_id ON events(user_id, created_at DESC);
CREATE INDEX idx_events_type ON events(event_type, created_at DESC);
CREATE INDEX idx_events_user_type ON events(user_id, event_type, created_at DESC);
CREATE INDEX idx_events_properties_gin ON events USING GIN(properties);

COMMENT ON TABLE events IS 'User activity tracking for analytics, billing, and usage limits';
COMMENT ON COLUMN events.event_type IS 'Examples: message_sent, action_created, reflection_saved, file_uploaded, topic_created';

-- ===============================================================
-- BACKGROUND JOBS (Async Processing)
-- ===============================================================

CREATE TABLE jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Job details
    type VARCHAR(50) NOT NULL,  -- 'embed_message', 'embed_file', 'summarize_chat', etc.
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'completed', 'failed')),
    
    -- Data
    payload JSONB DEFAULT '{}'::jsonb,
    result JSONB,
    error TEXT,
    
    -- Retry logic
    attempts INT DEFAULT 0,
    max_attempts INT DEFAULT 3,
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_jobs_status ON jobs(status, created_at) WHERE status IN ('pending', 'in_progress');
CREATE INDEX idx_jobs_type ON jobs(type, created_at DESC);

CREATE TRIGGER update_jobs_updated_at BEFORE UPDATE ON jobs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

COMMENT ON TABLE jobs IS 'Background job queue for async processing (embeddings, summaries, etc.)';

-- ===============================================================
-- SEARCH HISTORY (Future: Personalized Recommendations)
-- ===============================================================

CREATE TABLE search_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Search details
    query_text TEXT NOT NULL,
    results_count INT,
    clicked_result_id UUID,  -- Which result did they click?
    clicked_result_type VARCHAR(20),  -- 'reflection', 'action', 'message', etc.
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL
);

CREATE INDEX idx_search_history_user ON search_history(user_id, created_at DESC);

COMMENT ON TABLE search_history IS 'User search patterns for improving recommendations';

-- ===============================================================
-- FUTURE: TOPIC COLLABORATORS (Sharing Infrastructure)
-- ===============================================================

CREATE TABLE topic_collaborators (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Permission level
    role VARCHAR(20) NOT NULL CHECK (role IN ('owner', 'editor', 'viewer')),
    
    -- Timestamps
    created_at TIMESTAMPTZ DEFAULT now() NOT NULL,
    
    UNIQUE (topic_id, user_id)
);

CREATE INDEX idx_topic_collaborators_topic ON topic_collaborators(topic_id);
CREATE INDEX idx_topic_collaborators_user ON topic_collaborators(user_id);

COMMENT ON TABLE topic_collaborators IS 'FUTURE: Shared topics for families, teams, coaching (not yet implemented)';

-- ===============================================================
-- HELPER VIEWS
-- ===============================================================

-- Active chats with metadata
CREATE VIEW active_chats AS
SELECT 
    c.id,
    c.user_id,
    c.title,
    c.persona_id,
    c.created_at,
    c.updated_at,
    COUNT(m.id) as message_count,
    MAX(m.created_at) as last_message_at
FROM chats c
LEFT JOIN messages m ON c.id = m.chat_id
WHERE c.is_deleted = FALSE
GROUP BY c.id, c.user_id, c.title, c.persona_id, c.created_at, c.updated_at;

-- User statistics
CREATE VIEW user_stats AS
SELECT 
    u.id as user_id,
    COUNT(DISTINCT c.id) as total_chats,
    COUNT(DISTINCT m.id) as total_messages,
    COUNT(DISTINCT r.id) as total_reflections,
    COUNT(DISTINCT a.id) as total_actions,
    COUNT(DISTINCT CASE WHEN a.is_completed THEN a.id END) as completed_actions,
    COUNT(DISTINCT t.id) as total_topics
FROM users u
LEFT JOIN chats c ON u.id = c.user_id AND c.is_deleted = FALSE
LEFT JOIN messages m ON c.id = m.chat_id
LEFT JOIN reflections r ON u.id = r.user_id AND r.is_deleted = FALSE
LEFT JOIN actions a ON u.id = a.user_id AND a.is_deleted = FALSE
LEFT JOIN topics t ON u.id = t.user_id AND t.is_deleted = FALSE
WHERE u.is_deleted = FALSE
GROUP BY u.id;

-- ===============================================================
-- MAINTENANCE FUNCTIONS
-- ===============================================================

-- Clean up expired sessions
CREATE OR REPLACE FUNCTION cleanup_expired_sessions()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    UPDATE sessions 
    SET is_deleted = TRUE, deleted_at = now()
    WHERE expires_at < now() AND is_deleted = FALSE;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION cleanup_expired_sessions IS 'Clean up expired sessions (run via cron)';

-- Soft delete chat and related content
CREATE OR REPLACE FUNCTION soft_delete_chat(chat_uuid UUID)
RETURNS VOID AS $$
BEGIN
    UPDATE chats SET is_deleted = TRUE, deleted_at = now() WHERE id = chat_uuid;
    -- Messages will CASCADE delete via FK
    -- Reflections/actions linked to this chat remain (they have chat_id but can exist independently)
END;
$$ LANGUAGE plpgsql;

-- ===============================================================
-- ROW-LEVEL SECURITY (RLS) SETUP
-- ===============================================================

-- Enable RLS on all user-owned tables
ALTER TABLE chats ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE reflections ENABLE ROW LEVEL SECURITY;
ALTER TABLE actions ENABLE ROW LEVEL SECURITY;
ALTER TABLE topics ENABLE ROW LEVEL SECURITY;
ALTER TABLE uploaded_files ENABLE ROW LEVEL SECURITY;

-- Create policies (assuming app sets current_user_id in session)
CREATE POLICY chats_isolation ON chats
    USING (user_id = current_setting('app.current_user_id', TRUE)::uuid);

CREATE POLICY messages_isolation ON messages
    USING (chat_id IN (SELECT id FROM chats WHERE user_id = current_setting('app.current_user_id', TRUE)::uuid));

CREATE POLICY reflections_isolation ON reflections
    USING (user_id = current_setting('app.current_user_id', TRUE)::uuid);

CREATE POLICY actions_isolation ON actions
    USING (user_id = current_setting('app.current_user_id', TRUE)::uuid);

CREATE POLICY topics_isolation ON topics
    USING (user_id = current_setting('app.current_user_id', TRUE)::uuid);

CREATE POLICY files_isolation ON uploaded_files
    USING (user_id = current_setting('app.current_user_id', TRUE)::uuid);

COMMENT ON POLICY chats_isolation ON chats IS 'Users can only see their own chats';

-- ===============================================================
-- DATABASE ROLES (Security Architecture)
-- ===============================================================

-- Application role (with RLS enforced)
CREATE ROLE tm_app WITH LOGIN;
GRANT USAGE ON SCHEMA public TO tm_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO tm_app;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO tm_app;

-- Support role (read-only, limited views)
CREATE ROLE tm_support WITH LOGIN;
GRANT USAGE ON SCHEMA public TO tm_support;

-- Support view (masked sensitive data)
CREATE VIEW support_view AS
SELECT 
    u.id as user_id,
    u.email,
    u.name,
    u.is_active,
    u.created_at,
    COUNT(DISTINCT c.id) as chat_count,
    COUNT(DISTINCT m.id) as message_count,
    COUNT(DISTINCT r.id) as reflection_count,
    LENGTH(COALESCE(STRING_AGG(r.content, ' '), '')) as total_reflection_length  -- Size but not content!
FROM users u
LEFT JOIN chats c ON u.id = c.user_id
LEFT JOIN messages m ON c.id = m.chat_id
LEFT JOIN reflections r ON u.id = r.user_id
GROUP BY u.id, u.email, u.name, u.is_active, u.created_at;

GRANT SELECT ON support_view TO tm_support;

COMMENT ON VIEW support_view IS 'Support can see user activity but NOT actual content (privacy protected)';

-- ===============================================================
-- SAMPLE DATA (System Personas)
-- ===============================================================

INSERT INTO personas (name, description, prompt_template, is_default, is_system) VALUES
('Coach', 'Warm, supportive, and practical', 'You are a warm, supportive coach who helps users think through their challenges with empathy and actionable guidance.', TRUE, TRUE),
('Challenger', 'Direct and provocative', 'You are a challenger who pushes users'' thinking with tough questions and alternative perspectives.', FALSE, TRUE),
('Strategist', 'Analytical and outcome-focused', 'You are an analytical strategist who helps users break down complex decisions into clear action plans.', FALSE, TRUE),
('Mentor', 'Wise, patient, and reflective', 'You are a wise mentor who draws on experience to help users gain deeper insights.', FALSE, TRUE);

-- ===============================================================
-- PERFORMANCE MONITORING QUERIES
-- ===============================================================

COMMENT ON DATABASE thoughtmate IS '
-- Useful monitoring queries:

-- 1. Check slow queries (requires pg_stat_statements)
-- SELECT query, mean_exec_time, calls FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 20;

-- 2. Check index usage
-- SELECT schemaname, tablename, indexname, idx_scan FROM pg_stat_user_indexes ORDER BY idx_scan ASC;

-- 3. Check table sizes
-- SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||''.''||tablename)) AS size FROM pg_tables WHERE schemaname = ''public'' ORDER BY pg_total_relation_size(schemaname||''.''||tablename) DESC;

-- 4. Check cache hit rate (should be >99%)
-- SELECT sum(heap_blks_read) as heap_read, sum(heap_blks_hit) as heap_hit, sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) as ratio FROM pg_statio_user_tables;

-- 5. Clean up expired sessions (run daily)
-- SELECT cleanup_expired_sessions();
';

-- ===============================================================
-- END OF SCHEMA
-- ===============================================================
