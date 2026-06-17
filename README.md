# Salesforce Org Knowledge Extractor & Dependency Analyzer

An enterprise-grade metadata extraction, dependency mapping, and process flow analysis suite for Salesforce Orgs. This tool connects to Salesforce via REST, Tooling, and Metadata APIs to compile a 7-layer snapshot of your org, construct a unified dependency graph, and map chronological business processes and data gates.

---

## 🌟 Key Features

### 1. 7-Layer Metadata Extraction
The tool extracts comprehensive metadata across seven key layers of a Salesforce Org:
*   **Data Model:** Standard and custom SObjects, fields, field types, picklists, validation rules, and relationships (Lookup/Master-Detail).
*   **Code Layer:** Apex Classes, Apex Triggers, test classes, SOQL query parser (to detect queried objects/fields), and HTTP callout detection.
*   **Automation Layer:** Flows, Workflows, Field Updates, Approval Processes, Scheduled Jobs, and Batch Apex Runs.
*   **Security Model:** Profiles, Permission Sets, Sharing Rules, Org-Wide Defaults, and Profile-to-Layout Assignments.
*   **UI Layer:** Lightning Web Components (LWC), Aura Components, Lightning Pages (FlexiPages), Custom Tabs, and Apex controller imports in JS.
*   **Integration Layer:** Named Credentials, Remote Site Settings, and Connected Apps.
*   **Business Processes:** Lead/Case/Opportunity business processes, stage picklist configurations, and record types.

### 2. Multi-Cloud & Off-Platform Connectors
In addition to core Salesforce metadata, the system supports interactive or configuration-driven metadata extraction from:
*   **Marketing Cloud:** Client credentials, subscriber lists, and journeys.
*   **Tableau:** Site names, workbooks, and datasources.
*   **MuleSoft:** Anypoint platform APIs and deployment statuses.

### 3. Deep Dependency Graph
The **Salesforce Dependency Graph** (`dependency_analyzer.py`) processes the metadata snapshot to create a unified relation graph (`dependency_graph.json`) representing:
*   `CONTAINS` relationships (Objects containing Fields).
*   `LOOKUP_TO` / `MASTER_DETAIL_TO` database relations.
*   `CALLS_CLASS` / `CALLS_APEX` / `TRIGGERS_ON` execution dependencies.
*   `DISPLAYS_FIELD` and `ASSIGNED_LAYOUT` UI/Security configurations.
*   `QUERIES_OBJECT` and `QUERIES_FIELD` SOQL dependencies.

### 4. Process Flow & Lifecycle Analysis
The **Process Flow Analyzer** (`process_flow_analyzer.py`) traces state mutations across the system:
*   **Chronological Ordering:** Sequences lifecycle stages (e.g., Opportunity StageName, Lead Status) based on default probabilities and terminal flags (Won/Lost/Closed).
*   **Validation Rules as Gates:** Analyzes validation formulas to identify which fields must be populated to enter/exit a given stage.
*   **Integration Stage Mapping:** Maps Apex HTTP callouts to the specific state transitions that trigger them.
*   **Multi-Hop Chains:** Stitches together cross-object automations (e.g., Flow on Object A inserts Object B, which triggers Trigger C on Object B).

---

## 📁 Project Structure

```text
Sf_org_knowledge_extractor/
├── certs/                      # SSL/JWT certificates (e.g., server.key)
├── metadata_snapshots/         # Stored snapshots partitioned by Salesforce subdomain and timestamp
├── src/
│   ├── auth/                   # Authentication clients (Password, JWT, OAuth)
│   │   ├── jwt_auth.py
│   │   ├── password_auth.py
│   │   └── salesforce_client.py
│   ├── graph/                  # Graph analysis scripts
│   │   ├── dependency_analyzer.py
│   │   └── process_flow_analyzer.py
│   ├── metadata/               # Extractors for individual metadata layers
│   │   ├── apex_extractor.py
│   │   ├── automation_run_extractor.py
│   │   ├── business_process_extractor.py
│   │   ├── flow_extractor.py
│   │   ├── integration_extractor.py
│   │   ├── marketing_cloud_extractor.py
│   │   ├── metadata_api_retriever.py
│   │   ├── mulesoft_extractor.py
│   │   ├── object_extractor.py
│   │   ├── process_flow_extractor.py
│   │   ├── security_extractor.py
│   │   ├── tableau_extractor.py
│   │   ├── trigger_extractor.py
│   │   ├── ui_extractor.py
│   │   └── validation_rule_extractor.py
│   ├── snapshot/               # Snapshot folder managers
│   │   └── snapshot_manager.py
│   ├── utils/                  # Helper utilities (JSON writers, XML readers)
│   │   └── file_utils.py
│   └── config.py               # Shared extraction configuration loader
├── .env                        # Credentials and feature toggle flags (gitignored)
├── main.py                     # Root orchestrator script
├── requirements.txt            # Python dependencies
└── README.md                   # Project documentation
```

---

## 🚀 Getting Started

### Prerequisites
*   Python 3.8 or higher.
*   A Salesforce developer, sandbox, or production org.

### Installation
1.  Clone or navigate into your project directory:
    ```bash
    cd d:\Sf_org_knowledge_extractor
    ```
2.  Install the required Python dependencies:
    ```bash
    pip install -r requirements.txt
    ```

### Configuration
Create a `.env` file in the root directory. Copy and configure the following parameters depending on your chosen `AUTH_METHOD`:

```ini
# --- Authentication Mode ---
AUTH_METHOD=JWT  # Options: PASSWORD, JWT

# --- Username and Token for Password Auth ---
SF_USERNAME=your-salesforce-username@example.com
SF_PASSWORD=your-salesforce-password
SF_SECURITY_TOKEN=your-security-token
SF_DOMAIN=login  # Use 'test' for Sandboxes

# --- Connected App Details for JWT Auth ---
SF_CLIENT_ID=your-connected-app-consumer-key
SF_CLIENT_SECRET=your-connected-app-client-secret
SF_LOGIN_URL=https://login.salesforce.com  # Use https://test.salesforce.com for Sandboxes
SF_PRIVATE_KEY=certs/server.key
```

If utilizing JWT authentication, ensure you place your private key `server.key` under the `certs/` folder.

---

## 🛠️ Usage

### Step 1: Run Metadata Extraction
Execute the central orchestrator to run all extractors. This script establishes a session, initializes a timestamped folder, exports REST/Tooling data in parallel, starts a Salesforce Metadata API asynchronous ZIP retrieval, and polls/downloads the final ZIP file:

```bash
python main.py
```

Extraction outputs are stored in `metadata_snapshots/{subdomain}/{subdomain}-YYYY-MM-DD_HH-MM-SS/`.

### Step 2: Build the Dependency Graph
Generate a unified dependency graph linking all your components together:

```bash
python -m src.graph.dependency_analyzer
```
This will compile and save `dependency_graph.json` under your target snapshot folder.

### Step 3: Analyze Processes and Lifecycle Gates
Perform process-logic mapping to build chronological stage lifecycles, identify validationgates, and map integrations:

```bash
python -m src.graph.process_flow_analyzer
```
This produces `state_mutations.json`, `ordered_lifecycles.json`, `stage_gates.json`, and `process_chains.json` inside the `process_logic/` subdirectory of your snapshot.

---

## 📊 Outputs & Insights

All analyzed graphs are generated in JSON format for easy ingestion by front-ends, LLM contextualizers, or graphing tools:
*   **`dependency_graph.json`**: An adjacency list of nodes (Classes, Objects, Fields, Profiles) and edges (`CALLS_CLASS`, `QUERIES_FIELD`, etc.).
*   **`ordered_lifecycles.json`**: Stages sorted chronologically from open pipeline to terminal closed statuses.
*   **`stage_gates.json`**: Active validation rules mapping which fields act as entry/exit gates for stages.
*   **`process_chains.json`**: Structured paths detailing the entry/exit points of critical records.
