# Tableau Public — Build Guide (start → published link)

Follow top to bottom. You'll end with a **public.tableau.com** link showing a
4-panel dashboard: **Sector Growth (line) · Risk vs Return (scatter) ·
Correlation Heatmap · Sector Scorecard (table)**.

Everything uses 3 ready-made files in this `tableau/` folder — **no joins, no
formulas needed**:
- `sector_growth_weekly.csv`  → columns: Date, Sector, Index
- `sector_summary.csv`        → columns: Sector, Return_Pct, Volatility_Pct, Return_Per_Risk, Best_Ticker, Best_Pct, Worst_Ticker, Worst_Pct
- `sector_correlation.csv`    → columns: sector_a, sector_b, corr

---

## STEP 0 — Install Tableau Public (free)
1. Go to **public.tableau.com/en-us/s/download**.
2. Download **Tableau Public** for Windows and install it (free, no license).
   - ⚠️ This is *Tableau Public Desktop*, different from paid Tableau Desktop.
     Tableau Public can **only save to the web** — that's exactly how you get a
     shareable link.

## STEP 1 — Open the data
1. Launch Tableau Public.
2. Left side, under **Connect → To a File**, click **Text file**.
3. Browse to `nse-sector-dashboard/tableau/` and open **`sector_growth_weekly.csv`**.
4. You'll land on the **Data Source** tab and see the table. Check field types:
   - `Date` should have a **calendar/date** icon. `Sector` = **Abc** (text).
     `Index` = **#** (number). If `Date` isn't a date, click its icon → **Date**.

We'll add the other two files as we need them (each is its own data source — no joins).

---

## STEP 2 — Sheet 1: "Sector Growth" (line chart)
Bottom-left, click the **Sheet 1** tab (or the "New Worksheet" icon).

1. Make sure the active data source (top-left Data pane) is **sector_growth_weekly**.
2. Drag **Date** onto the **Columns** shelf (top).
   - It shows as `YEAR(Date)`. Click the small **dropdown arrow** on that pill →
     in the **lower group** of the menu (these make the pill **green**), click
     **Day**. The pill now reads `DAY(Date)` and is green (continuous).
3. Drag **Index** onto the **Rows** shelf.
   - Click its dropdown → **Measure → Average** (pill reads `AVG(Index)`).
4. Drag **Sector** onto **Color** (on the **Marks** card, middle-left).
   - You now have **5 lines**, one per sector, all starting at 100.
5. (Optional baseline) Top-left switch to the **Analytics** tab → drag
   **Constant Line** onto the view → choose **Value = 100**.
6. Double-click the sheet tab at the bottom → rename it **Sector Growth**.
7. Click the chart title → edit to: *"Growth of ₹100 invested, by sector (rebased to 100 at Jan 2023)"*.

✅ You should see Auto climbing to ~260, Pharma ~167, the rest clustered 130–142.

---

## STEP 3 — Sheet 2: "Risk vs Return" (scatter)
1. Add the data: menu **Data → New Data Source → Text file →** open
   **`sector_summary.csv`**.
2. Bottom bar → click the **New Worksheet** icon.
3. In the Data pane (top-left) click **sector_summary** to make it active.
4. Drag **Volatility Pct** → **Columns**.  (pill: `SUM(Volatility Pct)`)
5. Drag **Return Pct** → **Rows**.  (pill: `SUM(Return Pct)`)
   - Right now it's a single dot — that's expected.
6. Drag **Sector** → **Detail** (on the Marks card). Now you have **5 dots**.
7. Drag **Sector** → **Color**, and drag **Sector** → **Label**.
8. On the Marks card, set the mark type dropdown to **Circle**, then click
   **Size** and enlarge the dots.
9. Rename the sheet **Risk vs Return**.
10. Title: *"Risk vs Return — x = annualized volatility, y = 3-yr return"*.

✅ Auto sits top-right (high return, high risk); FMCG bottom-left (low/low).

---

## STEP 4 — Sheet 3: "Correlation Heatmap"
1. Menu **Data → New Data Source → Text file →** open **`sector_correlation.csv`**.
2. **New Worksheet** → make **sector_correlation** the active data source.
3. Drag **Sector A** → **Rows**.
4. Drag **Sector B** → **Columns**.
5. On the Marks card, change the mark type dropdown to **Square**.
6. Drag **Corr** → **Color**.
7. Click the **Color** legend (right side) → **Edit Colors** →
   - Palette: **Red-Green Diverging** → tick **Reversed** so **low corr = green**
     (good diversification), **high corr = red**. Click OK.
8. Drag **Corr** → **Label** so each cell prints its number.
   - To show 2 decimals: right-click the `SUM(Corr)` pill on the **Label** shelf →
     **Format** → under **Default → Numbers** choose **Number (Custom), 2 decimals**.
9. Click **Size** on the Marks card → enlarge the squares so it fills the space.
10. Rename the sheet **Correlation Heatmap**.

✅ The Banking/IT cell (0.16) is the greenest; Auto/FMCG (0.64) is reddish.

---

## STEP 5 — Sheet 4: "Sector Scorecard" (table)
1. **New Worksheet** → active data source = **sector_summary**.
2. Drag **Sector** → **Rows**.
3. Drag **Measure Names** (bottom of the Data pane) → **Columns**.
4. Drag **Measure Values** → **Text** (on the Marks card).
5. A **Measure Values** card appears (lower-left). Keep only these four —
   drag any others off the card, and drag these on if missing, in this order:
   **Return Pct, Volatility Pct, Best Pct, Worst Pct**.
6. Drag **Best Ticker** and **Worst Ticker** → **Tooltip** (so hovering a row
   shows which stock was best/worst).
7. Sort: hover the **Sector** header → click the **sort-descending** icon, sorted
   by **Return Pct**.
8. Rename the sheet **Sector Scorecard**.

✅ A tidy 5-row table; hover a row to see the best/worst tickers.

---

## STEP 6 — Build the Dashboard
1. Bottom bar → click the **New Dashboard** icon (grid icon, next to New Worksheet).
2. Left panel **Size** → pick **Automatic**, or a fixed **1200 × 900**.
3. From the **Sheets** list (left), drag onto the canvas in this layout:
   - **Sector Growth** across the **top** (full width).
   - **Risk vs Return** (left) and **Correlation Heatmap** (right) in a **middle row**.
   - **Sector Scorecard** across the **bottom**.
4. Add a title: from **Objects** (bottom-left) drag a **Text** box to the very top →
   type *"Indian Market Sector Performance — FY2023–2026"*. Make it large/bold.
5. Add the honest data note: drag another **Text** box to the bottom →
   *"Data: Yahoo Finance via yfinance, split/dividend-adjusted daily closes,
   2023-01-02 → 2025-12-31. Tata Motors excluded (data unavailable on Yahoo) —
   analysis covers 19 of 20 target tickers; Auto averaged over 3 constituents."*
6. Tidy up: drag the shared **Sector** color legend to a corner; delete duplicate
   legends; resize panels so nothing is cramped.

---

## STEP 7 — Publish and GET YOUR LINK
1. Menu **File → Save to Tableau Public As…**
2. It asks you to **sign in** — click **Create one now** and make a **free Tableau
   Public account** (email + password you choose). *(You must do this part — it's
   your account.)*
3. Name the workbook: **Indian Market Sector Performance Dashboard** → **Save**.
4. It uploads, then your browser opens the **published viz on public.tableau.com**.
5. **That page's URL is your shareable link** — copy it. It looks like
   `https://public.tableau.com/app/profile/<you>/viz/<name>/Dashboard1`.
6. On that page, click **Edit Details** to add a short description; make sure the
   viz is set so **anyone can view** (Tableau Public viz are public by default).

---

## STEP 8 — Final checklist (nothing left)
- [ ] All 4 panels visible and readable on the dashboard.
- [ ] Title + data note (with the Tata Motors caveat) present.
- [ ] Link opens in a private/incognito window (confirms it's truly public).
- [ ] Put the link + your GitHub repo link on your resume / portfolio.
- [ ] (Later) Rewrite `outputs/INSIGHTS.md` in your own words for interviews.

**Sanity-check numbers** (yours should match): Auto **+161.5%**, Pharma **+67.2%**,
Banking **+42.4%**, IT **+34.6%**, FMCG **+29.4%**; lowest volatility FMCG
**18.4%**; least-correlated pair **Banking–IT = 0.16**.
