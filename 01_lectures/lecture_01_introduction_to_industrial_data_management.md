# Lecture 01: Introduction to Industrial Data Management

**Course:** Business Intelligence and Big Data Analysis (`01 31 0367 00`)  
**Scope:** Self-contained study notes aligned with Lecture #1 slides.

---

## 1. Why Data Management Matters: Drowning in Data, Starving for Insights

Modern factories, warehouses, and supply chains create huge amounts of digital data every day from machines, sensors, and business software. However, many companies face the same problem: they are **drowning in raw data, yet starving for useful insights**.

In management meetings, different departments often bring different Excel files with conflicting numbers for the exact same month. Simple business questions can take days or weeks to answer, such as:
* Why did a production line lose availability on the night shift last month?
* Which product lines look profitable on paper, but actually lose money after discounts and late-delivery penalties?
* How much electricity do furnaces waste while sitting idle?

**Key Takeaway:** The biggest barrier in most companies today is **not Artificial Intelligence—it is Data Chaos**. Before a company can use AI or advanced analytics, it must first clean, connect, and organize its data into one trusted system. Engineers who understand both **physical operations** and **data management / Business Intelligence (BI)** bridge the gap between pure IT programmers and traditional factory engineers.

---

## 2. The DIKW Pyramid: From Raw Signals to Decisions

The **DIKW Pyramid** shows how raw measurements gain context and business value step by step:

| Level | Core Question | What It Means | Example |
| :--- | :--- | :--- | :--- |
| **1. Data** | *What was recorded?* | Raw, isolated numbers or signals with no business context. | `2026-10-14 14:15 \| Machine_04 \| Torque: 68.4 Nm \| Temp: 312.1 K \| Wear: 195 min` |
| **2. Information** | *What happened, where, and when?* | Data that is cleaned and linked to operational context (machine, shift, product batch). | Machine 04 had an overstrain failure during Shift 2 while making high-strength steel Batch #402. |
| **3. Knowledge** | *What pattern or cause-and-effect exists?* | Aggregated KPIs and repeated patterns found across historical records. | Overstrain failures jump by 300% whenever tool wear passes 180 minutes on high-strength steel, pulling Shift 2 equipment effectiveness down to 62%. |
| **4. Wisdom (Decision)** | *What action should we take?* | Using validated knowledge to make a clear operational or financial decision. | Change preventive maintenance rules to replace tools at 165 minutes of wear, saving €45,000 per quarter. |

> **Key Rule:** Stopping at *Data* or *Information* only describes the past. Good BI turns data into *Knowledge* (why it happened) and *Wisdom* (what to change). *(Lecture 07 extends this idea into a 5-step Data-to-Decision storytelling ladder.)*

---

## 3. Four Types of Industrial Data

Companies must combine **four main types of data**, each with a different structure:

| Data Type | Structure | Common Examples | Key Analytical Need |
| :--- | :--- | :--- | :--- |
| **Structured Data** | Fixed schema with strict rows and columns (tables). | Sales orders, product catalogs, shift output tables, relational databases, spreadsheets, flat text files. | Easy to query once clean, but rigid if source columns change. |
| **Semi-Structured Data** | Flexible, nested key-value trees where records can have different fields. | Maintenance logs with varied failure details, dynamic energy tariff schedules, web API payloads. | Handles nested one-to-many details well, but must be unpacked into flat tables for standard BI reporting. |
| **Time-Series Data** | Continuous measurements stamped with exact times at regular intervals. | Machine sensors, smart electricity meters (e.g., 15-minute kWh readings). | Needs **time-window resampling / aggregation** (e.g., rolling 15-minute readings into 8-hour shifts) before joining with shift or daily records. |
| **Unstructured Data** | Free-form files with no rows, columns, or fixed tags. | Scanned PDF invoices, typed operator notes, thermal camera images, inspection photos. | Cannot be summed directly; needs specialized tools such as **NLP** (text processing), **OCR** (reading scanned text), or **Computer Vision**. |

---

## 4. The ISA-95 Industrial Data Problem

**ISA-95** (International Society of Automation standard 95) is the international standard showing how shopfloor machines connect to corporate business software. It explains **where industrial data comes from and why combining it is hard**.

| ISA-95 Layer | Domain | Typical Systems | What It Tracks | Typical Time Speed |
| :--- | :--- | :--- | :--- | :--- |
| **Level 4 — IT Layer** | Information Technology (Office / Corporate) | **ERP** (Enterprise Resource Planning), **SCM** (Supply Chain), **CRM** (Customer Relations) | Customer orders, product catalogs, unit prices, discounts, finance ledgers, electricity tariffs. | **Daily / Weekly / Monthly** |
| **Level 3 — MOM Layer** | Manufacturing Operations Management | **MES** (Manufacturing Execution), **CMMS** (Maintenance Management), **WMS** (Warehouse Management) | Shift schedules, batch output, scrap counts, breakdown tickets, spare parts, warehouse dispatches. | **Per Event / Hourly / 8-Hour Shift** |
| **Levels 1–2 — OT Layer** | Operational Technology (Physical Shopfloor) | **PLCs** (Machine Controllers), **Smart Meters**, **SCADA** (Real-Time Monitoring) | Live physical signals: temperature, torque, RPM, tool wear, electrical power. | **Seconds / 15-Minute Intervals** |

### Why ISA-95 Makes BI Difficult
Real business questions almost always cross all three layers. For example, to find *"electricity cost wasted per ton of steel last month,"* you need:
* **Level 1–2 (OT):** 15-minute kWh readings from smart meters (which do not know product names or prices),
* **Level 3 (MOM):** 8-hour shift production tonnage from the MES, and
* **Level 4 (IT):** electricity price tariffs from ERP finance files.

These systems live in **isolated data silos** with three common problems:
1. **Different Time Granularity:** Seconds/15-minute readings vs. 8-hour shifts vs. daily or monthly records.
2. **Different Naming for the Same Asset:** One machine may be named `P-01` in SCADA, `Press_1` in CMMS, and `Asset_1004` in ERP.
3. **Different Purposes:** Shopfloor systems focus on controlling machines; IT systems focus on accounting—neither was built for cross-layer analytics.

---

## 5. Operational Databases (OLTP) vs. Analytical Data Warehouses (OLAP)

A common mistake is connecting executive BI dashboards directly to a live ERP or MES database. Operational and analytical systems are built for opposite jobs:

| Feature | Operational Database (**OLTP** — ERP / MES / WMS) | Analytical Data Warehouse (**OLAP**) |
| :--- | :--- | :--- |
| **Main Job** | *Run daily work fast:* scan barcodes, book pallets, issue invoices. | *Understand performance over time:* cross-company analysis and decisions. |
| **Typical Workload** | Many small, instant single-row reads and writes. | Heavy queries scanning millions of historical rows for totals and trends. |
| **History** | **Overwrites old values** when data changes (past states are lost). | **Never overwrites history;** keeps past records for trend comparisons. |
| **Data Scope** | Separate application silos (finance, warehouse, maintenance). | **Connects silos** into one unified view across the whole company. |
| **Risk of Mixing** | A heavy 6-month BI query can overload the server and **freeze live shopfloor or office work**. | **Protects live systems** by running BI queries on separate analytical storage. |

### Core Pillars of a Data Warehouse
Adapted from Bill Inmon's classic definition, a Data Warehouse has five key properties:
1. **Subject-Oriented:** Organized around business topics (Production, Maintenance, Logistics, Sales) instead of individual software apps.
2. **Integrated (Connects Silos):** Unifies machine names, units, and codes from all source systems.
3. **Time-Variant History:** Keeps timestamps and past states so you can compare shifts, months, and years.
4. **Non-Volatile Storage:** Once loaded, historical records stay unchanged so audits and trend charts stay reliable.
5. **OLAP Workload Shield:** Keeps heavy analytical dashboards completely separate from live ERP and MES servers.

---

## 6. Ingestion Paradigms: ETL vs. ELT and Batch vs. Event Streaming

Moving data into an analytical platform requires two separate design choices: **when you transform data** and **how often you move it**.

### 6.1 Legacy ETL vs. Modern ELT

| Feature | Legacy **ETL** (*Extract → Transform → Load*) | Modern **ELT** (*Extract → Load → Transform*) |
| :--- | :--- | :--- |
| **How It Works** | Extracts data, cleans/transforms it on a separate staging server, and loads only the final subset into the warehouse. | Extracts raw data and **loads it unchanged** into a raw landing zone (Bronze) first, then transforms it inside the warehouse/Lakehouse. |
| **Why It Exists** | Built in the past to save expensive warehouse storage space. | Enabled by cheap cloud storage and fast, scalable analytical engines. |
| **Main Trade-Off** | Rigid schemas; raw fields dropped during staging are lost and cannot be re-analyzed later without re-extracting. | Keeps **complete, unaltered raw history**, making audits and new future analyses easy. |

### 6.2 Batch Processing vs. Event Streaming

| Feature | **Batch Processing** (Scheduled Chunks) | **Event Streaming** (Real-Time) |
| :--- | :--- | :--- |
| **How It Works** | Moves **bounded** groups of data on a schedule (hourly, per 8-hour shift, or daily). | Moves **continuous** streams of single messages immediately as events happen via message brokers. |
| **Cost & Simplicity** | Simple, reliable, and cost-effective. | More complex and expensive to run 24/7. |
| **Best Use Cases** | Daily ERP finance reports, shift output summaries, weekly/monthly KPI audits. | Millisecond IoT overheating alerts, predictive maintenance triggers, emergency line stops. |

> **Design Rule:** Match data speed to **decision speed**. Do not build costly real-time streaming for reports that managers only read once a week.

---

## 7. Data Governance: DAMA-DMBOK, SSOT, and RDM vs. MDM

Without governance, departments calculate the same KPI in different ways to make their own results look better. This causes conflicting reports and destroys management trust.

### 7.1 Single Source of Truth (SSOT)
A governed BI platform creates a **Single Source of Truth (SSOT)** by enforcing one shared data model and one standardized math formula for every metric across the whole company.

### 7.2 The DAMA-DMBOK Framework
**DAMA-DMBOK** (Data Management Body of Knowledge) is the global framework for managing data as a business asset. It puts **Data Governance** at the center—setting rules, roles, and policies—to guide specialized knowledge areas. Five core areas support industrial BI:
1. **Data Architecture:** Designing how operational and analytical systems fit together.
2. **Data Integration & Interoperability:** Building pipelines that connect different sources.
3. **Data Quality:** Measuring, cleaning, and governing accurate data (Lecture 03).
4. **Reference & Master Data:** Standardizing shared codes and core business lists.
5. **Data Warehousing & BI:** Building dimensional models and dashboards (Lectures 04–07).

### 7.3 Reference Data (RDM) vs. Master Data (MDM)
Both give shared context to business events, but they are not the same:

| Feature | **Reference Data (RDM)** | **Master Data (MDM)** |
| :--- | :--- | :--- |
| **Definition** | **Allowed standard codes and lookup lists** shared across systems to restrict valid values. | The **core business entities ("nouns")** that describe the key objects in company operations. |
| **Typical Nature** | Small, slowly changing code tables often based on industry or company standards. | Rich catalogs with many descriptive fields and hierarchies managed across departments. |
| **Examples** | ISO currency codes (`EUR`, `USD`), measurement units (`kWh`, `Nm`, `°C`), standard breakdown failure codes (Tool Wear, Hydraulic, Power). | Machine asset list (press IDs, nominal speeds, cost rates), Product Catalog & Bills of Materials (SKUs), Customer and Supplier registries, Warehouse locations. |

> **Easy Tip:** **Reference Data** = allowed codes and categories. **Master Data** = real business objects (machines, products, customers, plants).

---

## 8. Previews: Data Quality, Dimensional Modeling & BI Tiers

Lecture 01 also introduces three themes developed in later lectures:
* **Data Quality ("Garbage In, Garbage Out"):** Bad source data—sensor outliers, mismatched machine IDs across systems, missing values from network drops, and duplicate exports—corrupts every downstream chart. *(Lecture 03)*
* **Dimensional Modeling (Star Schema):** Organizes analytical data into central **Fact tables** (numeric measurements like units produced or downtime minutes) surrounded by **Dimension tables** (context like Time, Machine, and Product) for easy slicing and filtering. *(Lecture 04)*
* **Three Tiers of BI Maturity:**
  1. **Tier 1 — Operational (Static Reporting):** Standard tables for shift handovers and compliance audits.
  2. **Tier 2 — Tactical (Interactive BI Cockpits):** Dynamic dashboards with filters and drill-downs to find root causes.
  3. **Tier 3 — Strategic (Executive Data Storytelling):** Focused visual stories linking KPIs directly to money and decisions.
* **Tufte's Data-Ink Ratio:** Maximize the share of visual elements showing real data and remove decorative clutter ("chartjunk") so leaders understand charts immediately. *(Lectures 06–07)*

---

## 9. Key Terms

* **DIKW Pyramid:** Data → Information → Knowledge → Wisdom (Decision).
* **ISA-95:** Standard dividing industrial systems into Level 1–2 OT (PLC/SCADA/Smart Meters), Level 3 MOM (MES/CMMS/WMS), and Level 4 IT (ERP/SCM/CRM).
* **OLTP vs. OLAP:** Operational databases (fast single-row writes, overwrite history) vs. Data Warehouses (large historical scans, non-volatile, workload shield).
* **ETL vs. ELT:** Transform before loading (rigid, drops raw history) vs. load raw first and transform inside the platform (flexible, auditable).
* **Batch vs. Event Streaming:** Scheduled chunks vs. continuous real-time message streams.
* **SSOT (Single Source of Truth):** One shared, governed definition of data and KPIs across the company.
* **DAMA-DMBOK:** Global data management standard with Data Governance at its center.
* **Reference Data (RDM) vs. Master Data (MDM):** Allowed standard codes vs. core business entity catalogs.

---

## 10. Check Your Understanding

1. **ISA-95:** A manager wants to know total electricity cost per product family for last month. Which ISA-95 layers hold the needed data, and what are the three mismatches that make combining them difficult?
2. **OLTP vs. OLAP:** Why should you never point a heavy 6-month BI dashboard directly at a live ERP database? Name two problems it causes.
3. **ETL vs. ELT:** Six months after launching a pipeline, engineers want to inspect raw sensor fields that were not needed on day one. Which paradigm (ETL or ELT) supports this better, and why?
4. **RDM vs. MDM:** Classify each item as Reference Data or Master Data: (a) ISO currency codes, (b) a registry of 80 factory machines with rated speeds, (c) standard maintenance failure codes, (d) the corporate customer catalog.
5. **Batch vs. Streaming:** Choose Batch Processing or Event Streaming for (a) monthly profit reporting and (b) instant furnace overheating alarms, and explain why.
