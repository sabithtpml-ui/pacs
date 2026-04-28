# PACS Data Flow Diagram (DFD)

This Data Flow Diagram represents the technical architecture and data movement within the Picture Archival System (PACS) as outlined in the project implementation plan.

## 1. Context Flow Diagram (Level 0)

The Context Diagram shows the system as a single process interacting with external entities (Modality, Medical Staff, and Administrator).

```mermaid
flowchart LR
    %% External Entities
    Modality[Modality / Scanner]
    User[Medical Staff / Radiologist]
    Admin[Administrator]

    %% Main System Process
    PACS((PACS System))

    %% Data Flows
    Modality -- "DICOM Images & Metadata" --> PACS
    User -- "Search Requests, Viewing Actions, Reports" --> PACS
    PACS -- "Diagnostic Images, Search Results, Web UI" --> User
    Admin -- "Configuration, Access Control Policies" --> PACS
    PACS -- "System Metrics, Audit Logs" --> Admin
```

## 2. DFD Level 1: Functional Breakdown

This level breaks down the PACS system into its core functional sub-processes and data stores.

```mermaid
flowchart TD
    %% External Entities
    Modality[Modality / Scanner]
    Client[Users / Admin]

    %% Processes
    P1((1. Authentication<br/>& Authorization))
    P2((2. DICOM Reception<br/>& Storage))
    P3((3. Web Portal API))
    P4((4. Image Viewing))
    P5((5. Background<br/>Processing))

    %% Data Stores
    D1[(D1: Authentik / IDP)]
    D2[(D2: PostgreSQL DB)]
    D3[(D3: MinIO Storage)]
    D4[(D4: Orthanc Store)]

    %% Flows
    Client -- "Login Credentials" --> P1
    P1 -- "Auth Token" --> Client
    P1 -- "Validate credentials" --> D1
    D1 -- "Auth Result" --> P1
    
    Modality -- "C-STORE (DICOM)" --> P2
    P2 -- "Store Files" --> D4
    P2 -- "Extract Metadata" --> D2
    
    Client -- "API Requests (w/ Token)" --> P3
    P3 -- "Query/Update Data" --> D2
    D2 -- "Saved Data" --> P3
    P3 -- "API Results" --> Client
    
    Client -- "View Study" --> P4
    P4 -- "WADO-RS Request" --> P2
    P2 -- "Fetch DICOM Pixels" --> D4
    D4 -- "Raw Pixels" --> P2
    P2 -- "Processed Image Stream" --> P4
    P4 -- "Diagnostic Images" --> Client
    
    P3 -- "Queue Thumbnail Task" --> P5
    P5 -- "Fetch Source Image" --> P2
    P5 -- "Save Thumbnail Image" --> D3
    P5 -- "Update Image Status" --> D2
```

## 3. Key Data Transitions

| Data Entity | Source | Destination | Protocol / Method |
| :--- | :--- | :--- | :--- |
| **DICOM Image** | Modality | Orthanc | DICOM C-STORE |
| **Study Metadata** | Orthanc | PostgreSQL | FastAPI Sync Worker |
| **Auth Token** | Authentik | Frontend | OIDC / OAuth2 |
| **Pixel Data** | Orthanc | OHIF Viewer | DICOMweb (WADO-RS) |
| **Thumbnails** | Backend Worker | MinIO | S3 API |
| **Audit Logs** | FastAPI | PostgreSQL | SQLAlchemy / SQL |

---

> [!TIP]
> This diagram reflects the multi-layered security approach where **Nginx** acts as the entry point, **Authentik** manages identity, and **FastAPI** orchestrates the business logic between **Orthanc** and the databases.
