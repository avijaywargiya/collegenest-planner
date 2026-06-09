# CollegeNest Planner

**Estimate future college costs and build a practical savings plan for each child.**

> **Disclaimer:** This tool is for educational planning purposes only and does not constitute financial, tax, college admissions, financial aid, or investment advice.

---

## What It Does

CollegeNest Planner is a local Streamlit web app that helps families:

- Estimate how much college will cost by the time each child enrolls (inflated forward)
- Compare four school-type cost scenarios (in-state public, out-of-state, private, community college + transfer)
- Calculate the monthly savings needed to reach each child's funding target
- Identify the funding gap and explore adjustment levers
- Plan 529 / education savings account contributions
- Generate a CollegeNest Score and plain-English recommendations
- Export results as CSV and a Markdown report

---

## Installation

```bash
pip install -r requirements.txt
```

## Running Locally

```bash
streamlit run app.py
```

Open your browser to `http://localhost:8501`.

---

## App Modules

| Tab | Purpose |
|-----|---------|
| 1 · Family Profile | Household income, expenses, retirement, risk preference, planning assumptions |
| 2 · Children & College | Per-child inputs: age, college timeline, savings, target funding, school preference |
| 3 · Cost Scenarios | Side-by-side comparison of all school types with editable cost assumptions |
| 4 · Savings Plan | Monthly savings required, funding gap, on-track status, projection chart |
| 5 · Funding Gap Analyzer | Adjustment levers: savings increase, loans, student work, scholarships, school switch |
| 6 · 529 Planner | 529 balance projection, required contribution, extra contribution impact table |
| 7 · Summary Report | CollegeNest Score, full summary, CSV/Markdown export |

---

## Key Assumptions

- **College cost inflation** default: 5% annually (historically ~5–6%)
- **Investment return before college** default: 6% annually
- **Investment return during college** default: 3% annually (conservative drawdown phase)
- **College year inflation:** Each year of college is inflated separately — freshman year to start year, sophomore to start+1, etc.
- **Monthly compounding** is used for all future value calculations
- **Contributions** are assumed to be made at the start of each month
- **Scholarships** reduce total inflated cost as a percentage
- **Student and parent contributions** during college reduce the amount to be funded from savings

---

## CollegeNest Score

The score runs from 0 to 100 and starts at 100, with deductions for:

| Risk Factor | Deduction |
|-------------|-----------|
| Emergency fund below 3 months | −15 |
| Emergency fund 3–6 months | −8 |
| Retirement below 5% of income | −10 |
| Average savings coverage below 50% of target | −20 |
| Average savings coverage 50–80% | −10 |
| College starts in under 2 years | −10 per child |
| Current savings well below required | −8 per child |
| Investment return assumption above 9% | −5 |
| Aggressive scholarship reliance | −5 |
| Moderate/high loan willingness | −5 |

**Score bands:**
- 80–100: Strong / On Track
- 60–79: Manageable — needs monitoring
- 40–59: Behind target
- 0–39: High Risk / Needs adjustment

---

## Formula Reference

### Future cost
```
future_cost = present_cost × (1 + inflation_rate)^years
```

### Future value of lump sum
```
FV = PV × (1 + monthly_return)^months
```

### Future value of monthly contributions
```
FV = PMT × ((1 + r)^n − 1) / r
```

### Required monthly savings
```
PMT = gap × r / ((1 + r)^n − 1)
```

All formulas handle the 0% return edge case gracefully.

---

## Deployment to Streamlit Community Cloud

1. Push the project to a public GitHub repo
2. Visit [streamlit.io/cloud](https://streamlit.io/cloud) and connect the repo
3. Set the main file to `app.py`
4. No environment variables or secrets required

---

## Future Enhancement Ideas

- Save/load all assumptions as JSON
- State-specific 529 tax benefit notes
- School-specific cost lookup from optional CSV data file
- FAFSA / financial aid estimate module
- Merit scholarship probability model
- College overlap calendar (multiple children in college simultaneously)
- Parent retirement tradeoff module with retirement savings impact
- Grandparent contribution scenario
- Student loan repayment burden analysis
- Printable college funding year-by-year schedule
- AI-generated narrative summary
- Integration with HomeWise Planner and DebtFree Planner
- Detailed community college transfer path cost modeling

---

## License

MIT — personal and educational use.
