# PACS System - Database Design Document

## 1. Overview
The PACS (Picture Archiving and Communication System) uses a robust relational database backend to manage structured metadata, system security auditing, tenant management, and user-generated reports. 

**Core Technologies:**
- **Database Engine:** PostgreSQL 15.x
- **Extension:** `pg_trgm` (for fuzzy string matching on patient names and IDs)
- **Object Storage Mapping:** Raw DICOM files are mapped via the `orthanc_id` column to the Object Storage/MinIO layers.

---

## 2. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    TENANTS ||--o{ SITES : "manages"
    SITES ||--o{ STUDIES : "hosts"
    SITES ||--o{ WORKLISTS : "filters"
    
    STUDIES ||--o{ SERIES : "contains"
    STUDIES ||--o{ WORKLISTS : "tracked by"
    STUDIES ||--o{ REPORTS : "has"
    STUDIES ||--o{ SHARE_LINKS : "accessed via"
    
    WORKLISTS ||--o{ COMMENTS : "has logs"
    WORKLISTS ||--o{ REPORTS : "documented by"
    
    INTEGRATION_CONFIGS ||--o{ INTEGRATION_LOGS : "generates"

    TENANTS {
        int id PK
        string name
        timestamp created_at
    }
    SITES {
        int id PK
        int tenant_id FK
        string name
        text location
    }
    STUDIES {
        int id PK
        string orthanc_id UK
        string study_uid UK
        string patient_name
        string patient_id
        date study_date
        string modality
        int site_id FK
    }
    SERIES {
        int id PK
        int study_id FK
        string orthanc_id UK
        string series_uid UK
    }
    WORKLISTS {
        int id PK
        int study_id FK
        string status
        string priority
    }
    COMMENTS {
        int id PK
        int worklist_id FK
        string user_id
        text comment
    }
    REPORTS {
        int id PK
        int study_id FK
        int worklist_id FK
        string status
        text content
    }
    SHARE_LINKS {
        int id PK
        int study_id FK
        string token UK
        timestamp expires_at
    }
    AUDIT_LOG {
        bigint id PK
        string user_id
        string action
    }
```

---

## 3. Data Dictionary

### General Configurations
| Table Name | Description |
|---|---|
| `tenants` | Represents independent hospital groups or organizational bodies. |
| `sites` | Represents physical locations (branches) under a specific tenant. |

### Diagnostic Data
| Table Name | Description |
|---|---|
| `studies` | Parsed metadata for a root DICOM Study. Linked to Orthanc's internal ID. |
| `series` | Metadata for specific sequences (e.g., Axial T1, Sagittal T2) inside a study. |
| `worklist_items` | Active queue tracking state. Reflects clinical workflow (e.g., Unread, Dictated). |
| `worklist_comments` | A log of messages back-and-forth between doctors on a specific study. |
| `reports` | Final diagnostic determinations. Stores rich-text content and signature hashes. |
| `share_links` | Secure tokens temporarily granted to guests or external physicians. |

### System & Telemetry
| Table Name | Description |
|---|---|
| `audit_log` | High-throughput write-only table mapping all PHI read/writes to specific users. |
| `integration_configs`| Webhook and API registration for forwarding payloads (HL7/DICOM) outboard. |
| `integration_logs` | Real-time response data ensuring messages were successfully delivered. |

---

## 4. Database Schema Detailed Tables

This section details the schema structure for the backend API instances. Note: The database uses the `uuid-ossp` and `pg_trgm` extensions.

### 4.1 Tenant & Sites

**Table: `tenants`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier for the tenant |
| `name` | VARCHAR(255) | NOT NULL | Name of the tenant organization |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |

**Table: `sites`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier for the site |
| `tenant_id` | INTEGER | REFERENCES tenants(id) ON DELETE CASCADE | Associated tenant |
| `name` | VARCHAR(255) | NOT NULL | Site name |
| `location` | TEXT | | Physical location details |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |

### 4.2 DICOM Metadata

**Table: `studies`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `orthanc_id` | VARCHAR(64) | UNIQUE NOT NULL | Linked Orthanc Internal ID |
| `study_uid` | VARCHAR(128) | UNIQUE NOT NULL | Original DICOM StudyUID |
| `patient_name` | VARCHAR(255) | | Patient's Name |
| `patient_id` | VARCHAR(128) | | Patient's ID |
| `study_date` | DATE | | Date of the study |
| `modality` | VARCHAR(16) | | Imaging Modality (e.g., MR, CT) |
| `description` | TEXT | | Study description |
| `site_id` | INTEGER | REFERENCES sites(id) ON DELETE CASCADE | Origin site |
| `thumbnail_url` | TEXT | | URL/path to thumbnail image |
| `num_series` | INTEGER | DEFAULT 0 | Count of series in study |
| `num_instances` | INTEGER | DEFAULT 0 | Count of instances in study |
| `ingested_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Ingestion timestamp |

*Indexes:*
- `idx_studies_patient_name`: USING gin (patient_name gin_trgm_ops) (Fuzzy matching)
- `idx_studies_patient_id`: (patient_id)
- `idx_studies_modality`: (modality)

**Table: `series`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `study_id` | INTEGER | REFERENCES studies(id) ON DELETE CASCADE | Associated study |
| `orthanc_id` | VARCHAR(64) | UNIQUE NOT NULL | Linked Orthanc Internal ID |
| `series_uid` | VARCHAR(128) | NOT NULL | Original DICOM SeriesUID |
| `series_number`| INTEGER | | DICOM Series Number |
| `series_description`| TEXT | | Series description |
| `num_instances`| INTEGER | DEFAULT 0 | Count of instances in series |

### 4.3 Radiologist Workflow

*Custom Enum:* `worklist_status` AS ENUM ('UNREAD', 'IN_PROGRESS', 'DICTATED', 'SIGNED')

**Table: `worklist_items`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `study_id` | INTEGER | REFERENCES studies(id) ON DELETE CASCADE | Study assigned |
| `status` | worklist_status | DEFAULT 'UNREAD' | Workflow state |
| `priority` | VARCHAR(32) | DEFAULT 'ROUTINE' | Priority level |
| `assigned_to`| VARCHAR(128) | | Bound to Authentik User UUID |
| `due_date` | TIMESTAMP WITH TIME ZONE | | Expected turnaround time |
| `site_id` | INTEGER | REFERENCES sites(id) | Reading site |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Last update timestamp |

**Table: `worklist_comments`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `worklist_id`| INTEGER | REFERENCES worklist_items(id) ON DELETE CASCADE| Associated worklist item |
| `user_id` | VARCHAR(128) | NOT NULL | Author's UUID |
| `comment` | TEXT | NOT NULL | Comment content |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |

### 4.4 Reporting & Sharing

**Table: `reports`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `study_id` | INTEGER | REFERENCES studies(id) ON DELETE CASCADE | Associated study |
| `worklist_id`| INTEGER | REFERENCES worklist_items(id) ON DELETE SET NULL| Associated worklist task |
| `author_id`  | VARCHAR(128) | NOT NULL | Author's UUID |
| `status`     | VARCHAR(32) | DEFAULT 'DRAFT' | Report status |
| `content`    | TEXT | NOT NULL | Rich-text or HTML content |
| `pdf_url`    | TEXT | | Link to finalized PDF |
| `signing_type`| VARCHAR(64) | | Type of signature used |
| `signature_data`| TEXT | | Cryptographic hash/stamp |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Last update timestamp |

**Table: `share_links`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `study_id` | INTEGER | REFERENCES studies(id) ON DELETE CASCADE | Associated study |
| `token` | VARCHAR(128) | UNIQUE NOT NULL | Access token |
| `created_by` | VARCHAR(128) | NOT NULL | User who created link |
| `expires_at` | TIMESTAMP WITH TIME ZONE | NOT NULL | Expiration timestamp |
| `access_count`| INTEGER | DEFAULT 0 | Times accessed |
| `revoked` | BOOLEAN | DEFAULT FALSE | Revocation flag |
| `username` | VARCHAR(128) | | Guest access username |
| `password` | VARCHAR(255) | | Guest access hashed password|

*Indexes:*
- `idx_share_links_token`: (token)

### 4.5 Auditing & Integrations

**Table: `audit_log`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | BIGSERIAL | PRIMARY KEY | Unique identifier |
| `user_id` | VARCHAR(128) | NOT NULL | User's UUID |
| `user_email` | VARCHAR(255) | | User's email |
| `action` | VARCHAR(64) | NOT NULL | Action (e.g., 'READ_STUDY') |
| `resource_type`| VARCHAR(64) | | Type of resource affected |
| `resource_id`| VARCHAR(128) | | ID of resource affected |
| `ip_address` | VARCHAR(45) | | Requester IP |
| `details` | JSONB | | Additional context payload |
| `timestamp` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Event timestamp |

*Indexes:*
- `idx_audit_log_timestamp`: (timestamp)
- `idx_audit_log_user_id`: (user_id)

**Table: `integration_configs`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `name` | VARCHAR(255) | NOT NULL | Rule/integration name |
| `enabled` | BOOLEAN | DEFAULT TRUE | Active flag |
| `target_url` | TEXT | NOT NULL | Webhook/API endpoint |
| `secret_key` | VARCHAR(255) | | Auth secret |
| `config_data`| JSONB | | Additional config data |

**Table: `integration_logs`**
| Column | Data Type | Constraints & Defaults | Description |
|--------|-----------|------------------------|-------------|
| `id` | SERIAL | PRIMARY KEY | Unique identifier |
| `integration_config_id` | INTEGER | REFERENCES integration_configs(id) ON DELETE CASCADE | Integration rule |
| `event_type` | VARCHAR(64) | NOT NULL | Type of event fired |
| `status` | VARCHAR(32) | NOT NULL | Result (e.g., 'SUCCESS') |
| `request_data`| JSONB | | Payload sent |
| `response_data`| JSONB | | Reply received |
| `error_message`| TEXT | | Error trace if failed |
| `executed_at`| TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Execution timestamp |

