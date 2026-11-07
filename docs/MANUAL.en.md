# Chipwar2026 — Player's Manual

> The semiconductor business is a capital-and-technology marathon with no finish line. Build capacity to grow; fall behind and risk extinction.

## 1. Objective and starting a game

Chipwar2026 simulates the global semiconductor foundry industry from 1987 through 2030. You lead a pure-play foundry and compete through process R&D, capital allocation, fab construction, and customer relationships.

- **Final score:** Your company's market capitalization at the end of 2030 determines its standing.
- **Playable companies:** TSMC, UMC, Chartered Semiconductor, Samsung, GlobalFoundries, SMIC, Intel Foundry, and the fictional Apex Foundry. Each starts in a different year with different cash, technologies, fabs, and advantages. Your chosen company is removed from the rival list; if you do not choose TSMC, TSMC becomes a major rival.
- **Historical constraints:** Non-TSMC companies have scenario-specific disadvantages. UMC faces weaker deal-winning power and higher advanced R&D costs, plus a 2018 decision about investing below 12nm. Samsung faces customer conflicts with major chip designers, slower trust growth, and memory-cycle cash shocks. GlobalFoundries starts with inherited debt and legacy-fab costs, plus a 2018 decision about continuing 7nm. SMIC faces higher R&D costs, no EUV access from 2019, and restrictions affecting advanced US customers from 2021. Intel Foundry has a costly IDM structure, substantial opening debt, and customer hesitation.
- **Start:** Run `python3 -m chipwar`. Choose a company with `--company umc`; use English event text with `--lang en`.

## 2. The quarterly loop

Each turn represents one quarter (Q1–Q4).

1. **New offers and events:** Customers issue contract offers; unaccepted offers expire at the end of the quarter. Historical or random events may require a decision before play can continue.
2. **Management decisions:** Accept contracts, invest in R&D, build fabs, borrow, issue bonds, launch an IPO, or raise additional equity. Actions can be taken in any order and multiple times, subject to available funds and rules.
3. **Quarter-end settlement:**
   - Contract commitments are served first. Shortfalls trigger penalties and reduce trust and customer relationships.
   - Remaining output is sold on the spot market at a discount, limited by remaining market demand. Unsold capacity sits idle.
   - Fab operating expenses, payroll, interest, and due principal are paid. New fabs depreciate over 20 quarters.
   - Yield improves automatically through a learning curve.
   - Listed companies distribute 40% of quarterly profit as dividends.

## 3. Contracts, demand, and trust

- **Customer segments:** Leading-edge customers require your most advanced process; mature customers order on older nodes.
- **Contracts:** Each contract specifies wafers per quarter, price per wafer, and a term of 4–8 quarters. The price is fixed when signed.
- **Finite demand:** Global demand exists separately for each process node and is shared among you and your rivals. Building more fabs does not create more customer demand.
- **Oversupply:** When your capacity exceeds the demand available to you at a node, spot and new-contract prices are reduced. Watch the oversupply warning before expanding.
- **Company trust (0–100):** Higher trust improves your chance of winning contracts against rivals. On-time delivery increases trust; short delivery reduces it sharply.
- **Customer relationship (♥ 0–100):** Each customer has a separate relationship score. Reliable delivery improves it; shortfalls damage it. If you short-deliver the same contract for two consecutive quarters, the customer cancels its remaining term and will not offer you another contract for eight quarters.
- **Overbooking:** The game permits accepting contracts beyond current capacity, but flags the projected shortfall and penalty and asks for confirmation. Capacity under construction cannot deliver until the fab is complete.
- **Deal competition:** The offers panel summarizes contracts won and those taken by competitors.
- **Difficulty:** Easy, Normal, and Hard are available when starting a game. Hard increases competitive pressure and price wars while reducing starting resources.

## 4. R&D and fab construction

- **Technology tree:** The tree contains 48 technologies: 19 process generations from 2µm to 2nm, plus enabling milestones, wafer sizes, process modules, lithography, and packaging technologies. Prerequisites must be completed first; for example, 5nm requires 7nm and EUV.
- **Choose your research:** Several technologies may be available at once. You choose where to invest. The Suggested marker identifies a relatively inexpensive step toward the next process node. In the technology tree, ✓ means completed, ◆ means available, and 🔒 means locked; missing prerequisites are shown.
- **Technology effects:** Process nodes unlock fab options. Other technologies can improve the starting yield of new fabs, increase leading-node pricing (up to 10%), reduce fab construction cost, or increase trust.
- **Historical timing:** Research before the technology's historical year costs more: the game applies a 30% premium per year early. Research after the historical year becomes cheaper by 5% per year, down to a 50% floor.
- **Construction time:** A new fab takes 4–8 quarters to complete. It consumes cash during construction but produces nothing until operational.
- **Yield ramp:** A new fab starts at its node's initial yield and improves each quarter, up to 95%. Events may also improve or damage yield.
- **Node price erosion:** Wafer prices decline over time at each node, to a floor of roughly 45% of launch price. Relying only on older fabs is not a sustainable strategy.

## 5. Finance

- **Bank loans:** Available without listing. Credit is approximately 80% of book equity, subject to a minimum of 50 (game currency units). Principal and interest amortize over 12 quarters. Higher leverage raises the interest rate.
- **IPO:** Requires at least three profitable quarters among the latest four. An IPO can issue up to 30% new shares. The share price receives a temporary post-listing boost.
- **Corporate bonds:** Available to listed companies. They are slightly cheaper than bank loans, mature after 20 quarters, and repay principal at maturity.
- **Secondary offering:** Listed companies can issue up to 15% additional equity per offering, with a four-quarter cooldown. It dilutes your ownership and temporarily weighs on the share price.
- **Share price:** Valuation is based on book equity and trailing-four-quarter profit, adjusted by market sentiment.

## 6. Competitors

- **Rivals:** The simulation includes UMC, Chartered Semiconductor, Samsung, GlobalFoundries, SMIC, and Intel Foundry, except when one is the player's company. Rivals advance through process generations according to historical milestones; some have technology limits or leave the market in specific years.
- **Node leadership:** If you are the only company with a given node, you receive all demand allocated to that node.
- **Bidding and pricing:** Once rivals catch up, contract wins are allocated according to trust and competitive strength. Each additional rival at a node reduces wafer prices by approximately 2%.
- **Falling behind:** If a rival leads you technologically, leading-edge customers are more likely to choose that rival.
- **Warnings:** The event log flags a rival's process launch when it moves ahead of you.

## 7. Historical and random events

Historical turning points include Intel's 1988 audit, the 1997 Asian financial crisis, the 1999 Jiji earthquake, the 2001 dot-com bust, the 2008 global financial crisis, overseas fab investment in 2020, and the 2023 AI boom. Random events include equipment delays, power outages, chemical shortages, patent disputes, talent poaching, and duplicate customer orders.

Every event has at least one option that does not require a minimum cash balance, although the no-cost option usually carries another trade-off, such as reduced trust, demand, or yield. Events dated 2026 onward are scenario projections, not real-world forecasts.

## 8. Bankruptcy

If cash falls below zero, the company automatically takes an emergency loan at a high interest rate when sufficient bank credit remains; trust is also reduced. If available credit cannot cover the shortfall for **two consecutive quarters**, the company goes bankrupt and the game ends.

## 9. Management principles

1. **Preserve liquidity.** Semiconductor markets are cyclical. Keep enough cash to survive downturns, construction, and unexpected events.
2. **Do not let technology fall behind.** Leading-edge customers may switch to a more advanced rival. Fund R&D, but avoid paying excessive premiums to move too far ahead of history.
3. **Build for demand, not vanity.** Check capacity, allocated demand, and oversupply before starting a fab.
4. **Deliver before overcommitting.** Penalties and damaged trust from short delivery can cost more than idle capacity.
5. **Invest through downturns selectively.** A well-funded company may gain ground when competitors freeze spending, but only if it can survive the downturn.

---

*This manual describes the current game rules. Where a rule or value changes in the implementation, the game code and data are authoritative.*
