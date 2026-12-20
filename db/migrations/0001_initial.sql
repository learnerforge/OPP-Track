-- OPP-Track normalized catalogue, migration 0001.
-- Apply once to a new Neon PostgreSQL database.
-- Do not put credentials or scraped data in this file.

BEGIN;

CREATE TABLE IF NOT EXISTS schema_migrations (
  version TEXT PRIMARY KEY,
  applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sources (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  key TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  base_url TEXT,
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS opportunities (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  public_id TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  slug TEXT NOT NULL,
  summary TEXT,
  description TEXT,
  category TEXT NOT NULL CHECK (category IN (
    'Hackathon', 'Internship', 'Competition', 'Certification',
    'Scholarship', 'Fellowship', 'Event'
  )),
  format TEXT NOT NULL DEFAULT 'Other' CHECK (format IN (
    'Meetup', 'Conference', 'Workshop', 'Webinar', 'Bootcamp',
    'Summit', 'Challenge', 'Course', 'Other'
  )),
  lifecycle TEXT NOT NULL DEFAULT 'Unknown' CHECK (lifecycle IN (
    'Upcoming', 'Ongoing', 'Completed', 'Cancelled', 'Postponed', 'Unknown'
  )),
  delivery_mode TEXT NOT NULL DEFAULT 'Unknown' CHECK (delivery_mode IN (
    'Online', 'In-person', 'Hybrid', 'Unknown'
  )),
  cost_model TEXT NOT NULL DEFAULT 'Unknown' CHECK (cost_model IN (
    'Free', 'Paid', 'Free/Paid options', 'Unknown'
  )),
  cost_amount NUMERIC(12,2),
  currency CHAR(3),
  organizer_name TEXT,
  city TEXT,
  region TEXT,
  country_code CHAR(2) NOT NULL DEFAULT 'IN',
  venue TEXT,
  timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  start_at TIMESTAMPTZ,
  end_at TIMESTAMPTZ,
  application_deadline TIMESTAMPTZ,
  registration_url TEXT,
  canonical_url TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'published' CHECK (status IN (
    'draft', 'published', 'hidden', 'rejected'
  )),
  verification_status TEXT NOT NULL DEFAULT 'needs_review' CHECK (verification_status IN (
    'verified', 'needs_review', 'unverified', 'closed_expired'
  )),
  verification_confidence NUMERIC(4,3) CHECK (
    verification_confidence IS NULL OR
    (verification_confidence >= 0 AND verification_confidence <= 1)
  ),
  first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_verified_at TIMESTAMPTZ,
  source_fingerprint TEXT NOT NULL UNIQUE,
  search_vector TSVECTOR GENERATED ALWAYS AS (
    setweight(to_tsvector('simple', COALESCE(title, '')), 'A') ||
    setweight(to_tsvector('simple', COALESCE(organizer_name, '')), 'B') ||
    setweight(to_tsvector('simple', COALESCE(city, '')), 'B') ||
    setweight(to_tsvector('simple', COALESCE(summary, '')), 'C') ||
    setweight(to_tsvector('simple', COALESCE(description, '')), 'D')
  ) STORED,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  CONSTRAINT opportunity_dates_valid CHECK (
    start_at IS NULL OR end_at IS NULL OR end_at >= start_at
  ),
  CONSTRAINT opportunity_cost_valid CHECK (
    cost_amount IS NULL OR cost_amount >= 0
  ),
  CONSTRAINT opportunity_url_valid CHECK (
    canonical_url ~* '^https?://' AND
    (registration_url IS NULL OR registration_url ~* '^https?://')
  )
);

CREATE TABLE IF NOT EXISTS opportunity_sources (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  opportunity_id BIGINT NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
  source_id BIGINT NOT NULL REFERENCES sources(id) ON DELETE RESTRICT,
  external_id TEXT,
  source_url TEXT NOT NULL,
  source_fingerprint TEXT NOT NULL,
  first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (source_id, source_fingerprint),
  UNIQUE (opportunity_id, source_id, source_url)
);

CREATE TABLE IF NOT EXISTS topics (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  key TEXT NOT NULL UNIQUE,
  label TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS opportunity_topics (
  opportunity_id BIGINT NOT NULL REFERENCES opportunities(id) ON DELETE CASCADE,
  topic_id BIGINT NOT NULL REFERENCES topics(id) ON DELETE RESTRICT,
  PRIMARY KEY (opportunity_id, topic_id)
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  run_key TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL CHECK (status IN (
    'running', 'staged', 'validated', 'published', 'failed'
  )),
  started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  finished_at TIMESTAMPTZ,
  source_count INTEGER NOT NULL DEFAULT 0 CHECK (source_count >= 0),
  fetched_count INTEGER NOT NULL DEFAULT 0 CHECK (fetched_count >= 0),
  accepted_count INTEGER NOT NULL DEFAULT 0 CHECK (accepted_count >= 0),
  rejected_count INTEGER NOT NULL DEFAULT 0 CHECK (rejected_count >= 0),
  duplicate_count INTEGER NOT NULL DEFAULT 0 CHECK (duplicate_count >= 0),
  published_count INTEGER NOT NULL DEFAULT 0 CHECK (published_count >= 0),
  summary JSONB NOT NULL DEFAULT '{}'::JSONB,
  error_summary TEXT
);

-- Temporary, compact normalized candidates. Purge rows after successful promotion.
-- Never store raw HTML, browser traces, screenshots or full response bodies here.
CREATE TABLE IF NOT EXISTS opportunity_staging (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ingestion_run_id BIGINT NOT NULL REFERENCES ingestion_runs(id) ON DELETE CASCADE,
  source_key TEXT NOT NULL,
  source_fingerprint TEXT NOT NULL,
  payload JSONB NOT NULL,
  payload_sha256 CHAR(64) NOT NULL,
  validation_errors TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (ingestion_run_id, source_key, source_fingerprint)
);

CREATE INDEX IF NOT EXISTS opportunities_status_start_idx
  ON opportunities (status, start_at)
  WHERE status = 'published';
CREATE INDEX IF NOT EXISTS opportunities_city_start_idx
  ON opportunities (city, start_at)
  WHERE status = 'published';
CREATE INDEX IF NOT EXISTS opportunities_format_start_idx
  ON opportunities (format, start_at)
  WHERE status = 'published';
CREATE INDEX IF NOT EXISTS opportunities_category_start_idx
  ON opportunities (category, start_at)
  WHERE status = 'published';
CREATE INDEX IF NOT EXISTS opportunities_cost_start_idx
  ON opportunities (cost_model, start_at)
  WHERE status = 'published';
CREATE INDEX IF NOT EXISTS opportunities_search_idx
  ON opportunities USING GIN (search_vector);
CREATE INDEX IF NOT EXISTS opportunity_sources_opportunity_idx
  ON opportunity_sources (opportunity_id);
CREATE INDEX IF NOT EXISTS opportunity_sources_source_idx
  ON opportunity_sources (source_id);
CREATE INDEX IF NOT EXISTS opportunity_topics_topic_idx
  ON opportunity_topics (topic_id);
CREATE INDEX IF NOT EXISTS staging_run_idx
  ON opportunity_staging (ingestion_run_id);

INSERT INTO topics (key, label) VALUES
  ('ai', 'AI'),
  ('genai', 'GenAI'),
  ('machine-learning', 'Machine Learning'),
  ('data-science', 'Data Science'),
  ('web-development', 'Web Development'),
  ('cloud', 'Cloud'),
  ('cybersecurity', 'Cybersecurity'),
  ('open-source', 'Open Source'),
  ('startups', 'Startups'),
  ('founders', 'Founders'),
  ('robotics', 'Robotics'),
  ('design', 'Design'),
  ('other', 'Other')
ON CONFLICT (key) DO NOTHING;

INSERT INTO schema_migrations (version) VALUES ('0001_initial')
ON CONFLICT (version) DO NOTHING;

COMMIT;
