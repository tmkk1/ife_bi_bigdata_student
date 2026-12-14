# Lecture 07: Data Storytelling, Executive Persuasion & Ethics of BI Communication

**Course:** Business Intelligence and Big Data Analysis (`01 31 0367 00`)  
**Scope:** Self-contained study notes aligned with Lecture #7 slides (zero code snippets and zero course lab case study references).

---

## 1. Exploratory Dashboards vs. Explanatory Data Storytelling

Clean Gold-layer data supports **two very different ways of communicating**:

| Feature | **Exploratory: Recurring BI Dashboards** | **Explanatory: Data Storytelling** |
| :--- | :--- | :--- |
| **Format** | Live interactive BI apps and dashboards. | Curated slide decks, executive memos, or guided walkthroughs. |
| **Schedule** | Daily, weekly, or monthly routine monitoring. | One-time pitch, deep-dive investigation, or budget request. |
| **Who Controls It** | **The user** clicks filters, slicers, and drill-downs. | **The presenter** walks the audience step-by-step through an argument. |
| **Main Goal** | Track KPI health, spot anomalies, answer ad-hoc questions. | Build shared understanding and trigger **one clear decision**. |

> **Core Distinction:** *Dashboards help you find the insight; Data Storytelling guides the boardroom step-by-step to the decision.*

---

## 2. The 5-Step Data-to-Decision Ladder & Brent Dykes' Three Pillars

### 2.1 From Raw Data to Executive Decision (5 Steps)
1. **Data:** Raw numbers in warehouse tables.
2. **Information:** Cleaned, joined, and grouped metrics.
3. **Insight:** Explaining *why* it happened (root cause).
4. **Narrative:** Context, financial stakes, and a clear story.
5. **Decision:** A specific Monday 8:00 AM action with quantified financial ROI.

*Data does not speak for itself—without a clear narrative, even great engineering gets ignored.*

### 2.2 Brent Dykes' Three Pillars of Data Storytelling (2019)
Real organizational **Change** happens only when **Data**, **Visuals**, and **Narrative** all work together:

| Two Pillars Combined | What It Achieves | What Is Still Missing? |
| :--- | :--- | :--- |
| **Data + Visuals** | **Enlighten** (shows hidden patterns and trends) | Missing *Narrative* — audience asks *"So what should we do?"* |
| **Narrative + Visuals** | **Engage** (holds attention and is memorable) | Missing *Data* — engaging story without solid proof. |
| **Data + Narrative** | **Explain** (logical credibility and meaning) | Missing *Visuals* — dense numbers are hard to scan quickly. |
| **All 3 Together** | **Change & Executive Action** | Aligns leaders and triggers lasting action. |

---

## 3. Know Your Audience & Overcome the Curse of Knowledge

### 3.1 Four Steps of Audience Research
Never design a presentation for *"everyone."* Before picking charts, understand your exact decision-maker on **four points**:
1. **Role & Incentives:** What are they judged on? *(CFO = profit margin & payback; Plant Manager = uptime & safety.)*
2. **Prior Knowledge:** What terms and targets do they already know? Never leave technical acronyms unexplained.
3. **Likely Objections:** What will make them skeptical (cost, data quality, disruption)? Address it proactively or prepare backup slides.
4. **Desired Action:** What exact *"Yes"* or approval do you want at the end?

### 3.2 The Curse of Knowledge (Camerer, Loewenstein & Weber, 1989)
* **Definition:** A cognitive bias where experts know a topic so well that they **forget what it feels like *not* to know it**—so they skip key context and lose the audience in minute one.
* **Common Mistakes:** Assuming everyone remembers the 85% target, recalls last quarter's shutdown, or knows the units and time window automatically.
* **How to Fix It:**
  1. State the **target, scope, and time window** upfront.
  2. Translate technical jargon into plain business words on the slide.
  3. Link every metric gap to money or operational risk.
  4. **15-Second Empathy Test:** Show Slides 1–3 to someone outside your project; if they ask *"What am I looking at?"*, rewrite them.

### 3.3 Put the Decision in the Headline (*Storytelling with Data* Makeover)
Example: An IT support manager needs budget to hire 2 full-time staff (FTEs) to replace two employees who quit in May, after which unresolved tickets started piling up:
* **Before (Data Dump):** Generic title (*"Ticket Volume Over Time"*), 12-month chart with equal colors, no callouts, no request. Board asks: *"So what?"*
* **After (Narrative Makeover):** Direct action headline (*"Please approve the hire of 2 FTEs to backfill May resignations"*), pre-May data muted gray, post-May backlog gap highlighted in bold red vs. teal with a clear callout (*"May: 2 employees quit — backlog growing"*).

---

## 4. Executive Narrative Structure: Minto Pyramid & Decision Formula

### 4.1 The Analyst's Trap vs. Minto Pyramid Principle (SCQA)
* **Avoid — The Analyst's Trap:** Presenting chronologically in the order you did the work (*"First we loaded files… then we cleaned nulls… then we joined tables… and on Slide 14 here is our conclusion"*). Executives lose interest by minute 2.
* **Use — Minto Pyramid / SCQA (Barbara Minto):** Top-down **Answer-First** structure:
  * **S (Situation):** Brief agreed context.
  * **C (Complication):** The problem or gap.
  * **Q (Question):** The decision question raised.
  * **A (Answer-First):** Give the **main conclusion and € stake in the first 30 seconds**, supported by **3 grouped evidence pillars** below, with technical details kept in an **appendix on demand**.

### 4.2 The Boardroom Decision Formula: What? → So What? → Now What?
1. **WHAT? *(Headline Fact)*:** Exact gap vs. target (*"Line 2 OEE dropped to 68% vs. 85% target"*).
2. **SO WHAT? *(Financial / Operational Stake)*:** Convert the gap into euros, penalties, or risk (*"Costing €42,000/month in stops and scrap"*).
3. **NOW WHAT? *(Concrete Owned Action)*:** Specific Monday action + expected return (*"Shift preventive tool checks to 180 min → recover €28,000/month"*).

---

## 5. One Dataset, Different Audiences: Internal BI vs. External IR

One clean quarterly dataset can honestly be shared in **three different formats**:
1. **Full Analytical / Investor Relations (IR) Report:** Full financial tables, exact metric definitions, footnotes, and multi-quarter comparisons.
2. **10-Minute Boardroom Presentation:** Answer-First headline, 3–4 core KPIs, diagnostic proof, and a clear decision request.
3. **Short Executive Summary / Public Post:** One main theme, 3–4 headline figures, and brief context.

> **Honesty Rule:** Different stories from the same data can all be honest—**as long as they never hide important context or twist metric definitions.**

### Internal Operational BI vs. External Corporate IR / PR

| Dimension | **Internal Operational BI** *(Management Cockpit)* | **External Corporate IR / PR** *(Investor & Public Reports)* |
| :--- | :--- | :--- |
| **Main Goal** | Expose bottlenecks, defects, and root causes fast. | Build market confidence and share strategic progress. |
| **Audience** | COO, Operations, Maintenance, Supply Chain, HR. | Investors, analysts, and public media. |
| **Golden Rule** | **Brutal honesty** and full quarantine error exposure. | **Glossy external PDFs never prove good internal BI**—always audit the real numbers behind them. |

---

## 6. Visual Ethics: Edward Tufte's Lie Factor (1983)

**Tufte's Lie Factor** measures visual dishonesty by comparing how big a change *looks* in a chart to how big it *actually is* in the data:

$$\text{Lie Factor} = \frac{\text{Size of Effect Shown in Graphic}}{\text{Size of Effect in Data}}$$

* **Honest Range:** **`0.95 to 1.05`** (visual proportions match the real numbers).
* Values far above `1.05` (exaggeration) or below `0.95` (shrinking) mean **visual distortion**.

### Worked Audit Example (Truncated Bar Chart)
* **Real Data Change:** A rate rises from `35.0%` to `39.6%` → relative increase = `+13%`.
* **Visual Bar Change (Y-axis starts at `34%`):** Bar height jumps from `1.0` unit (`35 − 34`) to `5.6` units (`39.6 − 34`) → visual increase = `+460%` (nearly 5× taller).
* **Lie Factor:** **`460% ÷ 13% = 35.4`** — severe visual deception.

---

## 7. Visual & Structural Manipulation ("Hall of Shame")

Charts mislead in **two main ways**: lying with **geometry** or lying with **data structure**.

### 7.1 Geometry Lies
1. **3D Perspective Pie Chart:** Tilting a 3D pie puts a smaller slice (e.g., `19.5%`) in front so it looks *bigger* than a larger slice (`21.2%`) in the back.
2. **Truncated Y-Axis on Bar Charts:** Starting bar charts above zero turns small real differences into dramatic visual jumps.
3. **Inverted Y-Axis:** Putting `0` at the *top* of the Y-axis makes a sharp *rise* in negative counts (like accidents or deaths) look like a *drop* at first glance.

### 7.2 Structural Lies
1. **Non-Chronological X-Axis Sorting:** Sorting daily bars from highest to lowest instead of by date (e.g., April 28 before April 27) creates a fake downward trend.
2. **Cumulative All-Time Curves Without Scale:** Plotting cumulative all-time totals guarantees an upward curve **even when discrete quarterly or monthly sales are flat or falling**. Always check **Cumulative** vs. **Discrete Period** figures.

### The 3-Point Executive Chart Audit
Always check three things before trusting any chart:
1. **Exact Time Period:** Complete date range? Discrete period or cumulative?
2. **Metric Definition:** Standard reported metric or *"Adjusted / Normalized"*?
3. **Axis Scale & Sorting:** Zero baseline on bars? Normal Y-axis direction? Strict chronological X-axis?

---

## 8. Five Analytical & Storytelling Traps

Even with honest axes, narratives can still mislead through five common traps:

| # | Trap | How It Misleads | Simple Example |
| :-: | :--- | :--- | :--- |
| **1** | **Correlation ≠ Causation** | Assuming two linked trends mean one causes the other while ignoring hidden **confounders**. | Blaming the Night Shift for defects when the real cause is uncertified temporary staff working at night. |
| **2** | **Cherry-Picking & Non-GAAP Spin** | Choosing flattering start dates or *"Adjusted"* metrics that quietly exclude recurring real costs. | Starting a growth chart right after a one-time dip, or hiding regular scrap losses as "one-off adjustments." |
| **3** | **Simpson's Paradox** | A trend seen in the **overall total reverses** when split into subgroups. | Overall plant performance looks up while an individual core line is collapsing (or every subgroup drops while mix shifts toward a higher-scoring group). |
| **4** | **Framing Effect** *(Tversky & Kahneman)* | Identical math triggers different reactions depending on wording. | *"92% success"* sounds comfortable, while *"8% failure costing €100k"* triggers action. |
| **5** | **Hiding Data Limits** | Showing clean charts while hiding missing rows, assumptions, or quarantined errors. | Presenting a clean cost slide without mentioning that 18% of branch files failed to load. |

---

## 9. Ethics in Action & The Ethical BI Storyteller's Code

### Same Data, Two Stories (Counter-Metrics Matter)
Suppose Q3 maintenance data shows **repair spending fell 12%**, while **repeat breakdowns rose 35%**, causing **€65,000 in net lost production**:
* **Misleading:** *"Maintenance Success: We Cut Repair Spending by 12%!"* (cherry-picks cost cut, hides breakdown surge and net loss).
* **Honest:** *"Short-Term Maintenance Cuts (−12%) Triggered +35% Repeat Breakdowns — Net Loss of €65k."* (pairs cost with reliability counter-metric and recommends restoring preventive checks).

### The 4-Rule Ethical BI Storyteller's Code
1. **Research Your Audience First:** Beat the Curse of Knowledge—state baselines and financial stakes upfront.
2. **Lead with the Answer:** Use Minto's Pyramid (SCQA) and *What? → So What? → Now What?*
3. **Protect Visual & Structural Truth:** Zero baselines on bars, chronological sorting, clear discrete vs. cumulative labels, Lie Factor near `1.0`.
4. **Show Counter-Metrics & Limits:** Always pair cost/speed gains with quality/reliability metrics and expose Quarantine logs.

---

## 10. Key Terms

* **Exploratory vs. Explanatory BI:** User-driven monitoring dashboards vs. presenter-driven decision stories.
* **5-Step Ladder:** Data → Information → Insight → Narrative → Decision.
* **Brent Dykes' Three Pillars:** Data + Visuals (*Enlighten*), Narrative + Visuals (*Engage*), Data + Narrative (*Explain*), All 3 (*Change*).
* **Curse of Knowledge:** Expert bias causing analysts to skip basic context and baselines.
* **Analyst's Trap vs. Minto Pyramid (SCQA) & What → So What → Now What.**
* **Tufte's Lie Factor:** `Visual Effect ÷ Data Effect` (honest range: `0.95 – 1.05`).
* **3-Point Executive Chart Audit:** Exact Time Period, Metric Definition, Axis Scale & Sorting.
* **Five Analytical Traps:** Correlation ≠ Causation, Cherry-Picking / Non-GAAP Spin, Simpson's Paradox, Framing Effect, Hiding Data Limits.
* **Ethical BI Storyteller's Code.**

---

## 11. Check Your Understanding

1. **Exploratory vs. Explanatory & Dykes:** Why is opening a boardroom pitch with an interactive 14-slicer dashboard a mistake? Use *Brent Dykes' Three Pillars* and *Minto's Pyramid* to explain how to fix it.
2. **Lie Factor:** Warranty claims rise from `10%` to `12%` (`+20%` real increase). A bar chart starts at `9%`, making the bar jump `3×` taller (`+200%` visual increase). Find the Lie Factor and judge if it is honest.
3. **3-Point Audit:** A slide shows an all-time cumulative sales chart with no Y-axis ticks while quarterly sales have dropped for 3 quarters. How does the **3-Point Executive Chart Audit** catch this?
4. **Analytical Traps:** Name the trap in each case: (a) Saying *"95% safe shifts"* instead of *"15 unsafe shifts"*; (b) Overall margin rises even though every single division's margin fell; (c) Reporting *"14% lower maintenance cost"* while hiding `+40%` unplanned downtime.
5. **Internal BI vs. External IR:** How do the main goal and golden rule of Internal Operational BI differ from External Corporate IR/PR?
