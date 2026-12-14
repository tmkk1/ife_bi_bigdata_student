# Lecture 04: Data Modeling & Kimball Star Schemas

**Course:** Business Intelligence and Big Data Analysis (`01 31 0367 00`)  
**Scope:** Self-contained study notes aligned with Lecture #4 slides (focused strictly on data modeling levels, granularity/cardinality, Kimball Star Schemas, and code-free query concepts; zero code snippets and zero lab case study references).

---

## 1. From Silver to Gold: The Medallion Progression

Cleaning data in the **Silver Layer** makes it trustworthy, but it is still **not ready** for fast executive BI:

* **Bronze Layer (Raw):** Stores raw source extracts unchanged for full audit history, even with errors or duplicates.
* **Silver Layer (Cleaned):** Applies DAMA quality checks, deduplication, timestamp fixes, and outlier quarantines. However, Silver tables still **copy the layout of source apps** (separate ERP, MES, and CMMS tables).
* **Gold Layer (Dimensional Data Warehouse):** Organizes clean data around **business processes** using a **Kimball Star Schema**, built for fast KPI calculations and easy dashboard slicing.

> **Strict Medallion Rule:** Once Gold is built, **BI dashboards must read Gold only—never reach back into Silver or Bronze.** Bypassing Gold leads to inconsistent formulas and broken joins.

---

## 2. The Three Levels of Data Modeling

Just like engineers draw blueprints before building a machine, data architects design a warehouse in **three progressive levels**:

| Level | Audience | Main Question | What It Contains |
| :--- | :--- | :--- | :--- |
| **1. Conceptual Model** | Business Leaders (COO, Plant Director) — **no IT jargon** | *"What business concepts exist, and how do they relate?"* | High-level **Business Entities (Nouns)** and **Relationships (Verbs)** only. No keys, no data types. |
| **2. Logical Model** | Business Analysts, Domain Experts, Data Architects | *"What exact business data exists, what are the keys, and how do entities connect?"* | **Business Attributes** (Data Dictionary), **Natural/Business Keys**, declared **Granularity**, and **Cardinality & Optionality**. |
| **3. Physical Model** | Data Architects, Data Engineers, BI Developers | *"How do we build the Logical model inside our Data Warehouse?"* | **Kimball Star Schema** (`Dim_*` and `Fact_*` tables), integer **Surrogate Keys**, exact data types, mandatory foreign keys, and physical tables. |

> **Conceptual Litmus Test:** If a non-technical business director cannot look at your Conceptual Model and say *"Yes, that is how our operation works,"* fix it before moving to Logical or Physical design.

---

## 3. Logical Modeling: Keys, Granularity, Cardinality & Optionality

Before building warehouse tables, the **Logical Model** locks down four key rules:

1. **Business Attributes:** Exact measurements and properties stored for each entity (e.g., units produced, downtime minutes, hourly cost).
2. **Natural / Business Keys:** The business-readable ID that uniquely names one real entity in source systems (e.g., machine code, product SKU, shift code, repair ticket ID).
3. **Granularity (Grain):** One clear sentence stating **what ONE single row represents** (e.g., *"One row = total production for one Line, one Product, one Shift, on one Date"*). Mixing two different grains in one table causes duplicate counting.
4. **Cardinality & Optionality:** Defines *how many* records on one side match the other side, and whether a link is required or optional:

| Concept | Meaning | BI Impact | Example |
| :--- | :--- | :--- | :--- |
| **One-to-Many (`1:N`)** | One parent connects to many children; each child has one parent. | **Clean & Ideal** for Star Schemas (Dimension `1` → Fact `N`). | One Production Line runs many Shifts. |
| **One-to-One (`1:1`)** | One record matches exactly one partner record. | Usually kept in one table unless separated for security. | One Employee has one Plant Badge. |
| **Many-to-Many (`M:N`)** | Many rows on Side A match many rows on Side B. | **Major BI Red Flag** — joining directly across `M:N` causes silent **metric inflation (Join Fan-Out)**! | 15-minute sensor readings joined directly to shift breakdown logs. |
| **Mandatory (`\|`)** | Every record *must* have a link (cannot be empty). | Enforced on Fact foreign keys (`NOT NULL`) in Star Schemas. | Every Shift Production row must belong to a Line. |
| **Optional (`O`)** | A record may have zero matches on the other side. | Important when counting totals (e.g., keeping shifts with 0 breakdowns). | A Production Shift may have 0 Stoppages. |

---

## 4. Anatomy of a Kimball Star Schema: Facts vs. Dimensions

In a **Kimball Star Schema**, one central **Fact Table** connects directly to surrounding **Dimension Tables** like points of a star. Every query needs at most **one clean `1:N` join** to reach business context.

### 4.1 Fact Tables vs. Dimension Tables

| Feature | **Fact Tables (`Fact_*`) — Verbs / Events** | **Dimension Tables (`Dim_*`) — Nouns / Context** |
| :--- | :--- | :--- |
| **Purpose** | Store **numeric measurements** of repeated business events (*"What happened? How much?"*). | Provide the **Who, What, Where, When, and Why** around every measurement. |
| **Shape** | **Narrow and Deep:** Few columns (5–15), millions or billions of rows (~90% of storage). | **Wide and Shallow:** Many text/descriptive columns (10–50+), relatively few rows. |
| **Keys** | Integer **Foreign Keys** (`NOT NULL`) pointing to surrounding Dimensions, forming a composite key. | One warehouse-created integer **Surrogate Primary Key** (plus natural codes). |
| **Text Labels** | **No descriptive text** (keeps analytical scans fast and compact). | **Clear, readable labels** (`"Hydraulic Press"` instead of `"HP_04"`) and flat hierarchies (`Plant → Line → Machine`). |
| **BI Role** | Aggregated with math (`SUM`, `COUNT`, `MIN`, `MAX`). | Used for **filters/slicers**, **grouping**, and chart labels. |

### Important Rule: Static Reference Numbers Belong in Dimensions!
Not every number goes in a Fact table. For example, a machine's **standard hourly operating cost (`€240/hour`)** or rated speed is a **static property of the machine**, not an event measurement:
* Store `hourly_operating_cost` in the **Machine Dimension (`Dim_Machine`)** (then multiply it by event `downtime_hours` when calculating event cost).
* Store event measurements like `rejected_units` and `downtime_minutes` in **Fact tables**.

---

## 5. Kimball's 4-Step Dimensional Design Process

Always design a Star Schema in **four strict steps**:
1. **Step 1 — Select the Business Process:** Pick **one** business process per Fact table (e.g., Shift Production, Maintenance Stoppages, or 15-Minute Telemetry).
2. **Step 2 — Declare the Grain ★ *(Most Important Step)*:** State in one sentence what **one row** represents. Most BI double-counting bugs happen when Step 2 is skipped.
3. **Step 3 — Identify the Dimensions:** List every descriptive noun (`Date`, `Shift`, `Line`, `Product`) that applies at that exact grain.
4. **Step 4 — Identify the Facts:** Choose the numeric measures generated at that grain and check each measure's **additivity rule**.

### Keeping Multiple Grains in Gold
In a Kimball warehouse, **storage is cheap and analytical clarity comes first**. It is good practice to keep **separate Fact tables at different grains** linked to the same shared Dimensions:
* **Atomic Fact Table:** Finest detail (e.g., 15-minute sensor rows) for engineering diagnostics—so BI never reaches back to Silver.
* **Aggregate Fact Table:** Pre-summarized (e.g., Date × Shift × Line × Product) for fast executive KPIs.
* **Event Fact Table:** Discrete irregular events (e.g., one row per maintenance breakdown ticket).

---

## 6. Star Schema vs. Snowflake Schema

When a Dimension has multi-level hierarchies (`Plant → Line → Machine`), you can keep them flat (**Star**) or split them into separate tables (**Snowflake**):

| Feature | **Star Schema** *(Recommended)* | **Snowflake Schema** *(Avoid Unless Needed)* |
| :--- | :--- | :--- |
| **Layout** | Hierarchy levels (`Machine`, `Line`, `Plant`) sit **flat in one single Dimension table**. | Dimension is split into chained sub-tables (`Fact → Machine → Line → Plant`). |
| **Speed** | **1-hop joins** — faster queries and simpler query plans. | **Multi-hop joins** (e.g., 3 joins just to sum scrap by Plant). |
| **Disk Space** | Columnar dictionary compression makes repeated text like `"Plant North"` nearly free. | Tiny space savings that do not matter in modern columnar engines. |
| **Ease of Use** | Simple and clear for BI analysts and dashboard slicers. | Confusing web of small lookup tables for business users. |

---

## 7. Fact Additivity & The "Average of Averages" Trap

Every numeric Fact obeys one of **three additivity rules**:

| Type | Rule | Examples |
| :--- | :--- | :--- |
| **1. Additive** | Can be **summed safely across ALL dimensions** (lines, products, and time). | Units produced, scrap units, downtime minutes, revenue, sensor reading count. |
| **2. Semi-Additive** | Can be summed across entities (e.g., across warehouses on one day), but **NEVER summed across Time** (use latest balance, average, or max over time). | Warehouse inventory level, employee headcount, cumulative cycle counter. |
| **3. Non-Additive** | **Cannot be summed anywhere—and must NEVER be naively averaged** across groups of different sizes! | Defect rate (%), OEE (%), profit margin (%), unit cost, average temperature. |

### The "Average of Averages" Trap (Why Naive `AVG()` Lies)
Suppose two shifts have very different output volumes:
* **Shift A:** `10,000` units produced, `100` rejects → Reject Rate = **`1.0%`**
* **Shift B:** `100` test units produced, `50` rejects → Reject Rate = **`50.0%`**
* **Naive Average (WRONG):** `(1.0% + 50.0%) ÷ 2 = 25.5%`
* **True Ratio-of-Sums (CORRECT):** `(100 + 50) ÷ (10,000 + 100) = 150 ÷ 10,100 ≈ 1.49%`

### Two Rules for Exact Gold Rollups
1. **Business Ratios (Ratio-of-Sums):** **Never store derived percentages/ratios** (like `oee_pct` or `scrap_rate_pct`) to be averaged later. Store the **additive raw numerator and denominator** (`rejected_units` and `produced_units`) and always compute `SUM(numerator) ÷ SUM(denominator)` dynamically (safely avoiding division by zero).
2. **Pre-Averaged Sensor Metrics (Weighted Rollups):** When storing shift-level `avg_temperature`, also store the **reading count** (`telemetry_readings`) so rollups compute a proper weighted average: `SUM(avg_temp × readings) ÷ SUM(readings)`.

---

## 8. Surrogate Keys, Conformed Dimensions & `Dim_Date`

### 8.1 Surrogate Keys
A **Surrogate Key** is a simple warehouse-created integer ID (`1, 2, 3, ...`) assigned to each Dimension row instead of using source text codes. It provides three benefits:
1. **Faster Joins:** Compact 4-byte integers join much faster than text strings.
2. **Protection from Source Changes:** Shields the warehouse if an ERP renames codes or merges plants with overlapping IDs.
3. **No `NULL` Foreign Keys (`-1` Sentinel):** Uses a sentinel key like **`-1` ("Unknown / TBD")** so Fact foreign keys are always mandatory (`NOT NULL`) and rows are never silently lost in joins.

### 8.2 Conformed Dimensions
A **Conformed Dimension** is a single standardized Dimension (such as `Dim_Date`, `Dim_Shift`, or `Dim_Line`) shared across multiple Fact tables. Because every Fact table links to the exact same Dimension, **one dashboard filter (e.g., `Line = Line B`) filters telemetry, shift production, and breakdowns together**.

### 8.3 Why Build a Dedicated `Dim_Date` with an Integer `YYYYMMDD` Key?
Even if Fact tables have date columns, Kimball warehouses always build a dedicated **`Dim_Date`** table with an integer key like `20261001` for **four reasons**:
1. **Pre-Built Business Calendar:** Stores `quarter`, `month_name`, `day_of_week`, `is_weekend`, holidays, and shutdowns once so charts do not repeat date math.
2. **Gap-Free Time Series:** If a plant is closed on Sundays, Fact tables have 0 Sunday rows; `Dim_Date` keeps every day continuous so 7-day trends never skip Sundays.
3. **One Shared Calendar Across Facts:** Synchronizes all Fact tables under a single time slicer.
4. **Why Integer `YYYYMMDD` Beats Raw Date/Timestamp Keys:** Human-readable, sorts naturally (`20261001 < 20261101`), fast 4-byte joins, zero timezone drift, and supports `-1` for *"Unknown Date"* without `NULL` foreign keys.

---

## 9. The #1 BI Disaster: The Join Fan-Out Trap

**Join Fan-Out** happens when you join two tables that sit at **different granularities** (a mismatched-grain / `M:N` join).

### Simple Example
Suppose you join two tables directly on `line_code` and `date`:
* **Table A (15-Min Telemetry):** Has **32 rows** for Line B in one 8-hour shift.
* **Table B (Stoppages):** Has **1 breakdown row** for Line B in that shift lasting **`120 minutes`**.

Joining them naively copies that single `120-minute` breakdown onto **all 32 telemetry rows**. Summing downtime gives:
* **`32 × 120 min = 3,840 minutes`** (**64 hours of downtime inside one 8-hour shift!**)

### The Two-Part Kimball Cure
1. **Keep Separate Fact Tables per Grain:** Never mix incompatible grains into one Fact table; connect them through Conformed Dimensions.
2. **Pre-Aggregate Each Fact First:** When a report needs metrics from two different Fact tables together, **aggregate each Fact table independently to the common target grain first** (in separate modular steps), then join the already-aligned summaries.

---

## 10. Conceptual Analytical Query Logic (No Code)

Analytical queries are **declarative**: you describe *what* result you want rather than writing step-by-step loops for *how* to read disk blocks, allowing the query engine to optimize execution automatically. Four plain-English concepts matter directly for accurate BI:

1. **Filtering Rows Before Grouping vs. Filtering Groups After Grouping:**
   * **Pre-Grouping Row Filter** (*WHERE concept*): Removes individual raw rows *before* summing or counting (e.g., keeping only `"Unplanned"` stops). Cannot check aggregated totals.
   * **Post-Grouping Summary Filter** (*HAVING concept*): Filters whole summary buckets *after* grouping (e.g., keeping only lines with *total* stops `> 40`).
2. **Four Conceptual Join Types:**

| Join Type | What Rows Survive? | Best Analytical Use |
| :--- | :--- | :--- |
| **Inner Join** | Only rows that match on **both** sides (`A ∩ B`). | Enriching events with guaranteed Dimension attributes. |
| **Left Join** | **All rows from the left (primary) table survive**; unmatched right fields become `NULL`. | Keeping full denominators—e.g., keeping **all scheduled shifts** (including shifts with 0 breakdowns) when calculating `% clean shifts`. *(An Inner Join drops clean shifts!)* |
| **Right Join** | Mirror of Left Join (rarely needed—just put your main table on the left). | Same as reversing a Left Join. |
| **Full Outer Join** | **All rows from both sides** (`A ∪ B`), with `NULL` where unmatched. | **Data Quality audits** to spot orphan keys on either side. |

3. **Modular Pre-Aggregation (Temporary Worksheets / CTE Concept):** Splitting complex logic into clear, named intermediate summary steps (e.g., *Step 1: all scheduled shifts*; *Step 2: summed downtime per shift*; *Step 3: Left Join them*). This prevents Join Fan-Out and makes business math easy to verify.

---

## 11. Key Terms

* **Strict Medallion Rule:** Dashboards query Gold only—never Silver or Bronze.
* **Conceptual / Logical / Physical Models:** Nouns & verbs → attributes, natural keys, grain & cardinality → Kimball Star Schema & surrogate keys.
* **Granularity (Grain) & Cardinality:** What 1 row represents; `1:1`, `1:N`, `M:N` (Fan-Out hazard) + Mandatory/Optional links.
* **Fact vs. Dimension Table:** Narrow/deep event measurements vs. wide/shallow context (including static rates).
* **Kimball's 4-Step Process:** (1) Business Process → (2) Declare Grain ★ → (3) Dimensions → (4) Facts.
* **Star vs. Snowflake Schema:** Flat 1-hop dimensions (recommended) vs. split multi-hop sub-tables.
* **Additive / Semi-Additive / Non-Additive:** Sum everywhere / never sum over time / never sum or naively average (use Ratio-of-Sums).
* **Surrogate Key (`-1` Sentinel), Conformed Dimension & `Dim_Date` (`YYYYMMDD`).**
* **Join Fan-Out Trap:** Coarse measures multiplied across fine rows; cured by separate grain Facts + pre-aggregation.
* **Pre- vs. Post-Grouping Filtering & Join Types (Inner, Left, Right, Full Outer).**

---

## 12. Check Your Understanding

1. **Fact vs. Dimension:** Classify each field as a Fact measure or Dimension attribute: (a) warehouse region, (b) contracted freight rate per kg for a carrier, (c) actual kg shipped on an order, (d) actual late-delivery fine paid.
2. **Join Fan-Out:** An analyst joins daily plant energy budgets (1 row/day) directly to hourly machine runs (24 rows/day) on `plant_id` and `date`, then sums `daily_budget`. What happens to the total, what is this trap called, and how do you fix it?
3. **Additivity:** Plant A makes `5,000` units with `50` defects (`1%`); Pilot Line B makes `100` units with `20` defects (`20%`). Compare the naive average with the true combined defect rate, and state what columns belong in the Fact table.
4. **Star vs. Snowflake & `Dim_Date`:** Why is splitting `Dim_Product` into four separate linked tables usually a bad idea in BI, and why should you keep `Dim_Date` even when the Fact table has a date column?
5. **Join Type:** To find the percentage of `500` scheduled shifts that had **zero** breakdowns, why does an **Inner Join** between `All_Shifts` and `Breakdowns` give the wrong answer? Which join should you use instead?
