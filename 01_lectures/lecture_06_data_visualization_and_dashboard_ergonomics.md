# Lecture 06: Data Visualization & Dashboard Ergonomics

**Course:** Business Intelligence and Big Data Analysis (`01 31 0367 00`)  
**Scope:** Self-contained study notes aligned with Lecture #6 slides (zero code snippets and zero lab case study references).

---

## 1. How the Human Brain Reads Visual Data

Good data visualization is based on how human vision works, not decoration: **it moves work from slow, conscious reading (prefrontal cortex) to fast, automatic visual perception.**

### 1.1 Pre-Attentive Processing (Treisman, 1985)
* **Definition:** The brain spots basic visual signals—such as **bright color contrast, bar length, or position**—automatically in **under 250 milliseconds**, before you even start reading text.
* **Pre-Attentive Pop-Out:** If normal baseline data is muted light gray and one problem item is bold red, your eye jumps straight to the problem instantly.

### 1.2 Why Summary Statistics Are Not Enough: Anscombe's Quartet (1973)
**Anscombe's Quartet** is four different datasets that share **almost identical summary statistics**—the same mean (`x = 9`, `y = 7.5`), the same variance, and the same correlation (`r = 0.816`)—yet look **totally different when plotted**:
1. A straight linear trend,
2. A curved parabola,
3. A straight line with one extreme vertical outlier, and
4. A vertical line with one extreme horizontal outlier.

> **Key Lesson:** Averages and correlations alone can hide major patterns and outliers. **Always visualize data to verify it.**

### 1.3 Visual Encoding Hierarchy (Cleveland & McGill, 1984)
Cleveland and McGill ranked how accurately humans read numbers from different visual features. Always map your **main KPI** to the top channels:

| Rank | Visual Channel | Reading Accuracy | Chart Examples |
| :-: | :--- | :--- | :--- |
| **1** | **Position on a Common Scale** | **Best** (tiny differences are easy to compare) | Scatterplots, Dot Plots, Line Charts |
| **2** | **Length from a Zero Baseline** | **Very High** (as long as the axis starts at zero) | Vertical & Horizontal Bar Charts, Bullet Graphs |
| **3** | **Angle & Slope** | **Medium / Error-Prone** (people misjudge angles) | Pie Charts, Slopegraphs |
| **4** | **Area & Volume** | **Low / Misleading** (people underestimate 2D/3D growth) | Bubble Charts, Treemaps, 3D Bars |
| **5** | **Color Intensity & Hue** | **Poor for Exact Values** (good only for spotting clusters/hotspots) | Heatmaps, Color Maps |

> **Golden Rule:** Map your primary KPI to **Position** or **Length from Zero**—never to 3D volume or pie angles.

### 1.4 Eye-Tracking Scanning Patterns (Z-Pattern vs. F-Pattern)
People do not read dashboards evenly line by line. Western readers scan screens in two predictable paths:
* **Z-Pattern (Visual Executive Dashboards):**
  1. **Top-Left (*Primary Optical Area*):** Most valuable spot → put title, global filters, and **Hero KPI #1** here.
  2. **Top-Right (*Strong Fallow Area*):** Secondary Hero KPIs and total financial impact.
  3. **Diagonal Center Sweep:** Main diagnostic trend chart.
  4. **Bottom-Right (*Terminal Area*):** Actionable summary or exception list.
* **F-Pattern (Dense Tables & Lists):** Readers scan across the top row, move down the left column, and skim shorter horizontal bands. Therefore, **left-aligned names** and **top-sorted important rows** make tables easy to scan.

---

## 2. Removing Clutter & The 4-Step Visual Makeover

### 2.1 Edward Tufte's Data-Ink Ratio (1983)
The **Data-Ink Ratio** is the share of ink on a chart showing **real, useful data** versus decorative clutter (**"chartjunk"**). Higher data-ink means faster, clearer reading.

Six common chart clutter problems to fix:
1. **Heavy Dark Gridlines & Borders:** Distract from the data → make faint gray or remove.
2. **3D Effects & Drop Shadows:** Add zero information and distort size → always keep charts flat 2D.
3. **Default Rainbow Palettes:** Force eyes to jump back and forth to a legend → use calm gray + one accent color.
4. **Tilted (45°) or Vertical X-Axis Labels:** Hard to read → switch to a **horizontal bar chart**.
5. **Separate Legends:** Waste space and break focus → use **direct labels** at bar ends or line ends.
6. **Too Many Decimal Places:** `€1,245,892.47` adds noise → round executive figures cleanly (`€1.25M`).

### 2.2 The 4-Step Visual Makeover (*Storytelling with Data* Method)
Turn any messy default chart into a clean executive chart in four steps:
1. **Step 1 — Default:** Rainbow colors, heavy gridlines, side legend, generic title (*"OEE by Line"*).
2. **Step 2 — Declutter:** Remove borders, fade gridlines, delete the legend, and add direct end labels.
3. **Step 3 — Focus Attention:** Make healthy series calm light gray, highlight the failing series in bold red, and add a dashed **target line** (e.g., `85% Target`).
4. **Step 4 — Action Title:** Replace the generic title with the clear takeaway (*"Line 2 dropped 14 pp below the 85% target after changeover delays"*).

*Speed Impact:* Replacing a dense raw table with a **sorted horizontal bar chart** (gray bars + one red highlight) cuts bottleneck search time from **25+ seconds to under 2 seconds**.

---

## 3. Chart Selection Playbook

Choose your chart strictly based on the **question you want to answer**:

| Analytical Question | Best Charts |
| :--- | :--- |
| **1. Comparison & Ranking** (*Which category is highest/lowest?*) | Bar / Column Chart, **Bullet Graph**, Dot Plot |
| **2. Trend Over Time** (*How does a metric move over time?*) | Line Chart, Slopegraph, Waterfall Chart |
| **3. Distribution & Relationship** (*Are two metrics linked or clustered?*) | Scatterplot, Boxplot, **2D Matrix Heatmap** |
| **4. Prioritization, Part-to-Whole & Exact Lookup** | **Pareto Chart**, 100% Stacked Bar, Treemap, Sankey Diagram, **Clean Table** |

### Key Rules for Core Charts

* **Bar & Column Charts *(Comparison & Ranking)*:**
  * Uses **Length (Rank #2)**; clean up to ~12 categories.
  * **ALWAYS start the axis at ZERO** (cutting off the axis lies about relative sizes).
  * **Sort bars by value** unless categories have a natural time order (Jan–Dec). Use **horizontal bars** for long category names.
* **Line Charts *(Trends Over Time)*:**
  * Uses **Position (Rank #1)**; keep to **4–5 lines max** (more creates a messy *"spaghetti chart"*).
  * **Non-zero Y-axis baselines are acceptable on line charts** *if clearly labeled and justified*, because lines show *position*, not filled bar length.
  * Add a dashed **target line** and **direct right-end labels**. **Never connect unrelated discrete categories** with a line.
* **Scatterplots *(Relationships & Outliers)*:**
  * Uses **Position on both axes (Rank #1)**; reveals curves, clusters, and outliers hidden by averages.
  * Put the suspected **cause (independent variable)** on **X** and the **outcome (dependent variable)** on **Y**.
  * Add safe operating threshold lines to create action quadrants; use **semi-transparent dots or 2D density bins** when overplotting `> 10,000` points. Remember: correlation does not prove causation.
* **2D Matrix Heatmaps *(Hotspots across Two Categories)*:**
  * Great for spotting patterns in dense grids (e.g., `Line × Shift`).
  * Because Color Intensity is **Rank #5 (low precision)**, **print exact numbers inside key cells**.
  * Use **single-hue sequential palettes** (light-to-dark blue/teal) or **colorblind-safe diverging scales**—**never rainbow ("jet") maps** (bright yellow artificially grabs attention and distorts severity).
* **Pareto Charts *(80/20 Root-Cause Prioritization)*:**
  * Combines **strictly descending bars** with a **cumulative `%` line** and an **80% threshold line** to separate the **"vital few"** causes from the **"trivial many."**
* **Bullet Graphs *(Compact KPI vs. Target)*:**
  * Shows actual value (dark bar), target (vertical tick mark), and **Poor / Fair / Good** gray background zones in **1/5th the space** of bulky speedometer/gauge charts.
* **100% Stacked Bars & Treemaps *(Part-to-Whole)*:**
  * In stacked bars, only the **bottom segment** sits on a flat zero baseline—so put the **most important category at the bottom**, keep to **3–4 segments max** (group the rest into *"Other"*), and use **Treemaps** for multi-level hierarchies (Region → Plant → Line).

---

## 4. Four Visual Anti-Patterns to Avoid

| Anti-Pattern | Why It Misleads | Better Alternative |
| :--- | :--- | :--- |
| **1. 3D Pie & 3D Bar Charts** | 3D tilt makes front slices/bars look artificially bigger than larger ones in the back. | **Sorted Horizontal Bar Chart** |
| **2. Multi-Slice Pie Charts (`> 3` slices)** | Humans read angles and areas poorly (Ranks #3–#4). | **Horizontal Bar** or **Stacked Bar** |
| **3. Dual-Axis Line Charts** | Stretching the second Y-axis can invent fake visual links between unrelated lines. | **Small Multiples** (stacked panels) |
| **4. Radar / Spider Charts** | Polygon area grows **quadratically**, and changing spoke order totally changes the shape. | **Dot Plot** or **Bullet Graph** |

---

## 5. When Clean Tables Beat Charts

Do not force everything into a chart. A **clean data table** beats a chart in **four situations**:
1. **Exact Value Lookup:** Financial reports, invoices, SLA penalty math, and audits requiring exact numbers.
2. **Mixed Units per Row:** Showing OEE (`%`), Downtime (`min`), Scrap (`units`), and Cost (`€`) side by side cleanly.
3. **Self-Service Lookup:** Letting supervisors find their own line or SKU in a list of 50+ rows.
4. **Actionable Exception Lists:** Top-10 open maintenance tickets or Data Quality Quarantine logs.

**Good Table Design:** Right-align numbers, left-align text, drop heavy grid borders, highlight breached rows lightly, and add **inline sparkbars** for quick magnitude comparison.

---

## 6. Executive Dashboard Ergonomics & Interactivity

### 6.1 Core Ergonomic Laws
* **Stephen Few's 5-Second Rule:** A manager must understand overall health and spot critical problems **within 5 seconds** of opening a dashboard.
* **Shneiderman's Visual Information-Seeking Mantra (1996):** *"Overview first, zoom and filter, then details-on-demand."*
  * **Top Bar:** Global filters controlling the whole page.
  * **Row 1 (5-Second Zone):** 3–4 Hero KPI cards with value, variance vs. target, and alert status.
  * **Row 2 (Diagnostics):** Main trend chart with target line + root-cause Pareto breakdown.
  * **Row 3 (Details):** Granular exception table.

### 6.2 Interactive Navigation: Drill-Down vs. Drill-Through

| Feature | **Drill-Down** *(Vertical Hierarchy)* | **Drill-Through** *(Cross-Page Jump)* |
| :--- | :--- | :--- |
| **How It Works** | Steps deeper down a hierarchy **inside the same visual/page**. | Jumps to a **separate detail page** pre-filtered to the clicked item. |
| **Question Answered** | **WHERE** did the KPI drop happen? | **WHY** did it happen (detailed root cause)? |
| **Example** | `Region → Plant → Line 2 → Shift C` | Right-click *"Line 2 Spike"* → opens *"Maintenance Log"* filtered to Line 2. |

### 6.3 Parameterized What-If Analysis & Wireframing
* **Parameterized What-If Analysis:** Users adjust interactive sliders or inputs (e.g., `+5%` target OEE, new energy price) → the live analytical engine recalculates projected KPIs and compares **Status Quo Baseline vs. Simulated Scenario** cash impact.
* **Wireframing First:** Sketching a simple paper/slide layout **before writing code**. *Moving a box on paper takes 10 seconds; rebuilding a finished dashboard takes 10 hours.* Four steps: (1) Define persona & decisions → (2) Lock KPI formulas & grain → (3) Map slicers & drills → (4) Sign off on the low-fidelity sketch.

### 6.4 Color Semantics, Strict Polarity & Multi-Track Architecture
* **Calm Gray Baseline (~80% Gray / ~12% Amber Warning / ~8% Red Alert):** Keeps the screen quiet so real alerts pop pre-attentively.
* **Strict Polarity:** Use Red and Green strictly for **business goodness (good vs. bad vs. target)**—never just for `+` vs. `−`:
  * **`−12% Scrap`** = **Good (Green/Teal)**
  * **`−14 pp OEE`** = **Bad (Red)**
* **Multi-Track Dashboard Architecture (+ Trust Layer):** Separate views for different audiences:
  1. **Track 1 — Strategic / Boardroom:** Macro KPIs, financial impact, trends vs. targets (no shopfloor noise).
  2. **Track 2 — Operational / Shopfloor:** Line/machine diagnostics, Pareto charts, shift heatmaps, exception queues.
  3. **Track 3 — Trust Layer (DQ & Privacy Console):** Live pipeline freshness, Quarantine error counts, and zero-PII privacy compliance.

---

## 7. Key Terms

* **Pre-Attentive Processing (< 250 ms) & Anscombe's Quartet.**
* **Cleveland & McGill Hierarchy:** Position > Length from Zero > Angle/Slope > Area/Volume > Color Intensity.
* **Z-Pattern vs. F-Pattern & Tufte's Data-Ink Ratio.**
* **4-Step Visual Makeover:** Default → Declutter → Focus Attention → Action Title.
* **4 Visual Anti-Patterns:** 3D charts, multi-slice pies (`> 3`), dual-axis lines, radar charts.
* **Pareto Chart (80/20), Bullet Graph, and Clean Tables (4 conditions).**
* **5-Second Rule, Shneiderman's Mantra, Drill-Down vs. Drill-Through, What-If Analysis, Wireframing.**
* **Strict Polarity & Multi-Track Dashboard + Trust Layer.**

---

## 8. Check Your Understanding

1. **Anti-Patterns:** Why are a 10-slice 3D pie chart and a dual-axis line chart misleading, and what chart should replace each one?
2. **Axis Baselines:** Why must a **bar chart** always start at zero, whereas a **line chart** may use a clearly labeled non-zero baseline?
3. **Heatmaps & Polarity:** A dashboard shows a rainbow heatmap without numbers inside cells and colors **`−15% Scrap Cost`** in **red**. Identify both errors and explain how to fix them.
4. **Navigation:** Contrast **Drill-Down** and **Drill-Through** using an industrial example.
5. **Tables vs. Charts:** Name three situations where a clean table beats a chart, and three design tips that make tables easy to read.
