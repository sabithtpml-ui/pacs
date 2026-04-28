CREATE TABLE reports (
    id SERIAL PRIMARY KEY,
    study_id INT REFERENCES studies_metadata(id),
    worklist_id INT REFERENCES worklist_items(id),
    author_id VARCHAR(255) NOT NULL,
    status VARCHAR(20) DEFAULT 'DRAFT', -- DRAFT, FINALIZED, SIGNED
    content TEXT,
    signing_type VARCHAR(20), -- DIGITAL, MANUAL
    pdf_url TEXT,
    signature_data TEXT, -- Base64 drawing
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE share_links (
    id SERIAL PRIMARY KEY,
    study_id INT REFERENCES studies_metadata(id),
    token VARCHAR(255) UNIQUE NOT NULL,
    created_by VARCHAR(255),
    expires_at TIMESTAMP NOT NULL,
    access_count INT DEFAULT 0,
    revoked BOOLEAN DEFAULT FALSE
);
