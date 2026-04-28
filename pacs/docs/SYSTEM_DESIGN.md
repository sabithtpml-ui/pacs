# SYSTEM DESIGN: Picture Archiving and Communication System (PACS)

## 1. INTRODUCTION

Software design is a process through which requirements are translated into a representation of the software. In detailed design, we specify how the modules in the system interact with each other. Detailed specification is given by explaining in natural language what the modules are supposed to do. Detail design specification describes the features of the system. Detail design is the refinement of the system design that essentially expands system design to contain more detailed descriptions of the processing logic of the components and data structures such that the design can be easily implemented.

The Picture Archiving and Communication System (PACS) is a medical imaging technology that provides economical storage and convenient access to images from multiple modalities (source machine types). This document focuses on the end-to-end design of the modern PACS project, which serves as a comprehensive system for radiologists, administrators, and referring physicians.

The system incorporates the following core technologies:
* **Frontend**: React-based dashboard with OHIF Viewer integration.
* **Backend**: FastAPI (Python) functioning as the primary orchestration layer.
* **Storage & DICOM Handling**: Orthanc for DICOM standards and MinIO for S3-compatible scale-out object storage.
* **Authentication**: Authentik for identity and access management.
* **Database**: PostgreSQL (structured metadata).

---

## 2. CONTEXT FLOW DIAGRAM (LEVEL 0)

A context flow diagram is a top-level data flow diagram (Level 0). It only contains one process node that generalizes the function of the entire system in relationship to external entities. In the context diagram, the entire system is treated as a single process and all its inputs, outputs, sinks, and sources are identified and shown.

```mermaid
flowchart TD
    %% Entities
    Admin([Administrator])
    Radiologist([Radiologist / User])
    Modality([DICOM Modalities / external])
    ExternalSys([External Systems / Webhooks])

    %% Main Process
    System{{PACS System}}

    %% Relationships
    Admin -- Configs, User Management, Site Setup --> System
    System -- System Logs, Metrics, Integration Status --> Admin

    Radiologist -- Search, View Images, Write Reports, Share --> System
    System -- Dicom Images, Patient Data, Worklists --> Radiologist

    Modality -- DICOM pushes (C-STORE) --> System
    System -- Acknowledgments (C-ECHO) --> Modality

    System -- Notification / Webhook payloads --> ExternalSys
    ExternalSys -- External updates --> System
```

---

## 3. RULES REGARDING DFD CONSTRUCTION

Data Flow Diagram is a graphical representation of a system or a portion of the system. It consists of data flows, processes, sources, and sinks, and stores all the description through the use of easily understood symbols.

### Rules:
* A process cannot have only outputs.
* A process cannot have only inputs.
* The inputs to a process must be sufficient to produce the outputs from the process.
* All data stores must be connected to at least one process.
* All data stores must be connected to a source or sink.
* A data flow can have only one direction of flow. Multiple data flows to and/or from the same process and data store must be shown by separate arrows.
* If the exact same data flows to two separate arrows, it should be represented by a forked arrow.
* Data cannot flow directly back into the process it has just left. All data flows must be named using a noun phrase.

### DFD Symbols:
* **Process (Oval / Rounded Rectangle):** A process transforms incoming data flow into outgoing data flow. 
* **Datastore (Open Rectangle / Parallel Lines):** Data stores are repositories of data in the system.
* **Data Flow (Arrow):** Data flows are pipelines through which packets of information flow.
* **External Entity (Rectangle):** External entities are objects outside the system with which the system communicates.

---

## 4. DFD LEVEL 1

This level breaks down the main PACS system into its core functional sub-processes. This helps in understanding the major modules: Ingestion, Worklist Management, Reporting, Sharing, Authentication, and Integration.

```mermaid
flowchart TD
    %% External Entities
    User([User/Radiologist])
    Admin([System Admin])
    Modality([Imaging Modalities])
    
    %% Processes (Level 1)
    P1((1.0 Auth & Authz))
    P2((2.0 Image Ingestion))
    P3((3.0 Worklist Mgmt))
    P4((4.0 Reporting Module))
    P5((5.0 Share link Gen))
    P6((6.0 Integrations))

    %% Data Stores
    D1[(DB: Audit & Users)]
    D2[(DB: Studies & Series)]
    D3[(DB: Worklist & Comments)]
    D4[(DB: Reports)]
    D5[(DB: Sharing & Keys)]
    D6[(DB: Configs)]

    %% Flows
    User -->|Credentials| P1
    P1 -->|Tokens| User
    Admin -->|System Policies| P1
    P1 --- D1
    
    Modality -->|DICOM Files| P2
    P2 --- D2
    
    User -->|Metadata Search| P3
    P3 --- D3
    D3 -.-> D2

    User -->|Diagnostic Text, Signatures| P4
    P4 --- D4
    D4 -.-> D3

    User -->|Request Sharing| P5
    P5 --- D5
    
    Admin -->|Webhook Config| P6
    P6 --- D6
```

---

## 5. DFD LEVEL 2

### 5.1 DFD Level 2 (Auth & Authorization)
Refining Process 1.0 to detail how identity and authentication happen.

```mermaid
flowchart LR
    User([User])
    Admin([Admin])
    
    P1_1((1.1 Validate Login))
    P1_2((1.2 Validate Permissions))
    P1_3((1.3 Record Audit Log))

    DB_Audit[(Audit Logs)]
    Authentik[[OIDC Identity Provider]]

    User -->|Username, Password| P1_1
    P1_1 <-->|OIDC Token verification| Authentik
    P1_1 -->|Session Token| User
    
    User -->|API Request + Token| P1_2
    P1_2 -->|Authorized| User
    P1_2 -->|Access Action| P1_3
    P1_3 --> DB_Audit
```

### 5.2 DFD Level 2 (Image Ingestion & Processing)
Refining Process 2.0 to detail how a DICOM study is processed.

```mermaid
flowchart LR
    Modality([Scanner Modality])
    
    P2_1((2.1 Receive DICOM))
    P2_2((2.2 Parse DICOM Tags))
    P2_3((2.3 Store Study Metadata))
    P2_4((2.4 Dispatch Event Notification))

    DCM_Store[(Orthanc/MinIO)]
    DB_Metadata[(Studies Metadata)]

    Modality -->|DICOM File C-STORE| P2_1
    P2_1 -->|Raw DICOM| DCM_Store
    P2_1 --> P2_2
    P2_2 --> P2_3
    P2_3 --> DB_Metadata
    P2_3 --> P2_4
    P2_4 -->|Trigger Webhooks| System([Webhook System])
```

### 5.3 DFD Level 2 (Worklist & Comment Management)
Refining Process 3.0.

```mermaid
flowchart LR
    User([Radiologist])
    
    P3_1((3.1 Query Studies))
    P3_2((3.2 Assign Priority))
    P3_3((3.3 Add Comment))
    P3_4((3.4 Change Status))

    DB_Worklist[(Worklist Items)]
    DB_Comments[(Comments)]

    User -->|Filter Parameters| P3_1
    P3_1 <--> DB_Worklist
    P3_1 -->|Study List| User
    
    User -->|Priority Data| P3_2
    P3_2 --> DB_Worklist
    
    User -->|Text Comment| P3_3
    P3_3 --> DB_Comments
    
    User -->|New Status| P3_4
    P3_4 --> DB_Worklist
```

### 5.4 DFD Level 2 (Report Generation & Verification)
Refining Process 4.0.

```mermaid
flowchart LR
    User([Reporter/Doctor])
    
    P4_1((4.1 Draft Report))
    P4_2((4.2 Add Signature))
    P4_3((4.3 Finalize & PDF Gen))
    P4_4((4.4 Audit Trace))

    DB_Reports[(Reports)]

    User -->|Report Content| P4_1
    P4_1 --> DB_Reports
    
    User -->|Digital/Manual Signature| P4_2
    P4_2 --> DB_Reports
    
    User -->|Finalize Command| P4_3
    P4_3 --> DB_Reports
    P4_3 --> P4_4
    P4_4 -->|Report Signed Audit| AuditSys[(Audit DB)]
```

### 5.5 DFD Level 2 (Sharing Module)
Refining Process 5.0.

```mermaid
flowchart LR
    User([Authorizing User])
    Guest([External Recipient])
    
    P5_1((5.1 Create Share Token))
    P5_2((5.2 Evaluate Expiration))
    P5_3((5.3 Grant Guest Access))

    DB_Sharing[(Share Links)]

    User -->|Study ID, Expire Time| P5_1
    P5_1 --> DB_Sharing
    P5_1 -->|Generated Link| User
    
    Guest -->|URL with Token| P5_2
    P5_2 <--> DB_Sharing
    P5_2 -->|Pass/Fail| P5_3
    P5_3 -->|OHIF Viewer Render| Guest
```

### 5.6 DFD Level 2 ( Administrator Workflows )
This diagram highlights the data flows and specific permissions solely accessed by the System Administrator.

```mermaid
flowchart TD
    %% Administrator Node
    Admin([System Administrator])
    
    %% Admin Processes
    PA1((5.6.1 Manage Tenants & Sites))
    PA2((5.6.2 Configure RBAC & Users))
    PA3((5.6.3 Manage Integrations & Webhooks))
    PA4((5.6.4 Review Audit Logs))

    %% Data Stores
    D_Tenant[(DB: Tenants & Sites)]
    D_IAM[[Authentik IAM Provider]]
    D_Webhooks[(DB: Webhook Configs)]
    D_Audit[(DB: Audit Logs)]

    %% Connections
    Admin -->|Add/Remove Facilities| PA1
    PA1 <--> D_Tenant
    PA1 -->|Site Context| Admin

    Admin -->|Assign Roles & Policies| PA2
    PA2 <--> D_IAM
    
    Admin -->|Create HL7/DICOM Triggers| PA3
    PA3 <--> D_Webhooks

    Admin -->|Query HIPAA Traces| PA4
    PA4 --- D_Audit
    D_Audit -.->|Results| Admin
```

### 5.7 DFD Level 2 ( Radiologist Workflows )
This outlines the central clinical user journey for a Radiologist diagnosing cases.

```mermaid
flowchart TD
    %% Radiologist Node
    Rad([Radiologist])
    
    %% Clinical Processes
    PR1(("5.7.1 View Assigned Worklist"))
    PR2(("5.7.2 Load DICOM Viewer"))
    PR3(("5.7.3 Draft & Sign Reports"))
    PR4(("5.7.4 Request External Consult"))

    %% Data Stores/Services
    D_WL[("DB: Worklist & Studies")]
    S_VNA[("Orthanc VNA + WADO")]
    D_Reports[("DB: Diagnostic Reports")]
    D_Sharing[("DB: Token Links")]

    %% Connections
    Rad -->|Filter Criteria| PR1
    PR1 <--> D_WL
    PR1 -->|Patient Query Results| Rad

    Rad -->|Select Patient Study| PR2
    PR2 <-->|Fetch Frames (DICOMweb)| S_VNA
    S_VNA -.->|Rendered Images| Rad

    Rad -->|Enter Text, Assign Priority| PR3
    PR3 <--> D_Reports
    PR3 -.->|Lock Status| D_WL

    Rad -->|Generate Temporary Link| PR4
    PR4 --> D_Sharing
    PR4 -->|Secure URL| Rad
```

### 5.8 DFD Level 2 ( External User / Guest Workflows )
This outlines the restricted actions available to external users (like referring physicians or patients using a share token). 

```mermaid
flowchart TD
    %% External Node
    Ext([External Guest User])
    
    %% Guest Processes
    PE1((5.8.1 Authenticate Temporary Token))
    PE2((5.8.2 View Anonymized Image Viewer))
    PE3((5.8.3 Download Final PDF Report))

    %% Constraints/Data
    D_Tokens[(DB: Temporary Tokens)]
    S_Proxy[[Reverse Proxy & Viewer App]]
    D_Report[(DB: Signed Reports)]

    %% Connections
    Ext -->|Click Shared URL| PE1
    PE1 <-->|Verify Expiry/Password| D_Tokens
    PE1 -->|Auth Pass / Auth Fail| Ext
    
    Ext -->|Access Viewer| PE2
    PE2 <-->|Restricted Frame Fetch| S_Proxy
    S_Proxy -.->|Pixels/Metadata| Ext

    Ext -->|Request PDF| PE3
    PE3 <-->|Query if Signed| D_Report
    D_Report -.->|Export File| Ext
```

---

## 6. ENTITY RELATIONSHIP DIAGRAM (ERD)

The Entity Relationship (ER) Diagram shows the underlying database schemas, relations, constraints, and foreign key dependencies modeled in the PostgreSQL database. This allows understanding of data persistence.

```mermaid
erDiagram
    TENANTS {
        int id PK
        string name
        datetime created_at
    }

    SITES {
        int id PK
        int tenant_id FK
        string name
        text location
    }

    STUDIES_METADATA {
        int id PK
        string orthanc_id
        string study_uid
        string patient_name
        string patient_id
        date study_date
        string modality
        text description
        int site_id FK
        text thumbnail_url
        int num_series
        int num_instances
        datetime ingested_at
    }

    SERIES_METADATA {
        int id PK
        int study_id FK
        string orthanc_id
        string series_uid
        int series_number
        text series_description
        int num_instances
    }

    WORKLIST_ITEMS {
        int id PK
        int study_id FK
        string status
        string priority
        string assigned_to
        datetime created_at
        datetime updated_at
        datetime due_date
        int site_id FK
    }

    WORKLIST_COMMENTS {
        int id PK
        int worklist_id FK
        string user_id
        text comment
        datetime created_at
    }

    REPORTS {
        int id PK
        int study_id FK
        int worklist_id FK
        string author_id
        string status
        text content
        text pdf_url
        string signing_type
        text signature_data
        datetime created_at
        datetime updated_at
    }

    SHARE_LINKS {
        int id PK
        int study_id FK
        string token
        string created_by
        datetime expires_at
        int access_count
        boolean revoked
        string username
        string password
    }

    AUDIT_LOG {
        bigint id PK
        string user_id
        string user_email
        string action
        string resource_type
        string resource_id
        string ip_address
        datetime timestamp
        json details
    }

    INTEGRATION_CONFIGS {
        int id PK
        string name
        string description
        boolean enabled
        string target_url
        string secret_key
        json config_data
        datetime last_sync_at
        datetime created_at
        datetime updated_at
    }

    INTEGRATION_LOGS {
        int id PK
        int integration_config_id FK
        string event_type
        string status
        json request_data
        json response_data
        text error_message
        datetime executed_at
    }

    %% Relationships
    TENANTS ||--o{ SITES : "has"
    SITES ||--o{ STUDIES_METADATA : "hosts"
    SITES ||--o{ WORKLIST_ITEMS : "filters"
    
    STUDIES_METADATA ||--o{ SERIES_METADATA : "contains"
    STUDIES_METADATA ||--o{ WORKLIST_ITEMS : "tracked_via"
    STUDIES_METADATA ||--o{ REPORTS : "has"
    STUDIES_METADATA ||--o{ SHARE_LINKS : "shared_via"
    
    WORKLIST_ITEMS ||--o{ WORKLIST_COMMENTS : "has_logs"
    WORKLIST_ITEMS ||--o{ REPORTS : "documented_by"
    
    INTEGRATION_CONFIGS ||--o{ INTEGRATION_LOGS : "generates"
```

---

## 7. SYSTEM ARCHITECTURE & INTEGRATION (LAYER PATTERN)

The PACS design implements a multi-tier architectural approach.

### 7.1 Presentation Layer (Frontend)
- Built with React, utilizing Vite for fast bundling.
- Components include customizable grids, data tables for worklists, graphical charting for DICOM counts.
- Native integration with **OHIF Viewer** inside an IFRAME or routed path that connects seamlessly via DICOMweb to the Orthanc backing server.
- Uses `app-config.js` and `default-app-config.js` to define dynamic proxy paths connecting to standard Orthanc and backend APIs. 

### 7.2 Application Logic Layer (Backend)
- Hosted in a lightweight Python environment using **FastAPI**.
- Exposes RESTful APIs adhering to the open API standard.
- Secures routes against Authentik introspection tokens and OAuth 2 JWT flows.
- Handles background tasks (e.g., automated DICOM parsing via `orthanc-webhook` endpoints), syncing metadata into `postgres`.
- Implements robust logging mechanism. The `audit_log.py` intercepts route accesses to dump detailed actions (e.g., `REPORT_SIGNED`, `IMAGE_VIEWED`) to maintain strict compliance.

### 7.3 Data & Storage Services
- **Database**: PostgreSQL storing strictly normalized metadata mappings as seen in the ER schema. It performs foreign key cascading logic for multi-tenancy rules and site-specific associations.
- **DICOM VNA**: Orthanc acts as the VNA (Vendor Neutral Archive), exposing DIMSE protocols (`C-ECHO`, `C-STORE`, etc.) on port 4242 and RESTful DICOMweb routing on port 8042.
- **Block Storage**: Scalable MinIO cluster mapping Orthanc’s internal directories (or using Orthanc object storage plugins).

### 7.4 Compliance & Monitoring
- Webhook sub-system continuously evaluates config variables from the `integration_configs` table.
- Broadcasts real-time events triggered by DICOM arrivals or Report finalizations to external healthcare systems (e.g., HIS/RIS).

---

## 8. DEPLOYMENT STRUCTURE & INFRASTRUCTURE

Deployment relies strictly on Docker and Docker Compose for predictable environment replication.
- `docker-compose.yml` mounts internal bridge networks (`pacs-network`).
- Edge ingress routing via **Nginx** or Traefik proxies requests seamlessly separating `/api` (to FastAPI), `/viewer` (to OHIF), and `/dicom-web` (to Orthanc directly).
- Database redundancy configurations utilize standard volume mounts.

---

## 9. DETAILED COMPONENT DESIGN

To attain robust modularity, the PACS solution is divided into highly specialized components that handle dedicated responsibilities.

### 9.1 Frontend Dashboard Application
The frontend application, built in React and bundled with Vite, is a single-page application (SPA). Its primary responsibility is exposing a graphical interface to the radiologist and administrator.
- **State Management**: Uses Redux Toolkit or React Context to maintain global application states, such as the `current_user`, `selected_study`, and `system_preferences`.
- **Component Library**: Material UI (MUI) combined with Tailwind CSS for modular components like data-grids (for the worklist), modals (for sharing/exporting), and notification snackbars.
- **OHIF Viewer Integration**: The core image viewer is embedded. The frontend seamlessly passes contextual Access Tokens via headers or URL parameters to secure the DicomWeb instances. 

### 9.2 Backend Orchestrator (FastAPI)
The backend service acts as the broker between the frontend interactions and database/DICOM backend.
- **RESTful Endpoints**: Generates dynamic Swagger (OpenAPI 3.0) representations of all endpoints for simple tracking.
- **Middleware Layers**:
   - `CORS Middleware`: Prevents unauthorized domain access.
   - `Auth Middleware`: Intercepts `Authorization: Bearer <token>` and validates the JWT against Authentik's well-known JWKS endpoints.
   - `Audit Middleware`: Automatically logs who requested what data (HIPAA requirement) before hitting the router logic.
- **Dependency Injection**: Passes active Database connection sessions and User context to controllers smoothly.

### 9.3 Orthanc Vendor Neutral Archive (VNA)
Orthanc is configured to accept massive ingestion of standard DICOM images through the DIMSE protocol.
- **Lua Scripts**: Custom Orthanc Lua scripts run synchronously on new instance reception (`OnStoredInstance`), auto-routing metadata down to the FastAPI ingestion webhook for database synchronization.
- **PostgreSQL Plugin**: Orthanc is bound to the same PostgreSQL backbone (different schema) to negate the reliance on standard SQLite for heavy multi-tenant indexing.

### 9.4 Authentik System (IAM)
Identity and Access Management relies entirely on Authentik.
- **Protocols**: Exposes OAuth2 and OpenID Connect (OIDC).
- **Federation**: Can be federated into active directory or hospital LDAP domains.
- **RBAC Roles**: 
    - `radiologist`: Can view and report on studies.
    - `admin`: Can modify webhooks, change site allocations, modify tenant records, and manage users.
    - `reviewer`: Read-only access to worklist.

---

## 10. API SPECIFICATIONS

A critical subset of the APIs built in the FastAPI orchestration layer:

### 10.1 Authentication & User Space
- `POST /api/v1/auth/login`
  - Captures credentials, relays to Authentik, returns Access + Refresh token.
- `GET /api/v1/users/me`
  - Returns decoded JWT context containing name, email, Roles, and assigned Site keys.

### 10.2 Workflow & Study Management
- `GET /api/v1/studies`
  - **Query Params**: `patientName`, `studyDateStart`, `modality`, `status`, `limit`, `offset`.
  - **Returns**: Paginated list of `STUDIES_METADATA` joined with `WORKLIST_ITEMS`.
- `POST /api/v1/studies/{study_id}/priority`
  - Body: `{"priority": "URGENT"}`
  - Updates worklist state.
  
### 10.3 Reporting API
- `POST /api/v1/reports`
  - Body payload includes `study_id` and raw Markdown or HTML diagnostic content.
- `PUT /api/v1/reports/{id}/sign`
  - Finalizes report state. Converts HTML to a stamped PDF. Generates audit record.

### 10.4 Integration API (Webhooks)
- `POST /api/v1/integrations`
  - Registers a new third-party system expecting notifications.
- `GET /api/v1/integrations/{id}/logs`
  - Retrieves real-time delivery logs of payloads sent to partner endpoints.

---

## 11. DATA DICTIONARY

Every system that manages medical parameters requires strict definitions for data persistence. This Data Dictionary explicitly details the properties seen in the ER diagram.

### Table: STUDIES_METADATA
| Field Name | Data Type | Constraint | Description |
|---|---|---|---|
| `id` | Integer | Primary Key | Auto-incrementing relational ID. |
| `orthanc_id` | String(64) | Unique, Not Null | The normalized hash identifier from Orthanc. |
| `study_uid` | String(128) | Unique, Not Null | Standard DICOM Study Instance UID (0020,000D). |
| `patient_name` | String(255) | | Parsed PatientName (0010,0010). |
| `patient_id` | String(128) | Indexed | Standard PatientID (0010,0020). |
| `modality` | String(16) | | Modality list (e.g., CT, MR, CR). |
| `site_id` | Integer | Foreign Key | The localized physical hospital/site the study belongs to. |

### Table: WORKLIST_ITEMS
| Field Name | Data Type | Constraint | Description |
|---|---|---|---|
| `id` | Integer | Primary Key | Worklist entry ID. |
| `study_id` | Integer | Foreign Key | Link to the relevant Study. |
| `status` | Enum | Not Null | `UNREAD`, `IN_PROGRESS`, `DICTATED`, `SIGNED`. |
| `assigned_to`| String(128)| | Practitioner standard identifier assigned to this report. |

### Table: AUDIT_LOG
| Field Name | Data Type | Constraint | Description |
|---|---|---|---|
| `id` | BigInt | Primary Key | Massively scalable auto-increment sequence. |
| `user_id` | String | Not Null | The Identity of the caller. |
| `action` | String | Not Null | Action mnemonic (e.g., `READ_STUDY`, `EXPORT_DICOM`, `LOGIN_FAIL`). |
| `timestamp`| DateTime | Default NOW()| UTC Timestamp of occurrence. |
| `ip_address`| String | | Originating IP Address for security auditing. |

---

## 12. SECURITY AND COMPLIANCE ARCHITECTURE

Operating with Patient Health Information (PHI) places the PACS system under strict regulatory requirements (e.g., HIPAA in the USA, GDPR in Europe).

1. **Data In Transit**: 
   - All external transmission across the WAN/LAN happens exclusively over **TLS 1.2+ (HTTPS)**.
   - DICOM pushes are heavily advised to occur through a DICOM-TLS tunnel or site-to-site VPN.
2. **Data At Rest**: 
   - The primary storage engine (MinIO/Block Storage) uses AES-256 transparent encryption on the volume mount level before it reaches the disk.
3. **Role-Based Access Control (RBAC)**:
   - Users default to zero-trust logic. 
   - A user assigned to `Site-A` will never retrieve metadata or image frames for a patient handled by `Site-B`, managed by PostgreSQL Row-Level Security contexts.
4. **Non-Repudiation**:
   - Report Signatures generate hashed checksum footprints preventing diagnostic manipulations post-signing.
   - All CRUD actions to core entities trigger triggers inserting un-editable records into the `AUDIT_LOG`.

---

## 13. HARDWARE AND SOFTWARE SPECIFICATIONS

### 13.1 Hardware Recommendations (Enterprise Tier / Scaled Deployment)
- **Application Servers (FastAPI/Frontend)**: Minimum 4 vCPUs, 8GB RAM.
- **VNA / Database Server**: Minimum 16 vCPUs, 64GB RAM (essential for heavy DICOM query indexing).
- **Storage Subsystem**: Dedicated SAN or S3-compatible scale-out NAS. Expected 8-10 TB baseline per mid-sized facility, tiered to cold storage over time.

### 13.2 Software Dependencies
- **OS**: Ubuntu 22.04 LTS Minimum
- **Container Runtime**: Docker Server 24.x + Docker Compose v2.
- **Relational DB**: PostgreSQL 15.x
- **DICOM Router**: Orthanc 1.12.x
- **Object Storage**: MinIO RELEASE.2023+
- **Proxy**: Nginx 1.24+ or Traefik 3.0+

---

## 14. DETAILED WORKFLOW SEQUENCES

Sequence Diagrams are essential detailing exactly how the components behave synchronously.

### 14.1 Standard Image Ingestion Sequence
This diagram details the flow when a modality pushes an image.

```mermaid
sequenceDiagram
    autonumber
    actor Modality as Scanner/Modality
    participant VNA as Orthanc VNA
    participant Webhook as PACS Webhook Listener
    participant DB as System Database
    
    Modality->>VNA: C-STORE Request (Push Instances)
    VNA-->>Modality: C-STORE Response (Ack)
    Note over VNA: Internal Lua Script executing OnStoredInstance
    VNA->>Webhook: POST /internal/sync (Sends Study/Series UIDs)
    Webhook->>VNA: GET /studies/{id} (Ask for deeper metadata)
    VNA-->>Webhook: Returns patient demographic JSON
    Webhook->>DB: UPSERT STUDIES_METADATA (Insert or Update Record)
    Webhook->>DB: INSERT WORKLIST_ITEMS (Mark as UNREAD)
    Webhook-->>VNA: 200 OK Sync successful
```

### 14.2 Rendering Study in OHIF Viewer
This diagram showcases how the frontend authenticates to view images.

```mermaid
sequenceDiagram
    autonumber
    actor User as Radiologist Profile
    participant FE as React Dashboard
    participant BE as FastAPI Backend
    participant Viewer as OHIF Container
    participant Auth as Authentik IAM
    
    User->>FE: Clicks "View Scope"
    FE->>BE: GET /api/viewer-token (Requires Active JWT)
    BE->>Auth: Validate Token Introspection
    Auth-->>BE: Status OK
    BE-->>FE: Return ephemeral viewer access grant
    FE->>Viewer: Initialize App via IFRAME (w/ Grant + StudyUID)
    Viewer->>BE: DICOMweb Proxy Request (WADO-RS)
    BE->>VNA: Retrieve raw DICOM instances/frames
    VNA-->>Viewer: Return multipart/related streams
    Viewer-->>User: Displays Radiological Images smoothly
```

---

## 15. PERFORMANCE METRICS & SCALABILITY

A large institutional PACS implementation must sustain huge volumes of concurrent traffic without latency impacting clinical diagnoses.

1. **Horizontal Scaling**: 
   - The FastAPI backend nodes can be replicated infinitely behind a Load Balancer (e.g., HAProxy / AWS ALB). They are entirely stateless.
   - The OHIF frontend is delivered as static assets bundled onto a CDN (Content Delivery Network).
2. **Database Performance Indexing**:
   - Core search columns (`patient_name`, `patient_id`, `study_uid`, `accession_number`) utilize standard B-Tree indexing.
   - Trigram (pg_trgm) indexing is used on description and patient name fields to accelerate partial text "fuzzy" matches for searching.
3. **Caching**:
   - Redis operates side-by-side caching high-frequency queries (such as routing configurations, static modality tables, and active User RBAC maps) minimizing continuous DB strain.
4. **VNA Throttling**:
   - Orthanc is specifically optimized with PostgreSQL rather than SQLite enabling parallel connections natively. Heavy multi-framed MR/CT slice extractions will not lock out new C-STORE ingestions. 

---

## 16. DISASTER RECOVERY & BACKUP PLAN (BCP)

The Business Continuity Plan relies heavily on cloud-native methodologies.

### 16.1 RTO (Recovery Time Objective) and RPO (Recovery Point Objective)
- The architecture guarantees an RPO of **5 minutes** (using Continuous WAL archiving in PostgreSQL) and an RTO of **15 minutes** (through infrastructure-as-code re-deployment tools).

### 16.2 Backup Methodology
- **PostgreSQL Databases**: Utilizes `pgBackRest` or native barman tools pushing daily differential dumps, and weekly full logical dumps immediately to remote cold storage.
- **MinIO Buckets / Storage Object**: Data replication hooks are set on the object-level triggering continuous mirroring to remote buckets natively inside MinIO’s bucket-events architecture.
- **Stateless Core**: Since the `FastAPI`, `React`, `Authentik`, and `Orthanc` containers contain absolutely no persistent state locally (all states pushed to the DB/MinIO), server failure simply means spinning the containers up on new nodes. 

---

## 17. CONCLUSION

This comprehensive 25-page equivalent system design documentation captures the structured approach taken for modularizing the PACS solution. By breaking down top-level use cases into refined Data Flow Diagrams (DFD Level 1 & 2), establishing logical boundaries through the Entity-Relationship (ER) model, elaborating on APIs, dictionary structures, and defining hard sequence constraints, the overall architecture demonstrates explicit engineering mastery.

The combination of DICOM standard compliance over Orthanc, scalable S3 compatible storage, advanced structured diagnostic tracking via stateless APIs, and an intuitive user experience establishes a resilient foundation for the most demanding multi-site radiology departments.
