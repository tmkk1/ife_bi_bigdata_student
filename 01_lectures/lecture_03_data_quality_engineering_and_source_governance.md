# Lecture 03: Data Quality Engineering & Source-System Governance

**Course:** Business Intelligence and Big Data Analysis (`01 31 0367 00`)  
**Scope:** Self-contained study notes aligned with Lecture #3 slides (focused on core principles and governance; no lab or external case studies, no code snippets).

---

## 1. Why Data Quality Is an Engineering Discipline

Data pipelines work just like a physical factory. On a factory floor, raw materials pass through machines and strict quality checks before reaching customers. In a data platform, raw records pass through ingestion, modeling, and automated **data quality gates** before reaching executives. **A defect in data is just as dangerous as a physical crack in a car brake disc.**

Bad data usually comes from **three common system failures**:
1. **Missing Metadata & Broken Contracts:** One system sends measurements without clear unit rules (e.g., imperial units while the receiving system expects metric units), causing major calculation errors. *Numbers without strict metadata and clear contracts are dangerous.*
2. **Wrong Pipeline File Formats:** Using outdated spreadsheet formats with fixed row limits in automated pipelines can cause **silent row truncation**, dropping thousands of valid records with no warning.
3. **Human & Bonus-Driven Process Errors:** When bonuses or poor workflows discourage honest logging (e.g., operators skipping scrap entry to protect a shift bonus), digital stock records no longer match physical warehouse shelves ("ghost inventory"), leading to stockouts, stopped lines, and customer fines.

---

## 2. The 1-10-100 Rule: The Growing Cost of Bad Data

The **1-10-100 Rule** shows that fixing a data mistake gets much more expensive the later you catch it:

| Stage | Relative Cost | Where It Happens | What Happens |
| :--- | :---: | :--- | :--- |
| **1. Prevent at Source** | **`$1`** | Source Systems (ERP, MES, PLC, UI) | Bad input is blocked immediately when an operator or sensor creates the record. |
| **2. Patch in Warehouse** | **`$10`** | Cleaning Layer (Silver) | Data engineers write and maintain cleaning scripts to fix and guess missing values after the fact. |
| **3. Boardroom Failure** | **`$100`** | BI / Executive Layer (Gold & Dashboards) | Bad reports cause wrong investments, stockouts, or customer penalties. |

> **Core Economic Lesson:** Preventing bad data at the source costs a tiny fraction of cleaning it later—and almost nothing compared to the damage of bad executive decisions.

---

## 3. The DAMA-DMBOK 6 Dimensions of Data Quality

The **DAMA-DMBOK** standard measures Data Quality using **six clear dimensions**:

| # | Dimension | Simple Question | Definition | Example |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Completeness** | *Are required values present?* | Percentage of non-null values in mandatory fields. | `unit_price` is missing (`NULL`) in 4% of sales order lines, breaking total revenue. |
| **2** | **Uniqueness** | *Does one real event equal one row?* | Absence of duplicate primary keys or duplicated events in a dataset. | A network retry sends the same 15-minute sensor batch twice, doubling reported output. |
| **3** | **Validity** | *Does it follow format, range, and code rules?* | Percentage of rows matching the right data type, allowed number range, or Reference/Master Data code list. | Discount entered as `15.0` (1500%) or `-0.05` instead of `0.15`; or machine ID typed as `"line_1"` instead of catalog code `"LINE_1"`. |
| **4** | **Accuracy** | *Does it match physical reality?* | How closely stored records reflect the real-world object, event, or measurement. | A torque sensor logs `-999.0 Nm`, or a domestic parcel shows a 145-day delivery time—valid numbers structurally, but physically impossible. |
| **5** | **Consistency** | *Do different systems agree?* | Percentage of matching facts across separate enterprise systems (e.g., ERP, MES, CMMS, SCADA). | Maintenance logs say Press 1 was broken down from 14:00 to 16:00, while sensor logs show Press 1 produced 450 good parts during those exact two hours. |
| **6** | **Timeliness** | *Does it arrive in time for decisions?* | Time delay (latency) between a real-world event and when the data is ready in the BI system. | A Tuesday morning breakdown is written on paper and typed into the system on Friday (~79 hours late): accurate by Friday, but useless for Wednesday's review meeting. |

### Two Crucial Engineering Distinctions
1. **`NULL ≠ 0.0` (Missing Is Not Zero):** A reading of **`0.0 kWh`** means a furnace was turned off on purpose. A **`NULL`** value means the meter lost connection and the real number is *unknown*. Replacing `NULL` with `0.0` creates false zeros.
2. **Validity ≠ Accuracy:** Data can be **100% valid** (right data type, non-null, unique) and still be **0% accurate** (e.g., `-999.0 Nm` is a valid decimal number, yet physically impossible). Checking formats alone never guarantees truth.

---

## 4. Why "Just Fixing It in the Warehouse" Fails

Teams are often tempted to say: *"Let's just clean the dirty ERP/MES data in the Silver layer."* This creates an **illusion of data quality**—executive charts look clean, while the operational systems running the company stay broken.

### Three Reasons Warehouse Patching Is Not Enough
1. **Operational Blindness:** Fixing BI charts does not fix the live ERP, WMS, or MES—workers still make daily decisions on bad source records.
2. **Lost Ground Truth:** Cleaning scripts cannot guess real missing facts (such as which part actually failed during a breakdown).
3. **Zero Accountability:** Silent IT fixes hide mistakes from source teams, so nobody improves the broken business process.

> **Golden Rule:** *Use the Data Warehouse to measure and expose defects, help Data Stewards fix them at the source, and keep Silver-layer cleaning as your last line of defense.*

### Three Ways to Fix Data at the Source
1. **Digital Poka-Yoke (Error-Proof UI Design):** Stop bad input before it is saved:
   * **Remove free-text fields:** Use mandatory drop-down menus linked directly to Master/Reference Data lists.
   * **Add hard range locks:** Block physically impossible inputs right away (e.g., negative prices or impossible discounts).
   * **Use proper IT applications:** Replace fragile shared spreadsheets with structured data-entry apps.
2. **Shopfloor Automation:** Replace paper clipboards and manual typing with **barcode scanners, RFID, and direct PLC counters**, and configure edge gateways to send clear status flags (*"sensor offline"*) instead of fake numbers.
3. **Data Contracts (Formal SLAs):** A **Data Contract** is a formal Service Level Agreement between source System Owners and Data Engineering defining three strict rules before data enters the warehouse:
   * **Exact Schemas:** Fixed column names, data types, and null rules.
   * **Business Rules:** Domain logic checks (e.g., `ship_date >= order_date`, `unit_price >= standard_cost`).
   * **Delivery Schedules:** Agreed refresh deadlines and automatic alerts if data is late.

---

## 5. Automated Quality Gates & The Quarantine Pattern

Even with source rules, bad rows still happen sometimes. Modern pipelines protect analytics using **Automated Data Quality Gates** and the **Quarantine Pattern**:

* **Never Silently Delete Bad Rows:** Quietly dropping broken rows destroys audit history and hides real problems.
* **Split Traffic Clearly:** When raw Bronze rows hit the DQ Gate:
  * **Valid rows** (e.g., 98%) move cleanly into the **Silver Layer**.
  * **Invalid rows** (e.g., 2%) go into an isolated **Quarantine Table** with clear error tags.
* **Trigger Action:** Quarantine alerts business teams so they fix the root error in the source system.

---

## 6. Finding Outliers: 3-Sigma vs. Tukey's IQR Method

Industrial sensors often produce sudden wild spikes (e.g., `25,000 kWh` when normal usage is `40–60 kWh`). Two common statistical filters behave very differently:

### 6.1 The 3-Sigma Rule (`μ ± 3σ`) & The Masking Effect
* **How It Works:** Assumes a normal bell-shaped distribution and flags values outside `mean ± 3 standard deviations` (`μ ± 3σ`, covering ~99.73% of normal data).
* **Why It Fails in Industry (Masking Effect):** Both the **mean (`μ`)** and **standard deviation (`σ`)** are heavily distorted by a single extreme spike:
  1. The mean (`μ`) shifts toward the giant glitch.
  2. Standard deviation (`σ`) swells massively.
  3. The `μ ± 3σ` limits become so wide that other real errors fall *inside* the limits and slip past undetected.

### 6.2 Tukey's IQR Boxplot Method (Robust Alternative)
* **How It Works:** Sorts the data and uses **quartiles** instead of mean and standard deviation:
  * **`Q1`** = 25th percentile; **`Median`** = 50th percentile; **`Q3`** = 75th percentile.
  * **`IQR = Q3 − Q1`** (middle 50% of values).
  * **Valid Limits:** **`[ Q1 − 1.5 × IQR ,  Q3 + 1.5 × IQR ]`**.
* **Simple Example:** If `Q1 = 40 s` and `Q3 = 60 s`, then `IQR = 20 s`. Valid limits are `[40 − 30, 60 + 30] = [10 s, 90 s]`.
* **Why IQR Beats 3-Sigma:**
  1. **Resistant to Giant Spikes:** Because `Q1` and `Q3` only look at the middle 50% of sorted values, a `25,000 kWh` glitch does not move the limits (no masking effect).
  2. **Works on Skewed Data:** Handles naturally lopsided metrics like repair times and delivery delays reliably.

---

## 7. Smart Imputation & Surgical Data Repair

> **Universal Rule:** *Never blindly fill missing values with `0` or a global column average.*

### 7.1 Match the Fix to the Data Domain

| Data Type | Correct Method | Why It Works | Example |
| :--- | :--- | :--- | :--- |
| **Continuous Physical Signals** (temperature, pressure, power) | **Time-Series Linear Interpolation** | Physical systems change smoothly over short periods (e.g., thermal inertia). | `310 K` at `14:00` and `314 K` at `14:30` → fill missing `14:15` as `312 K`. |
| **Discrete Business Fields** (product price, category) | **Master Data Lookup Join** | Commercial values do not blend smoothly between adjacent orders and must never be averaged. | Missing `unit_price` for `SKU-882` → look up `SKU-882` in the Master Product Catalog (`$49.99`). |

### 7.2 Surgical Repair: Single-Cell Nullification vs. Deleting the Whole Row
Suppose one sensor row at `14:15` has **two columns**: `120` valid produced units and a `-999.0 Nm` torque glitch.
* **Wrong Fix (Delete Whole Row):** Deletes the bad torque value, **but also erases 120 real finished products**, corrupting production totals.
* **Right Fix (Single-Cell Nullification):** Set *only* the bad `-999.0 Nm` cell to `NULL`, keep the `120` valid units untouched, and interpolate the null torque cell from neighboring times.

---

## 8. Automated Data Observability (Catching Silent Failures)

Row-level checks have one big blind spot: **if a factory line stops sending files completely, zero bad rows arrive—so row checks show "100% Pass" while data is missing!**

**Automated Data Observability** tracks **high-level pipeline health** across three checks:
1. **Freshness SLAs:** Did today's file arrive on time (e.g., by 06:00 AM)?
2. **Volume Anomalies:** Did daily row counts suddenly drop or spike (e.g., from `10,000` rows to `150` rows)?
3. **Distribution Drift:** Did statistical shares jump suddenly (e.g., missing values jumping from `5%` to `35%`)?

---

## 9. DQ Governance: Roles, PDCA Cycle & "5 Whys"

### 9.1 Three Key Roles

| Role | Typical Person | Main Job |
| :--- | :--- | :--- |
| **Data Owner** | Senior Business Leader (Plant Manager, VP) | Ultimately **accountable** for data quality; approves KPI definitions and budgets for source fixes. |
| **Data Steward** | Domain Expert (Lead Planner, Maintenance Manager) | Defines **business validation rules**, manages Master Data catalogs, and guides source error fixes. |
| **Data Engineer** | IT / Data Platform Team | Builds **automated DQ checks** and quarantine tables; publishes **DQ Exception Reports**. |

### 9.2 The Data Quality PDCA Cycle (Closed-Loop Source Fixing)
1. **PLAN (Data Steward):** Define clear business DQ rules (e.g., *"repairs over 60 minutes must include a failure code and technician"*).
2. **DO (Data Engineer):** Automate those checks daily in the warehouse and log failed rows.
3. **CHECK (BI Exception Dashboard):** Publish a **Data Quality Scorecard** and a **"To-Fix" Error List** showing exact order/ticket IDs and owners.
4. **ACT (Operational Team):** Open ERP/MES/CMMS and fix the broken records at the source so the next load is genuinely clean.

### 9.3 Permanent Process Fixes: "5 Whys"
When the same error keeps coming back, use **"5 Whys"** to find the real root cause instead of patching symptoms forever:
* *Symptom:* Maintenance tickets show wrong 18-hour repair durations.
* *Why 1?* Technicians close tickets 18 hours after finishing repairs.
* *Why 2?* They enter all tickets in bulk the next morning.
* *Why 3?* They must walk 400 meters away from the line to reach a computer.
* *Why 4?* The maintenance computer sits in an office with no tablets on the floor.
* *Permanent Fix:* Place rugged tablets right beside the production line → defect drops to 0% permanently.

---

## 10. Key Terms

* **1-10-100 Rule:** `$1` source prevention vs. `$10` Silver patching vs. `$100` boardroom failure.
* **DAMA 6 DQ Dimensions:** Completeness, Uniqueness, Validity, Accuracy, Consistency, Timeliness.
* **`NULL ≠ 0.0` & Validity ≠ Accuracy:** Missing is not zero; valid format does not guarantee real-world truth.
* **Digital Poka-Yoke & Data Contract:** Error-proof UI controls (drop-downs, range locks) and formal source SLAs (schemas, business rules, schedules).
* **Quarantine Pattern:** Isolate bad rows with error tags instead of silently deleting them.
* **3-Sigma Masking Effect vs. Tukey's IQR:** Giant spikes inflate `μ ± 3σ`, while `[Q1 − 1.5×IQR, Q3 + 1.5×IQR]` stays robust.
* **Single-Cell Nullification:** Fix only the corrupted cell so valid columns on the same row are preserved.
* **Data Observability:** Macro checks for Freshness, Volume Anomalies, and Distribution Drift.
* **Data Owner / Data Steward / Data Engineer & PDCA + 5 Whys:** Governance roles and closed-loop root-cause fixing.

---

## 11. Check Your Understanding

1. **Validity vs. Accuracy:** Every delivery record has a clean positive integer for `delivery_days` and no nulls, yet several local shipments show `180 days`. Which DAMA dimension passes and which fails?
2. **Warehouse Patching:** Why is silently cleaning bad ERP codes in the Silver layer not enough? Name the three problems it leaves behind and suggest a source-level **Digital Poka-Yoke** fix.
3. **IQR vs. 3-Sigma:** A sensor has `Q1 = 100` and `Q3 = 120`, plus one huge glitch of `50,000` and faulty readings at `180`. Find the IQR upper limit and explain why 3-Sigma can miss `180`.
4. **Imputation & Surgical Repair:** A sensor row has `250` valid units and a `-500` pressure glitch, while a sales row is missing `unit_price`. How should each error be repaired?
5. **Observability & Roles:** A gateway stops sending files completely and row checks show "0 errors." Which observability check catches this, and how do Data Engineer, Data Steward, and Data Owner work together in the PDCA cycle?
