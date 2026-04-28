## 5.3 Structure of the software package The Components are

* Authentication & Login component for Radiologists, Administrators, and Guest Users.
* Clinical Worklist component for Radiologists.
* DICOM Image Viewer component for Radiologists and Guest Users.
* Diagnostic Reporting & PDF Generation component for Radiologists.
* Secure Share Link Generation component for Radiologists.
* Tenant & Setup Configuration component for Administrators.
* Webhook Integration & Audit Log component for Administrators.
* Automated DICOM Ingestion component for Background Systems.

---

## 5.4 Modular decomposition of components

## 5.4.1 Admin component

### 5.4.1.1 Structure chart for Admin

```mermaid
flowchart TD
    Admin[ADMIN] --> Login[LOGIN]
    
    Login --> T1[Manage Tenants]
    Login --> T2[Manage Sites]
    Login --> T3[View Audit Logs]
    Login --> T4[Configure Webhooks]
    Login --> T5[View Integration Logs]
    Login --> T6[Manage Users & RBAC]
```

---

## 5.4.2 Radiologist component

### 5.4.2.1 Structure chart for Radiologist

```mermaid
flowchart TD
    Rad[RADIOLOGIST] --> Login[LOGIN]
    
    Login --> R1[View Filtered Worklist]
    Login --> R2[Query Study Database]
    Login --> R3[View DICOM Images Tracker]
    Login --> R4[Draft Diagnostic Reports]
    Login --> R5[Sign & Finalize Reports]
    Login --> R6[Generate Temporary Share Links]
    Login --> R7[Add Worklist Comments]
    Login --> R8[Update Workflow Status]
```

---

## 5.4.3 Guest component

### 5.4.3.1 Structure chart for Guest

```mermaid
flowchart TD
    Guest[GUEST USER] --> Auth[TOKEN AUTHENTICATION]
    
    Auth --> G1[View Anonymized Viewer]
    Auth --> G2[Download Final PDF Report]
```

---

## 5.4.4 System Services component

### 5.4.4.1 Structure chart for System Services

```mermaid
flowchart TD
    System[PACS BACKGROUND SYSTEM] --> Listener[EVENT LISTENER]
    
    Listener --> S1[Ingest C-STORE DICOM Data]
    Listener --> S2[Extract Study Metadata]
    Listener --> S3[Queue New Worklist Items]
    Listener --> S4[Dispatch Webhook Payloads]
    Listener --> S5[Record Background Audits]
```
