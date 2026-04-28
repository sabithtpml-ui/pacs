# Procedural Details of Database Operations
This document details the procedural flowcharts for the key data operations in the PACS project, mapped to the database entities.

## 1. Procedural details of Administrator

### 1.1 Admin Login:
**Input:** Email_id, password
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Enter Email_id and password/]
    B --> C{Verified by IdP?}
    C -- True --> D[/Generate Session / Display Admin Dashboard/]
    C -- False --> E[/Display Invalid Error/]
    D --> F([STOP])
    E --> F
```

### 1.2 Manage Tenants:
**Input:** Tenant Name
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Input Tenant Name/]
    B --> C{Tenant Exists?}
    C -- Yes --> D[/Update Tenant Record/]
    C -- No --> E[/Insert into TENANTS DB/]
    D --> F[/Display Success/]
    E --> F
    F --> G([STOP])
```

### 1.3 Manage Sites:
**Input:** Tenant ID, Site Name, Location
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Input Site details/]
    B --> C{Tenant ID Valid?}
    C -- Yes --> D[/Insert into SITES DB/]
    C -- No --> E[/Display Error: Invalid Tenant/]
    D --> F[/Display Success/]
    E --> G([STOP])
    F --> G
```

### 1.4 View Audit Logs:
**Input:** Date Range, User ID filter
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Enter Filter Criteria/]
    B --> C[/Query AUDIT_LOG DB/]
    C --> D{Records Found?}
    D -- Yes --> E[/Display Audit Records/]
    D -- No --> F[/Display 'No Logs Found'/]
    E --> G([STOP])
    F --> G
```

### 1.5 Configure Webhook Integration:
**Input:** Target URL, Secret Key, Event triggers
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Input Integration Config/]
    B --> C{URL Valid?}
    C -- Yes --> D[/Insert into INTEGRATION_CONFIGS/]
    C -- No --> E[/Display Error/]
    D --> F[/Display Success/]
    E --> G([STOP])
    F --> G
```

### 1.6 View Integration Logs:
**Input:** Integration Config ID
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Select Config ID/]
    B --> C[/Query INTEGRATION_LOGS DB/]
    C --> D{Data exists?}
    D -- Yes --> E[/Display successful/failed payloads/]
    D -- No --> F[/Display Empty Logs/]
    E --> G([STOP])
    F --> G
```

---

## 2. Procedural details of System / Background Processes

### 2.1 Ingest DICOM Study:
**Input:** DICOM C-STORE Payload
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Receive DICOM File/]
    B --> C[/Extract StudyUID and Patient Meta/]
    C --> D{StudyUID in DB?}
    D -- Yes --> E[/Update STUDIES_METADATA/]
    D -- No --> F[/Insert into STUDIES_METADATA/]
    E --> G[/Trigger Series extraction/]
    F --> G
    G --> H([STOP])
```

### 2.2 Process Series Metadata:
**Input:** Study ID, SeriesUID
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Receive Series UID trigger/]
    B --> C{Series Exists in DB?}
    C -- Yes --> D[/Increment num_instances count in SERIES DB/]
    C -- No --> E[/Insert into SERIES DB/]
    D --> F([STOP])
    E --> F
```

### 2.3 Create Initial Worklist Item:
**Input:** Study ID
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Receive new Study ID trigger/]
    B --> C[/Insert into WORKLIST_ITEMS DB/]
    C --> D[/Set Status = UNREAD/]
    D --> E([STOP])
```

### 2.4 Trigger Webhook Payloads:
**Input:** Study Event, Integration Config rules
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Identify active Integrations for Event/]
    B --> C{Match found?}
    C -- Yes --> D[/Dispatch POST Payload/]
    C -- No --> E([STOP])
    D --> F{Response Success?}
    F -- Yes --> G[/Log SUCCESS in INTEGRATION_LOGS/]
    F -- No --> H[/Log FAIL in INTEGRATION_LOGS/]
    G --> E
    H --> E
```

---

## 3. Procedural details of Radiologist / Clinical Workflow

### 3.1 Radiologist Login:
**Input:** Email_id, password
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Enter Credentials/]
    B --> C{Verified?}
    C -- True --> D[/Fetch User Site Claims/]
    D --> E[/Display Clinical Worklist/]
    C -- False --> F[/Invalid/]
    E --> G([STOP])
    F --> G
```

### 3.2 View Filtered Worklist:
**Input:** Assigned_to flag, Status filter
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Select Filter params/]
    B --> C[/Query WORKLIST_ITEMS join STUDIES DB/]
    C --> D{Match Access Sites?}
    D -- Yes --> E[/Render Data Grid/]
    D -- No --> F[/Return Access Denied/]
    E --> G([STOP])
    F --> G
```

### 3.3 Add Worklist Comment:
**Input:** Worklist ID, Text Comment
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Type text comment/]
    B --> C[/Insert into WORKLIST_COMMENTS DB/]
    C --> D[/Refresh UI Comments Feed/]
    D --> E([STOP])
```

### 3.4 Update Study Status:
**Input:** Worklist ID, New Status (e.g., IN_PROGRESS)
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Select new Status drop-down/]
    B --> C{Status Valid?}
    C -- Yes --> D[/Update WORKLIST_ITEMS Status/]
    C -- No --> E[/Reject update/]
    D --> F([STOP])
    E --> F
```

### 3.5 Draft Diagnostic Report:
**Input:** Study ID, Markdown Text
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Type diagnostic findings/]
    B --> C{Report Exists?}
    C -- Yes --> D[/Update REPORTS DB content/]
    C -- No --> E[/Insert into REPORTS DB/]
    D --> F[/Display 'Saved Draft'/]
    E --> F
    F --> G([STOP])
```

### 3.6 Sign and Finalize Report:
**Input:** Report ID, Cryptographic Signature
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Click 'Sign Report'/]
    B --> C[/Update REPORTS DB Status to SIGNED/]
    C --> D[/Generate PDF from Content/]
    D --> E[/Update WORKLIST_ITEMS Status to SIGNED/]
    E --> F[/Log sign action into AUDIT_LOG/]
    F --> G([STOP])
```

### 3.7 Generate Share Link:
**Input:** Study ID, Expiration Date
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Input Expiration TTL/]
    B --> C[/Generate Secure Hash Token/]
    C --> D[/Insert into SHARE_LINKS DB/]
    D --> E[/Display URL to Radiologist/]
    E --> F([STOP])
```

---

## 4. Procedural details of Guest / External Access

### 4.1 Guest Login via Share Token:
**Input:** Share URL / Token
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Guest accesses URL/]
    B --> C[/Lookup Token in SHARE_LINKS DB/]
    C --> D{Token Valid & Not Expired?}
    D -- Yes --> E[/Increment access_count DB/]
    D -- No --> F[/Display Expiration Error/]
    E --> G[/Load OHIF Restricted Viewer/]
    F --> H([STOP])
    G --> H
```

### 4.2 Revoke Share Access (By Admin/Rad):
**Input:** Share Link ID
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Select Share Token to manage/]
    B --> C[/Click Revoke Access/]
    C --> D[/Update SHARE_LINKS DB Set Revoked=True/]
    D --> E[/Display Revoked Status/]
    E --> F([STOP])
```

### 4.3 Download Finalized PDF:
**Input:** Restricted Study ID context
**Procedural details:**
```mermaid
flowchart TD
    A([START]) --> B[/Guest clicks 'Download Report'/]
    B --> C[/Query REPORTS DB for Study ID/]
    C --> D{Report Status == SIGNED?}
    D -- Yes --> E[/Provide PDF File Stream/]
    D -- No --> F[/Display 'Report not final'/]
    E --> G([STOP])
    F --> G
```
