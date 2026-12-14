# Lecture 05: KPIs as Socio-Technical Control Systems

**Course:** Business Intelligence and Big Data Analysis (`01 31 0367 00`)  
**Scope:** Self-contained study notes aligned with Lecture #5 slides.

---

## 1. What Is a KPI — And Why Accurate Dashboards Still Fail

### 1.1 Defining a Key Performance Indicator (KPI)
A **Key Performance Indicator (KPI)** is a measurable number showing how well a company, team, or process is reaching an important business goal. Unlike ordinary raw metrics, a true KPI is **always linked to a strategic goal and a clear target**:
* **Key (Strategically Critical):** Focuses on the *vital few* numbers that truly measure business success—not every column in the database.
* **Performance (Quantifiable & Actionable):** Tracked consistently over time against a clear target so teams know if they are on track or need to act.
* **Indicator (Signal for Decisions):** Gives early warnings or confirms progress, guiding both executives and daily operations.

### 1.2 KPIs as Socio-Technical Control Systems
A **Socio-Technical Control System** links **technical data pipelines** with **human incentives**. Measuring people changes how they behave.

Therefore, **clean data is not enough**: a dashboard can have 100% accurate warehouse math and still push workers into bad decisions. For example, if a plant rewards workers only for *"units produced per hour,"* operators skip maintenance and push out broken parts to hit their quota. Good KPI design balances **human behavior, business strategy, and warehouse math**.

---

## 2. Human Behavior & Five Metric Traps

When KPIs are poorly designed or tied strongly to bonuses and punishments, five common traps appear:

| # | Metric Trap | Plain Definition | Why It Fails | Example |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Goodhart's Law** | *"When a measure becomes a target, it ceases to be a good measure."* | People find shortcuts to raise the number without improving real work. | An IT help desk sets a 10-minute ticket-closing target; agents close complex tickets immediately without fixing them, forcing customers to call back. |
| **2** | **Campbell's Law** | The more a number is used for **high-stakes decisions**, the more it **corrupts the process and data records** it monitors. | Big cash bonuses or harsh penalties tempt staff to hide or fake records instead of fixing real problems. | A factory pays big bonuses for *"zero reported accidents."* Workers stop reporting minor injuries to protect their bonus, hiding real dangers until a major accident occurs. |
| **3** | **Surrogation** | Mentally **replacing the real business strategy with the KPI number itself**. | Managers forget *why* the metric exists and treat the proxy score as the actual goal. | Instead of making better products, store staff beg customers for "5 out of 5" survey ratings or give discounts in exchange for 5-star scores. |
| **4** | **Principal-Agent Problem** | **Information asymmetry:** managers (Principals) cannot watch every task, while workers (Agents) know the real process details and can hide effort or capacity. | Workers protect themselves from tough targets—for example by **sandbagging** (under-reporting true capacity). | Operators know a CNC machine can make 120 parts/hour, but report 95 parts/hour as normal capacity so they easily hit 100% target every shift. |
| **5** | **Local Optimization (Silo Effect)** | *"Winning locally, losing globally"* — one department boosts its own KPI while creating bigger costs or delays in another department. | Departmental bonuses ignore total company impact. | Procurement hits its *"Material Cost Reduction"* KPI by buying cheaper steel; that steel jams presses and doubles factory scrap costs. |

### Quick Way to Tell Similar Traps Apart
* **Goodhart's Law vs. Campbell's Law:** **Goodhart** focuses on gaming the *workflow* with shortcuts; **Campbell** focuses on high-stakes pressure corrupting the *data records and monitored process itself* (hiding accidents/defects).
* **Goodhart's Law vs. Surrogation:** Under **Goodhart**, staff know they are gaming a number; under **Surrogation**, managers actually *believe the proxy number IS the real goal*.
* **Principal-Agent vs. Local Optimization:** **Principal-Agent** is vertical (manager vs. worker hiding capacity); **Local Optimization** is horizontal (one department hurting another department).

---

## 3. Strategy & Production Control Frameworks

Seven classic frameworks help teams design KPIs from top strategy and interpret factory data correctly:

### 3.1 The Balanced Scorecard (BSC — Kaplan & Norton)
The **Balanced Scorecard** balances past financial results with **three operational drivers of future success** in a clear cause-and-effect chain:
1. **Learning & Growth** *(e.g., Operator Training)* → drives →
2. **Internal Processes** *(e.g., Fewer Machine Defects)* → drives →
3. **Customer** *(e.g., Better On-Time Delivery)* → drives →
4. **Financial** *(e.g., Higher Profit Margin)*

### 3.2 Goal → Question → Metric (GQM — Basili)
**GQM** enforces **top-down metric design**. Never start by grabbing random database columns. Always follow three steps:
1. **Goal:** State the business target (*"Cut factory electricity costs by 15% this year"*).
2. **Question:** Ask what you must know to achieve it (*"Which machines waste power while idle between shifts?"*).
3. **Metric:** Define the exact formula (*"Idle kWh per machine ÷ active runtime hours"*).

### 3.3 Value Driver Trees (DuPont Analysis)
A **Value Driver Tree** breaks a high-level financial KPI into smaller operational levers using exact math (`+`, `−`, `×`, `÷`):
$$\text{Operating Profit} = (\text{Units Sold} \times \text{Unit Price}) - (\text{Units Produced} \times \text{Unit Cost} + \text{Fixed Overhead})$$
This shows exactly how sales levers (volume, price) and factory levers (scrap, unit cost, overhead) change profit.

### 3.4 Statistical Process Control (SPC — Deming & Shewhart): Signal vs. Noise
**SPC control charts** plot a daily KPI against statistical **Control Limits** (such as an Upper Control Limit) to separate two kinds of change:
* **Common-Cause Variation (Noise):** Normal random up-and-down movement staying *inside* the control limits. Changing machine settings because of normal noise is called **"tampering"**—and actually makes results *worse*.
* **Special-Cause Variation (Signal):** A point jumping *outside* the control limits (e.g., a broken sensor or bad material batch) that requires immediate action.

### 3.5 Small Sample Volatility
When the denominator (`N`) is very small, **one single event causes huge percentage swings**:
* `1` defective part out of **`N = 2`** → **`50.0%`** defect rate
* `1` defective part out of **`N = 20`** → **`5.0%`** defect rate
* `1` defective part out of **`N = 200`** → **`0.5%`** defect rate

Teams often mistake small-sample randomness for a real crisis and overreact.  
**Fix:** Always **show raw sample size (`N`) next to percentages**, or use **rolling averages** to smooth short-term swings.

### 3.6 Theory of Constraints (TOC — Eliyahu Goldratt)
Under the **Theory of Constraints**, a factory's total output (**Throughput**) is limited strictly by its **slowest step (the bottleneck)**. Keeping fast, non-bottleneck machines at 100% utilization does *not* increase plant output—it only creates piles of unfinished inventory (**WIP — Work-In-Progress**).
* *Example:* If Cutting makes `200 parts/hour` but Painting handles only `100 parts/hour`, running Cutting at 100% looks great on a local KPI while piling up `100` unpainted parts every hour.

### 3.7 Overall Equipment Effectiveness (OEE) & Masking Risk
**OEE** combines three ratios into one composite percentage:
$$\text{OEE} = \text{Availability (Uptime)} \times \text{Performance (Speed)} \times \text{Quality (Good Parts)}$$
* *Example:* `90% Availability × 80% Performance × 90% Quality = 64.8% OEE`.
* **Masking Risk:** One single OEE number summarizes machine productivity neatly, **but hides the root cause**—`64.8%` does not tell you whether the loss came from breakdowns (Availability), slow running (Performance), or scrap (Quality).

---

## 4. The 6-Angle KPI Classification Framework

Before building a KPI into a warehouse, dashboard, or bonus plan, classify it across **six clear angles**:

| # | Angle | Possible Types | Why It Matters |
| :-: | :--- | :--- | :--- |
| **1** | **Time & Cause** | **Leading** vs. **Lagging** | Early warning (can change today) vs. final past result. |
| **2** | **Audience & Speed** | **Strategic** / **Tactical** / **Operational** | Who decides and how often data updates. |
| **3** | **Summation Rule** | **Additive** / **Semi-Additive** / **Non-Additive** | Stops wrong totals and average traps in BI tools. |
| **4** | **Formula Type** | **Absolute Count** / **Relative Ratio** / **Composite Index** | Balances raw volume, fair comparison across sizes, and masking risk. |
| **5** | **Control Role** | **Driver** / **Guardrail** / **Diagnostic** | Stops target gaming using protective counter-metrics. |
| **6** | **Data Capture** | **Event (Flow)** vs. **State (Snapshot)** *(or Hybrid)* | Decides whether data needs transaction tables, snapshot tables, or both. |

### Plain-English Guide to Each Angle
1. **Leading vs. Lagging:** **Leading** measures today's inputs/actions that predict future results (*% preventive maintenance done on time*). **Lagging** measures final outcomes after events already happened (*monthly warranty claims*, *quarterly profit*).
2. **Strategic / Tactical / Operational:** **Strategic** = Board/executives, quarterly (*ROIC*). **Tactical** = Plant/department managers, weekly/monthly (*weekly schedule adherence*). **Operational** = Line operators, live/per shift (*machine temperature*).
3. **Additive / Semi-Additive / Non-Additive:** *(Matches Lecture 04)* **Additive** = sum everywhere (*units produced*). **Semi-Additive** = sum across warehouses, **never across time** (*inventory stock*, *headcount*). **Non-Additive** = never sum or naively average; recompute Ratio-of-Sums (*Defect %*, *OEE*).
4. **Absolute / Relative Ratio / Composite:** **Absolute** = raw count (*50 defects* — lacks size context). **Relative Ratio** = divides two numbers (*50 ÷ 2,000 = 2.5%* — fair comparison across plant sizes). **Composite** = blends multiple metrics (*OEE* — summarizes well, hides root causes).
5. **Driver / Guardrail / Diagnostic:** **Driver (*Optimize*)** = main target pushed up/down (*daily output*). **Guardrail (*Protect*)** = safety limit stopping people from gaming the Driver (*keep defect rate < 1.5%*). **Diagnostic (*Investigate*)** = not a target; used to find root causes when a KPI turns red (*breakdown minutes by machine part*).
6. **Event (Flow) vs. State (Snapshot):** **Event (Flow)** counts actions happening *over a period* in transaction tables (*orders shipped in March*). **State (Snapshot)** records a level at *one exact point in time* in snapshot tables (*stock in warehouse at 23:59 on March 31*). **Hybrid (Flow ÷ State)** divides a period flow by a snapshot state.

### Worked Example: Classifying Inventory Turnover Across All 6 Angles
**Inventory Turnover** = `COGS (Cost of Goods Sold) ÷ Average Inventory` (how many times stock is sold and replaced in a period):

| Angle | Classification | Simple Reason |
| :--- | :--- | :--- |
| **1. Time & Cause** | **Lagging** | Measures past sales and past warehouse stock. |
| **2. Audience & Speed** | **Tactical** | Reviewed monthly by supply chain managers. |
| **3. Summation Rule** | **Non-Additive** | Ratio of sums; never average across products or months. |
| **4. Formula Type** | **Relative Ratio** | Compares sales volume to warehouse stock size fairly. |
| **5. Control Role** | **Driver KPI** | Needs a **Stockout Rate Guardrail** so stock does not run empty. |
| **6. Data Capture** | **Hybrid (Flow / State)** | Divides period **COGS** (Flow) by **Average Inventory** (Snapshot). |

---

## 5. Writing a Clear KPI Specification Contract (4 Blocks)

To end arguments over *"multiple versions of the truth,"* every KPI needs a written **4-Block Specification Sheet**:

| Block | Main Focus | What Must Be Defined | Worked Example: **On-Time In-Full (OTIF)** |
| :--- | :--- | :--- | :--- |
| **1. Governance *(Why & Who)*** | Ownership & purpose | Official name, business goal (GQM), accountable owner, review schedule. | Owner: VP of Supply Chain · Weekly · Goal: Improve customer retention. |
| **2. Mathematics *(What)*** | Exact formula & exclusions | Exact numerator & denominator, unit, direction of goodness, exclusions. | `(Orders delivered on customer requested date & 100% quantity) ÷ Total customer orders` · Uses *requested date* (not promise date) · Excludes internal transfers & canceled orders. |
| **3. Engineering *(How)*** | Data grain & missing values | Lowest table grain, rollup rule, source system, missing-data rule. | Grain: Customer Order ID (ERP) · Non-additive ratio · Daily 06:00 batch · Unconfirmed delivery = *Late*. |
| **4. Actionability *(So What)*** | Targets, guardrails & action | Target, red alert / SPC limits, **guardrail counter-metric**, red-alert playbook. | Target `≥ 96%` (Red `< 93%`) · **Guardrail:** Expedited Air Freight Cost · Action: Audit delayed carrier routes if red. |

> **Main Takeaway:** *A good KPI needs clear math, the right data grain, and behavioral guardrails.*

---

## 6. Key Terms

* **Socio-Technical Control System:** Technical data pipelines linked with human incentives—measuring work changes behavior.
* **Five Metric Traps:** Goodhart's Law, Campbell's Law, Surrogation, Principal-Agent Problem (sandbagging), Local Optimization (Silo Effect).
* **Balanced Scorecard (BSC):** Learning & Growth → Internal Processes → Customer → Financial.
* **GQM & Value Driver Tree:** Top-down metric design (*Goal → Question → Metric*); math tree breaking financial KPIs into operational levers.
* **SPC (Common-Cause Noise vs. Special-Cause Signal / Tampering) & Small Sample Volatility.**
* **Theory of Constraints (TOC) & OEE (`A × P × Q`) Masking Risk.**
* **6-Angle KPI Framework:** Leading/Lagging; Strategic/Tactical/Operational; Additive/Semi/Non-Additive; Absolute/Ratio/Composite; Driver/Guardrail/Diagnostic; Event (Flow)/State (Snapshot)/Hybrid.
* **4-Block KPI Contract:** Governance, Mathematics, Engineering, Actionability.

---

## 7. Check Your Understanding

1. **Five Traps:** Identify the trap in each case and suggest a Guardrail KPI: (a) A warehouse speeds up shipping by paying for costly emergency air freight; (b) Staff stop logging minor injuries to keep a "zero accidents" bonus; (c) Operators report lower machine speeds than reality so hitting 100% of plan is easy.
2. **Small Sample & SPC:** A line makes `4` prototype units on Monday and `1` is defective (`25%`). A manager immediately stops the line and changes settings. Explain what two mistakes occurred.
3. **Theory of Constraints:** Cutting makes `300 parts/h`, while downstream Painting handles `150 parts/h`. Why does rewarding Cutting for `100%` utilization hurt the whole factory?
4. **6-Angle Classification:** Classify **Scrap Rate (%)** (`Scrap Units ÷ Total Produced Units`, reviewed weekly to protect quality alongside an output target) across all 6 Angles.
5. **KPI Contract:** Sales reports `97%` OTIF using *promise dates* and skipping unconfirmed orders; Operations reports `89%` using *requested dates* and counting unconfirmed orders as late. Which blocks of the KPI Specification Contract fix this conflict?
