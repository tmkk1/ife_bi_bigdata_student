# Lecture 02: Data Ingestion, Pipelines & Enterprise Architectures

**Course:** Business Intelligence and Big Data Analysis (`01 31 0367 00`)  
**Scope:** Self-contained study notes aligned with Lecture #2 slides (focused on core concepts and architecture patterns; no code syntax or vendor trivia).

---

## 1. The End-to-End Data Journey & The Front-Door Rule

Moving data from factory and office systems into executive dashboards follows six stages:
1. **Source Systems (ISA-95):** ERP, MES, WMS, SCADA, smart meters, and external APIs.
2. **Data Ingestion & Landing (Bronze):** Extracting data from sources and landing it safely into raw storage.
3. **Storage & Table Formats:** Saving data in fast, compressed columnar formats on cloud storage.
4. **Cleaning & Data Quality (Silver):** Removing duplicates, filtering outliers, fixing gaps, and standardizing formats.
5. **Modeling & Warehousing (Gold):** Organizing clean data into Star Schemas and governed KPI views.
6. **Serving & Storytelling:** Powering BI dashboards and executive reports.

> **Golden Engineering Rule:** *Ingestion is the front door.* If ingestion silently fails, duplicates data, or breaks timestamps, every dashboard and KPI downstream becomes wrong.

---

## 2. Four Main Ingestion Channels

Companies pull data from sources using four standard channels:

| Channel | How It Works | Common Examples | Key Design Advantage / Risk |
| :--- | :--- | :--- | :--- |
| **1. Database Replication & Change Data Capture (CDC)** | Copies data from relational databases. **Log-based CDC** reads the database's internal change log passively instead of running heavy queries on live tables. | Core ERP, MES, and order databases. | **Non-intrusive:** captures every insert, update, and delete without slowing down live operational servers. |
| **2. File Drops & Object Storage** | Scheduled automated file exports (delimited text, spreadsheets, or columnar files) sent to file servers or cloud buckets. | Nightly supplier files, shift reports, legacy ERP exports. | Works with almost any legacy system, but breaks easily if file formatting changes. |
| **3. Web APIs & Webhooks** | Automated web requests (or event pushes) exchanging flexible key-value payloads. | Dynamic electricity tariffs, carrier tracking, SaaS tools. | Must respect **API rate limits** and handle unexpected field changes. |
| **4. Industrial IoT Streams (Publish / Subscribe)** | Lightweight shopfloor protocols pushing continuous sensor messages through message brokers. | Live PLC telemetry, vibration sensors, smart meters. | Separates fast sensors from storage so sudden data spikes do not crash the platform. |

---

## 3. Load Strategies: Full Load vs. Incremental Load

On each pipeline run, engineers choose whether to copy **everything** or **only what changed**:

| Feature | **Full Load** (*Truncate & Reload*) | **Incremental Load** (*Delta Append / Upsert*) |
| :--- | :--- | :--- |
| **How It Works** | Copies **100% of the source table** every run and replaces the target table completely. | Copies **only new or updated rows** since the last run, appending or updating them in the target table. |
| **Requirements** | None — very simple to build. | Needs a reliable **High-Water Mark** (like a trustworthy `updated_at` timestamp) or **log-based CDC**. |
| **Best Used For** | Small, slowly changing tables (machine lists, shift rosters, product catalogs). | Large, fast-growing tables (sales orders, maintenance tickets, IoT telemetry). |
| **Main Risks** | Too slow and costly for big tables; wastes network bandwidth and database load. | Can miss updates if source timestamps are wrong or clocks drift; needs deduplication and idempotency. |

---

## 4. Pipeline Operations: Backfilling Historical Data

**Backfilling** means running a data pipeline backward over a **past time window** (for example, reprocessing the last 30 days or 12 months) without breaking today's live scheduled runs.

### Three Common Reasons to Backfill
1. **Initial Launch:** A new BI dashboard needs 12 months of history on day one to show trends.
2. **Bug Fixes or Formula Changes:** A logic error is fixed and past months must be recalculated so history matches today's numbers.
3. **Source Outages & Late Data:** Recovering missing records after a multi-day network outage or late supplier feed.

### Naive Backfill vs. Governed Backfill
* **Naive Mistake:** Running one giant 1-year query at once overloads source databases, hits external **API rate limits**, and creates duplicate rows if the pipeline is not idempotent.
* **Governed Backfill:** Split the backfill into **small time chunks** (such as day by day) and use **partition overwrite** (cleanly replacing each daily/monthly folder) managed by an orchestrator.

---

## 5. Row-Based vs. Columnar Storage (Why Analytics Is Fast)

To understand why analytical platforms query millions of rows so much faster than CSV files or ERP databases, look at **how bytes sit on disk** (*mechanical sympathy*):

Suppose a table has 50 million sensor rows and 40 columns, and a query asks only for the **average temperature**:

* **Row-Based Storage (CSV, JSON, Traditional OLTP Databases):** Writes all 40 columns of Row 1 together, then all 40 columns of Row 2, and so on. To read just `Temperature`, the disk must still scan **100% of all 40 columns** and throw away 95% of what it read. However, row storage is great for **OLTP** because writing or updating one full transaction row happens in one quick step.
* **Columnar Binary Storage (Parquet / Modern OLAP):** Stores all values of Column 1 together, all values of Column 2 together, and all `Temperature` values in their own block. This gives **four major advantages**:
  1. **Projection Pushdown:** The query engine jumps straight to the requested column (`Temperature`) and skips reading the other 39 columns—cutting disk reads by 80–95%.
  2. **Predicate Pushdown (Block Skipping):** Rows are split into big horizontal blocks (**Row Groups**), and a **File Footer** at the end stores metadata statistics (minimum value, maximum value, null count) for every column in each block. The engine reads the footer first; if a query wants November data and a block only holds October dates, it skips the entire block without reading it.
  3. **Strong Compression (70–90% smaller files):** Values inside one column share the same data type and often repeat, allowing:
     * **Dictionary Encoding:** Replaces repeated text strings (like `"RUN"`, `"WARN"`) with tiny integer codes (`0`, `1`).
     * **Run-Length Encoding (RLE):** Stores long runs of identical consecutive values (like 2,000 rows of `"PRESS_01"`) as one compact pair: `("PRESS_01", 2000)`.
  4. **Embedded Schema:** Data types (integer, decimal, timestamp) are saved inside the file metadata—no risky type guessing.

### Comparing Common File Format Paradigms

| Format | Strengths | Analytical Weaknesses | Best Role |
| :--- | :--- | :--- | :--- |
| **Flat Row Text (CSV)** | Works everywhere; human-readable; easy for simple devices to export. | No schema or stats; scans 100% of bytes; uncompressed; fragile delimiters/decimals; flat only (no nested data). | Raw source file exchange (convert to columnar quickly). |
| **Semi-Structured Text (JSON)** | Naturally handles nested one-to-many data; flexible optional fields; standard for APIs and IoT. | Repeats field names in every row (large files); heavy CPU parsing; vulnerable to schema drift; slow for analytics. | Web APIs, event streams, nested logs (convert in Bronze/Silver). |
| **Columnar Binary (Parquet Paradigm)** | Projection & Predicate Pushdown; 70–90% compression; built-in strict schema. | Not human-readable without tools; **immutable** (built for write-once, read-many—slow for single-row edits); **Small File Problem** (thousands of tiny files slow down metadata scanning). | Standard analytical format for Bronze, Silver, and Gold layers. |

---

## 6. Three Core Pipeline Reliability Rules

### 6.1 Idempotency
* **Definition:** A pipeline step is **idempotent** if running it multiple times with the exact same input always produces the **exact same final result**, with zero duplicates or side effects.
* **The Anti-Pattern (Blind Append):** A network glitch causes a timeout; the scheduler automatically retries the job and blindly appends the same shift's rows a second time—doubling reported output.
* **Two Standard Fixes:**
  1. **Partition Overwrite:** Save data into time folders (e.g., per day or shift) so any retry cleanly replaces that folder instead of appending.
  2. **Upsert / Merge:** Match rows by unique business keys (like order ID or machine + timestamp) to update existing rows and insert only truly new ones.

### 6.2 Schema Drift
* **Definition:** Unexpected, unannounced changes in source column names, data types, or structure (for example, a column renamed, a number like `1500` changed to text `"1500 RPM"`, or a new field added).
* **Two Ways to Handle It:**
  1. **Strict Schema Enforcement (Fail-Fast):** Checks data against a strict contract at ingestion; stops the pipeline and sends an alert immediately so bad structure never pollutes downstream tables.
  2. **Schema Evolution / Schema-on-Read:** Lands raw flexible payloads (such as raw semi-structured records in Bronze) without halting ingestion, letting downstream steps adapt safely.

### 6.3 Data Lineage
* **Definition:** A clear map tracing every data element from its source system, through every cleaning and modeling step, all the way to final dashboard KPIs.
* **Three Practical Uses:**
  1. **Root-Cause Auditing:** When a KPI suddenly drops, trace it backward to the exact source file or sensor that caused it.
  2. **Impact Analysis:** Before changing an ERP table or column, trace forward to see which dashboards will be affected.
  3. **Compliance & Audits:** Proves where official financial, quality, or environmental numbers came from.

---

## 7. Platform Evolution, Scaling & ACID Guarantees

### 7.1 Three Generations of Analytical Platforms

| Generation | Architecture | Main Strengths | Main Weaknesses |
| :--- | :--- | :--- | :--- |
| **Gen 1: Enterprise Data Warehouse (DWH)** | Monolithic structured warehouse appliances | Fast SQL on structured data; reliable **ACID** transactions; strong modeling. | Rigid schemas; compute tied to storage; very expensive; cannot store raw IoT/unstructured files. |
| **Gen 2: The Data Lake** | Low-cost cloud object storage / distributed files | Cheap storage for *all* formats; flexible **schema-on-read**; scalable compute. | **No ACID transactions**; slow raw queries; weak governance often turned lakes into messy **"Data Swamps."** |
| **Gen 3: Cloud Data Lakehouse** | Cloud object storage + open transactional table layer | Cheap storage for all formats **plus** full **ACID** transactions and elastic, separate compute. | Needs strong governance and cloud cost tracking (**FinOps**) to avoid runaway query bills. |

### 7.2 Vertical vs. Horizontal Scaling
* **Vertical Scaling (Scale-Up):** Upgrading one single server with bigger CPU, RAM, and disks. Simple at first, but gets very expensive and hits physical hardware limits.
* **Horizontal Scaling (Scale-Out):** Linking many low-cost standard servers into a **distributed cluster**. Early clusters (the **Hadoop** generation: distributed file blocks, disk-based **MapReduce** moving computation to the data, and cluster resource management) proved fault-tolerant scale-out; modern **in-memory processing** (the Spark paradigm) cut out slow disk steps between stages, running 10×–100× faster.

### 7.3 ACID Principles (Why Lakehouses Beat Legacy Lakes)

| Letter | Principle | Plain Meaning | What It Protects Against |
| :---: | :--- | :--- | :--- |
| **A** | **Atomicity** | *"All or nothing"* | If a 100,000-row load crashes at row 99,999, **zero partial rows** are left behind. |
| **C** | **Consistency** | *"Follow the rules"* | Every committed write obeys schemas, rules, and links between tables. |
| **I** | **Isolation** | *"No interference"* | A manager refreshing a dashboard sees a clean snapshot—never half-loaded data from a running batch job. |
| **D** | **Durability** | *"Permanent save"* | Once committed, data survives power outages or server crashes. |

**Lakes vs. Lakehouses:** First-generation Data Lakes had no ACID layer, leading to **Dirty Reads** (dashboards reading half-written batch files mid-load) and **Orphan Files** (crashed jobs leaving broken files behind). **Cloud Lakehouses** solve both using **Transaction Logs** (Atomic Commits) and **Snapshot Isolation** (readers always see a complete, consistent version).

---

## 8. Orchestration & Directed Acyclic Graphs (DAGs)

An **Orchestrator** schedules and coordinates multi-step pipelines—running extractions, checking row counts, triggering Silver cleaning and Gold modeling, retrying failed tasks automatically, managing backfills, and sending failure alerts.

Orchestrators define workflows as **DAGs (Directed Acyclic Graphs)**:
* **Directed:** Tasks run forward in a clear order from start to finish.
* **Acyclic (No Loops):** No task can depend on itself or loop backward (e.g., `B → C → B` is invalid because it causes an infinite deadlock).
* **Deterministic Execution:** Each task runs only after all its upstream tasks succeed, making retries and backfills safe and predictable.

---

## 9. Time Zones & Temporal Granularity Alignment

### 9.1 Timestamps, UTC & Daylight Saving Time (DST)
1. **Standard Format (ISO-8601):** Convert raw date text into formal timestamps immediately on landing so day/month formats are never confused.
2. **Time Zone Trap:** Sensors and smart meters usually log in **UTC**, while ERP shift schedules use **Local Plant Time**. Joining them directly shifts events by 1–2 hours, blaming the wrong shift for defects.
3. **DST Trap:** In autumn, local clocks repeat one hour (duplicate timestamps); in spring, one hour disappears (missing time gaps).

> **Golden Time Rule:** *Ingest, store, and process all timestamps in **UTC**; convert to Local Plant Time **only** in the final BI dashboard.*

### 9.2 Aligning Different Time Granularities
Before joining two tables recorded at different speeds, align their time grain using one of two patterns:
* **Downsampling (Temporal Aggregation):** Roll high-frequency readings up into coarser buckets using the right math per metric (e.g., rolling thirty-two 15-minute readings into one 8-hour shift by **summing** kWh energy, while averaging or properly weighting rate metrics).
* **Event-to-Window Mapping:** Assign an irregular single event (such as a breakdown logged at `14:23:10`) into its matching shift window (`14:00–22:00`) or tariff period.

> **Warning:** Never join tables before aligning their time grain—otherwise coarse values multiply across fine rows (**Join Fan-Out**, covered in Lecture 04).

---

## 10. Key Terms

* **CDC (Change Data Capture):** Reading database transaction logs passively without overloading live operational systems.
* **Full Load vs. Incremental Load:** Replacing the whole table vs. loading only new/changed rows using a High-Water Mark or CDC.
* **Backfilling:** Reprocessing past time windows in small chunks with partition overwrite.
* **Projection Pushdown & Predicate Pushdown:** Reading only needed columns and skipping irrelevant Row Groups via footer min/max stats.
* **Dictionary Encoding & Run-Length Encoding (RLE):** Columnar compression for repeated values and consecutive identical runs.
* **Idempotency:** Repeating a run with the same input gives the exact same final state (no duplicates).
* **Schema Drift:** Unexpected upstream changes in column names, types, or structure.
* **Data Lineage:** End-to-end map of where data comes from, how it changes, and which dashboards use it.
* **ACID & Lakehouse:** Atomicity, Consistency, Isolation, Durability brought to cloud object storage via Transaction Logs and Snapshot Isolation.
* **DAG (Directed Acyclic Graph):** Loop-free directional workflow governing task order.
* **UTC Rule & Downsampling / Event-to-Window Mapping:** Storing time in UTC and aligning time grains before joining.

---

## 11. Check Your Understanding

1. **Idempotency:** An incremental append job fails halfway due to a network blip and automatically retries, doubling today's output totals. Which principle was broken, and what two fixes prevent it?
2. **Columnar Storage:** Explain in plain English how **Projection Pushdown** and **Predicate Pushdown** make columnar binary files much faster than CSV files for analytical queries.
3. **ACID & Lakehouses:** Why can a dashboard suffer a **Dirty Read** in a raw-file Data Lake, and how does a Cloud Lakehouse prevent it?
4. **DAGs & Backfilling:** Why are circular loops forbidden in a pipeline DAG? Why is running a single huge 1-year backfill query a mistake?
5. **Time Hygiene:** Why should all timestamps be stored in **UTC** inside the warehouse instead of Local Plant Time?
