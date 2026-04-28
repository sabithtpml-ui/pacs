# DETAILED MODULE DESIGN: PACS Project

This document provides a detailed design and specification for each of the core functional modules of the Picture Archiving and Communication System (PACS). This design expands upon the high-level architecture outlined in `SYSTEM_DESIGN.md` and aligns with the database structures defined in `DATABASE_DESIGN.md`.

## 1. Authentication & Authorization Module

### 1.1 Purpose
The Auth Module ensures that only verified users (Radiologists, Administrators, Referring Physicians) can access the system. It governs role-based access control (RBAC), mapping users to authorized capabilities and defining multi-tenant (site-specific) boundaries.

### 1.2 UML / Component Diagram
```mermaid
flowchart TD
    User([User])
    Middleware([FastAPI Auth Middleware])
    IdP[[Authentik IdP (OAuth2/OIDC)]]
    AuditLog[(DB: AUDIT_LOG)]
    App[[Protected API Resources]]

    User -->|1. Supply Credentials| IdP
    IdP -->|2. Return JWT Token| User
    User -->|3. Make API Request + Token| Middleware
    Middleware <-->|4. Validate JWKS/Signature| IdP
    Middleware -->|5. Grant Authorized Access| App
    Middleware -->|6. Write HIPAA Access Log| AuditLog
```

### 1.3 Core Components
*   **Identity Provider (IdP):** Authentik (OIDC/OAuth2).
*   **Backend Middleware:** FastAPI Auth Middleware.
*   **Database Entities:** User/Group mappings (via Authentik), `AUDIT_LOG`.

### 1.4 Inputs & Outputs
*   **Inputs:** User Credentials, API Tokens, Access Requests.
*   **Outputs:** JWT Access/Refresh Tokens, Permission Grants/Denials, Audit Log Entries.

---

## 2. Image Ingestion Module

### 2.1 Purpose
This module handles the continuous, scalable reception of DICOM images pushed from various external modalities (CT, MRI, X-Ray scanners) and ensures perfectly synchronized metadata extraction for querying.

### 2.2 UML / Component Diagram
```mermaid
flowchart LR
    Modality([Clinical Modality])
    Orthanc[[Orthanc VNA]]
    MinIO[(MinIO Object Storage)]
    Webhook([FastAPI Ingestion Webhook])
    DB_Meta[(DB: STUDIES_METADATA)]

    Modality -->|1. C-STORE Request| Orthanc
    Orthanc -->|2. Write Raw Pixels| MinIO
    Orthanc -->|3. OnStoredInstance Event| Webhook
    Webhook -->|4. Parse Meta/Tags| DB_Meta
    Orthanc -->|5. C-ECHO Ack| Modality
```

### 2.3 Core Components
*   **DICOM Receiver/VNA:** Orthanc.
*   **Storage Backend:** MinIO (S3-Compatible Object Storage).
*   **Synchronization Service:** FastAPI Background Webhooks.
*   **Database Entities:** `STUDIES_METADATA`, `SERIES_METADATA`.

### 2.4 Inputs & Outputs
*   **Inputs:** Raw DICOM Streams (C-STORE).
*   **Outputs:** C-STORE Acknowledgments (C-ECHO), Extracted Patient/Study Metadata (saved via SQL), Triggered Webhooks.

---

## 3. Worklist Management Module

### 3.1 Purpose
The worklist acts as the clinical command center. It organizes incoming studies, tracks diagnostic progress, and allows radiologists to prioritize, filter, and collaborate on specific imaging studies.

### 3.2 UML / Component Diagram
```mermaid
flowchart TD
    UI([React Worklist Grid])
    API([Worklist REST API])
    DB_Items[(DB: WORKLIST_ITEMS)]
    DB_Study[(DB: STUDIES_METADATA)]
    DB_Comments[(DB: WORKLIST_COMMENTS)]

    UI -->|1. Query / Filter Parameters| API
    API <-->|2. Fetch Joined Results| DB_Items
    DB_Items -.-> DB_Study
    API -->|3. Return Paginated Data| UI
    
    UI -->|4. Change Status/Add Priority| API
    API -->|5. Update Record| DB_Items
    
    UI -->|6. Append Comment| API
    API -->|7. Insert Note| DB_Comments
```

### 3.3 Core Components
*   **Frontend UI:** React-based customized Data Grids.
*   **Backend Controllers:** Studies & Worklist API routes.
*   **Database Entities:** `WORKLIST_ITEMS`, `WORKLIST_COMMENTS`, `STUDIES_METADATA`.

### 3.4 Inputs & Outputs
*   **Inputs:** Search Parameters/Filters, Priority Flags, Status Changes, User Comments.
*   **Outputs:** Paginated Clinical Worklists, Status History, Attached Collaborative Observations.

---

## 4. Reporting Module

### 4.1 Purpose
This module handles the transcription, drafting, and cryptographically secure signing of diagnostic reports written by specialized radiologists for specific studies.

### 4.2 UML / Component Diagram
```mermaid
flowchart LR
    Radiologist([Radiologist])
    Editor[Frontend Rich Editor]
    ReportAPI[Reporting API endpoints]
    ReportsDB[(DB: REPORTS)]
    WorklistDB[(DB: WORKLIST_ITEMS)]
    PDFGen[[PDF Generation Service]]

    Radiologist -->|1. Draft Clinical Text| Editor
    Editor <-->|2. Auto-save Interval| ReportAPI
    ReportAPI <--> ReportsDB
    
    Radiologist -->|3. Finalize & Sign| ReportAPI
    ReportAPI -->|4. Lock Study to SIGNED| WorklistDB
    ReportAPI -->|5. Synthesize PDF| PDFGen
    PDFGen -->|6. Store Immutable File| ReportsDB
```

### 4.3 Core Components
*   **Frontend Editor:** Rich text or Markdown editor.
*   **Backend Report Engine:** PDF Generation utilities, Signing Services.
*   **Database Entities:** `REPORTS`, `WORKLIST_ITEMS`, `AUDIT_LOG`.

### 4.4 Inputs & Outputs
*   **Inputs:** Clinical Text/Dictation, Digital Signatures, Finalize Commands.
*   **Outputs:** Read-only PDF Documents, Locked Database Records, Finalized Status Flags.

---

## 5. Sharing & Distribution Module

### 5.1 Purpose
Provides a secure mechanism to electronically transfer or display full-fidelity DICOM imagery and PDF reports to external entities (guest doctors, patients) without providing complete system credentials.

### 5.2 UML / Component Diagram
```mermaid
flowchart TD
    Rad([Verified User])
    Guest([External Guest])
    ShareAPI[Sharing API]
    TokensDB[(DB: SHARE_LINKS)]
    Viewer[[OHIF Restricted Viewer]]

    Rad -->|1. Provide TTL + Select Study| ShareAPI
    ShareAPI -->|2. Generate Hash Token| TokensDB
    ShareAPI -->|3. Return Ephemeral URL| Rad
    
    Guest -->|4. Access Temporary URL| Viewer
    Viewer -->|5. Handshake Identity| ShareAPI
    ShareAPI <-->|6. Verify Timestamp & Token| TokensDB
    Viewer -->|7. Display Anonymized Images| Guest
```

### 5.3 Core Components
*   **Frontend Overlay:** "Share Link" creation modal.
*   **Backend Auth Middleware:** Ephemeral Token Generator.
*   **OHIF Viewer:** Guest-restricted routing instance.
*   **Database Entities:** `SHARE_LINKS`.

### 5.4 Inputs & Outputs
*   **Inputs:** Study ID, Expiration Timelines, Access Requests from generic URLs.
*   **Outputs:** Secure Unique URLs, Anonymized image viewer frames, Limited Access Tokens.

---

## 6. Integration and Webhooks Module

### 6.1 Purpose
Facilitates interoperability with other enterprise healthcare applications (such as EHR, RIS, HIS) by broadcasting system state changes in real-time.

### 6.2 UML / Component Diagram
```mermaid
flowchart LR
    PACS[Internal Trigger Event]
    Dispatcher[[Async API Dispatcher]]
    ConfigsDB[(DB: CONFIGS)]
    LogsDB[(DB: LOGS)]
    ExternalSys([External HIS / RIS])

    PACS -->|1. Study Loaded / Report Signed| Dispatcher
    Dispatcher <-->|2. Check Subscribed URLs| ConfigsDB
    Dispatcher -->|3. POST JSON/HL7 Payload| ExternalSys
    Dispatcher -->|4. Log Delivery Pass/Fail| LogsDB
```

### 6.3 Core Components
*   **Backend Dispatcher:** Async Task Queues (e.g., Celery or FastAPI BackgroundTasks).
*   **Listener/Admin Dashboard:** Webhook Configuration UI.
*   **Database Entities:** `INTEGRATION_CONFIGS`, `INTEGRATION_LOGS`.

### 6.4 Inputs & Outputs
*   **Inputs:** Target Server URLs, Secret Keys, Event Subscriptions, Application Triggers.
*   **Outputs:** Outbound HTTP JSON/HL7 Payloads, Delivery Success/Failure Logs.

---

## 7. Administrator Administration Module

### 7.1 Purpose
This module handles all foundational configuration and setup tasks typically controlled by the IT Administrator, establishing the boundaries of the PACS functionality.

### 7.2 UML / Component Diagram
```mermaid
flowchart TD
    Admin([System Admin])
    AdminUI[Admin Dashboard]
    ConfigAPI[Tenant Config API]
    TenantDB[(DB: TENANTS / SITES)]
    AuditDB[(DB: AUDIT_LOG)]

    Admin -->|1. Configure Networks / RBAC| AdminUI
    AdminUI <--> ConfigAPI
    ConfigAPI <--> TenantDB
    
    Admin -->|2. Review System Logs| AdminUI
    AdminUI <-->|3. Search/Filter Queries| AuditDB
```

### 7.3 Core Components
*   **Frontend Admin Settings:** Sites, Tenants, Roles and Options dashboard.
*   **Backend Config API:** Tenant specific endpoints.
*   **Database Entities:** `TENANTS`, `SITES`.

### 7.4 Inputs & Outputs
*   **Inputs:** Site modifications, User mapping parameters, Query Filters. 
*   **Outputs:** Refreshed Access lists, System configuration constants, System Event Traces.
