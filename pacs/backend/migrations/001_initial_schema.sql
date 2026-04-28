CREATE TABLE tenants (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE sites (
    id SERIAL PRIMARY KEY,
    tenant_id INT REFERENCES tenants(id),
    name VARCHAR(255) NOT NULL,
    location TEXT
);

CREATE TABLE studies_metadata (
    id SERIAL PRIMARY KEY,
    orthanc_id VARCHAR(64) UNIQUE NOT NULL,
    study_uid VARCHAR(255),
    patient_name VARCHAR(255),
    patient_id VARCHAR(128),
    study_date DATE,
    modality VARCHAR(20),
    description TEXT,
    site_id INT REFERENCES sites(id),
    thumbnail_url TEXT,
    num_series INT DEFAULT 0,
    num_instances INT DEFAULT 0,
    ingested_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE series_metadata (
    id SERIAL PRIMARY KEY,
    study_id INT REFERENCES studies_metadata(id),
    orthanc_id VARCHAR(64) UNIQUE NOT NULL,
    series_uid VARCHAR(255),
    series_number INT,
    series_description TEXT,
    num_instances INT DEFAULT 0
);

CREATE TABLE audit_log (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(255), -- Authentik user ID (sub claim)
    user_email VARCHAR(255),
    action VARCHAR(64) NOT NULL, -- STUDY_VIEWED, USER_LOGIN, etc.
    resource_type VARCHAR(64),
    resource_id VARCHAR(255),
    ip_address VARCHAR(64),
    timestamp TIMESTAMP DEFAULT NOW(),
    details JSONB
);

-- Indexes
CREATE INDEX idx_studies_patient_name ON studies_metadata(patient_name);
CREATE INDEX idx_studies_study_date ON studies_metadata(study_date);
CREATE INDEX idx_studies_modality ON studies_metadata(modality);
CREATE INDEX idx_studies_site_id ON studies_metadata(site_id);
CREATE INDEX idx_audit_user_id ON audit_log(user_id);
CREATE INDEX idx_audit_timestamp ON audit_log(timestamp);
