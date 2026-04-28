CREATE TABLE worklist_items (
    id SERIAL PRIMARY KEY,
    study_id INT REFERENCES studies_metadata(id),
    status VARCHAR(50) NOT NULL DEFAULT 'NEW', -- NEW → ASSIGNED → IN_REVIEW → REPORTED → CLOSED
    priority VARCHAR(20) DEFAULT 'ROUTINE', -- ROUTINE, URGENT, STAT
    assigned_to VARCHAR(255), -- Authentik user sub
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    due_date TIMESTAMP,
    site_id INT REFERENCES sites(id)
);

CREATE TABLE worklist_comments (
    id SERIAL PRIMARY KEY,
    worklist_id INT REFERENCES worklist_items(id),
    user_id VARCHAR(255) NOT NULL,
    comment TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);
