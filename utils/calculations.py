"""
CollegeNest Planner - Core Calculation Functions
All monetary values in USD. Rates as decimals (e.g., 0.05 for 5%).
"""

import numpy as np
from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# Cost projections
# ---------------------------------------------------------------------------

def calculate_future_college_cost(
    present_cost: float,
    years_until_needed: float,
    college_inflation_rate: float,
) -> float:
    """Single year future cost inflated from today."""
    if years_until_needed < 0:
        years_until_needed = 0
    return present_cost * (1 + college_inflation_rate) ** years_until_needed


def calculate_total_inflated_college_cost(
    annual_cost_today: float,
    years_until_college: float,
    years_in_college: int,
    college_inflation_rate: float,
) -> float:
    """
    Sum of inflated annual costs across all college years.
    Year 1 inflated by years_until_college,
    Year 2 by years_until_college+1, etc.
    """
    if years_until_college < 0:
        years_until_college = 0
    total = 0.0
    for yr in range(years_in_college):
        total += calculate_future_college_cost(
            annual_cost_today, years_until_college + yr, college_inflation_rate
        )
    return total


# ---------------------------------------------------------------------------
# Future value helpers
# ---------------------------------------------------------------------------

def calculate_future_value_lump_sum(
    present_value: float,
    annual_return: float,
    years: float,
) -> float:
    """FV of a lump sum over given years."""
    if years <= 0:
        return present_value
    monthly_return = annual_return / 12
    months = years * 12
    if monthly_return == 0:
        return present_value
    return present_value * (1 + monthly_return) ** months


def calculate_future_value_monthly_contributions(
    monthly_contribution: float,
    annual_return: float,
    years: float,
) -> float:
    """FV of equal monthly contributions over given years."""
    if years <= 0:
        return 0.0
    monthly_return = annual_return / 12
    months = years * 12
    if monthly_return == 0:
        return monthly_contribution * months
    return monthly_contribution * (((1 + monthly_return) ** months - 1) / monthly_return)


def calculate_future_value_growing_contributions(
    monthly_contribution: float,
    annual_return: float,
    years: float,
    annual_increase_pct: float,
) -> float:
    """
    FV of monthly contributions that grow by annual_increase_pct each year.
    Falls back to flat contributions if no growth.
    """
    if annual_increase_pct == 0 or years <= 0:
        return calculate_future_value_monthly_contributions(
            monthly_contribution, annual_return, years
        )
    total = 0.0
    monthly_return = annual_return / 12
    total_months = int(years * 12)
    contrib = monthly_contribution
    for month in range(total_months):
        year_num = month // 12
        current_contrib = monthly_contribution * (1 + annual_increase_pct) ** year_num
        remaining_months = total_months - month
        if monthly_return == 0:
            total += current_contrib
        else:
            total += current_contrib * (1 + monthly_return) ** remaining_months
    return total


# ---------------------------------------------------------------------------
# Required savings
# ---------------------------------------------------------------------------

def calculate_required_monthly_savings(
    funding_gap: float,
    annual_return: float,
    years: float,
) -> float:
    """Monthly contribution needed to accumulate funding_gap over years."""
    if years <= 0:
        return funding_gap  # need it now
    monthly_return = annual_return / 12
    months = years * 12
    if monthly_return == 0:
        return funding_gap / months if months > 0 else funding_gap
    return funding_gap * monthly_return / (((1 + monthly_return) ** months - 1))


# ---------------------------------------------------------------------------
# Projected 529 / savings balance
# ---------------------------------------------------------------------------

def calculate_projected_529_balance(
    current_balance: float,
    monthly_contribution: float,
    annual_return: float,
    years: float,
    annual_contribution_increase: float = 0.0,
) -> float:
    """Projected balance at college start including growth and contributions."""
    if years < 0:
        years = 0
    fv_lump = calculate_future_value_lump_sum(current_balance, annual_return, years)
    if annual_contribution_increase > 0:
        fv_contribs = calculate_future_value_growing_contributions(
            monthly_contribution, annual_return, years, annual_contribution_increase
        )
    else:
        fv_contribs = calculate_future_value_monthly_contributions(
            monthly_contribution, annual_return, years
        )
    return fv_lump + fv_contribs


# ---------------------------------------------------------------------------
# Funding gap
# ---------------------------------------------------------------------------

def calculate_funding_gap(
    target_amount: float,
    projected_savings: float,
) -> float:
    """Positive = shortfall, negative = surplus."""
    return target_amount - projected_savings


def calculate_net_college_cost(
    total_inflated_cost: float,
    scholarship_pct: float,
    student_contribution_annual: float,
    parent_cashflow_annual: float,
    years_in_college: int,
) -> float:
    """
    Cost remaining after scholarships/grants, student contributions,
    and parent cash-flow contributions during college.
    """
    after_scholarship = total_inflated_cost * (1 - min(scholarship_pct / 100, 1.0))
    student_total = student_contribution_annual * years_in_college
    parent_total = parent_cashflow_annual * years_in_college
    net = after_scholarship - student_total - parent_total
    return max(net, 0.0)


# ---------------------------------------------------------------------------
# School scenario comparison
# ---------------------------------------------------------------------------

DEFAULT_SCHOOL_COSTS = {
    "In-State Public": {
        "tuition_fees": 11_000,
        "room_board": 12_000,
        "books_supplies": 1_200,
        "transportation": 1_000,
        "personal": 2_000,
    },
    "Out-of-State Public": {
        "tuition_fees": 28_000,
        "room_board": 13_000,
        "books_supplies": 1_200,
        "transportation": 1_000,
        "personal": 2_000,
    },
    "Private College": {
        "tuition_fees": 42_000,
        "room_board": 14_000,
        "books_supplies": 1_200,
        "transportation": 1_000,
        "personal": 2_500,
    },
    "Community College (2yr) + Public (2yr)": {
        "tuition_fees": 4_500,   # avg of cc and pub per year
        "room_board": 8_000,
        "books_supplies": 1_100,
        "transportation": 1_200,
        "personal": 2_000,
    },
}


def annual_cost_from_breakdown(breakdown: Dict[str, float]) -> float:
    return sum(breakdown.values())


def calculate_school_scenario_comparison(
    child: Dict,
    school_costs: Dict[str, Dict[str, float]],
    college_inflation_rate: float,
    scholarship_pct: float,
    student_contribution_annual: float,
    parent_cashflow_annual: float,
) -> List[Dict]:
    """
    Returns a list of dicts with scenario comparison for a single child.
    child must have: years_until_college, years_in_college, target_funding_pct
    """
    results = []
    years_until = max(child["years_until_college"], 0)
    years_in = child["years_in_college"]
    target_pct = child["target_funding_pct"] / 100

    for school_type, breakdown in school_costs.items():
        annual_today = annual_cost_from_breakdown(breakdown)
        total_inflated = calculate_total_inflated_college_cost(
            annual_today, years_until, years_in, college_inflation_rate
        )
        net_cost = calculate_net_college_cost(
            total_inflated, scholarship_pct, student_contribution_annual,
            parent_cashflow_annual, years_in
        )
        funding_target = net_cost * target_pct
        results.append({
            "School Type": school_type,
            "Annual Cost Today": annual_today,
            "Total Inflated Cost": total_inflated,
            "After Aid/Contributions": net_cost,
            "Funding Target": funding_target,
        })
    return results


# ---------------------------------------------------------------------------
# Adjustment levers
# ---------------------------------------------------------------------------

def calculate_adjustment_levers(
    current_gap: float,
    monthly_return: float,
    years_until_college: float,
    current_monthly: float,
    school_savings: Dict[str, float],
    preferred_school_cost: float,
) -> List[Dict]:
    """
    Returns a list of lever dicts showing impact on funding gap.
    school_savings maps school_type -> total_inflated_cost reduction vs preferred.
    """
    levers = []

    # Extra $100/mo
    extra_100 = calculate_future_value_monthly_contributions(100, monthly_return * 12, years_until_college)
    levers.append({
        "Lever": "Add $100/month savings",
        "Gap Reduction": extra_100,
        "Tradeoff": "Reduces monthly cash flow",
        "Difficulty": "Low",
    })

    # Extra $250/mo
    extra_250 = calculate_future_value_monthly_contributions(250, monthly_return * 12, years_until_college)
    levers.append({
        "Lever": "Add $250/month savings",
        "Gap Reduction": extra_250,
        "Tradeoff": "Moderate cash flow impact",
        "Difficulty": "Medium",
    })

    # Extra $500/mo
    extra_500 = calculate_future_value_monthly_contributions(500, monthly_return * 12, years_until_college)
    levers.append({
        "Lever": "Add $500/month savings",
        "Gap Reduction": extra_500,
        "Tradeoff": "Significant cash flow impact",
        "Difficulty": "High",
    })

    # $5k/yr student contribution (present value of 4 yrs)
    student_5k = 5_000 * 4  # rough
    levers.append({
        "Lever": "$5,000/year student contribution",
        "Gap Reduction": student_5k,
        "Tradeoff": "Student works during school",
        "Difficulty": "Medium",
    })

    # $10k/yr scholarship
    scholarship_10k = 10_000 * 4
    levers.append({
        "Lever": "Assume $10,000/year scholarship",
        "Gap Reduction": scholarship_10k,
        "Tradeoff": "Merit/need aid not guaranteed",
        "Difficulty": "Medium",
    })

    # School switch savings
    for school_type, cost in school_savings.items():
        reduction = preferred_school_cost - cost
        if reduction > 0:
            levers.append({
                "Lever": f"Switch to {school_type}",
                "Gap Reduction": reduction,
                "Tradeoff": "Limits school choices",
                "Difficulty": "High",
            })

    # Parent $500/mo during college (4 yrs)
    parent_500 = 500 * 12 * 4
    levers.append({
        "Lever": "$500/month parent contribution during college",
        "Gap Reduction": parent_500,
        "Tradeoff": "Requires income during college years",
        "Difficulty": "Medium",
    })

    return levers


# ---------------------------------------------------------------------------
# CollegeNest Score
# ---------------------------------------------------------------------------

def calculate_collegenest_score(
    children_results: List[Dict],
    emergency_fund_months: float,
    retirement_contribution: float,
    household_income: float,
    scholarship_expectation: str,
    loan_willingness: str,
    investment_return_before: float,
) -> Dict:
    """
    Score 0-100. Start at 100, subtract for risk factors.
    children_results: list of per-child dicts with projected_pct, years_until_college,
                      current_monthly, required_monthly
    """
    score = 100
    reasons = []

    # Emergency fund
    if emergency_fund_months < 3:
        score -= 15
        reasons.append("Emergency fund below 3 months")
    elif emergency_fund_months < 6:
        score -= 8
        reasons.append("Emergency fund below 6 months")

    # Retirement tradeoff
    if household_income > 0:
        ret_pct = retirement_contribution / (household_income / 12)
        if ret_pct < 0.05:
            score -= 10
            reasons.append("Retirement contribution below 5% of income")

    # Per-child scoring
    if children_results:
        avg_coverage = np.mean([c.get("projected_pct", 0) for c in children_results])
        if avg_coverage < 0.5:
            score -= 20
            reasons.append("Average projected savings below 50% of target")
        elif avg_coverage < 0.8:
            score -= 10
            reasons.append("Average projected savings below 80% of target")

        for c in children_results:
            yrs = c.get("years_until_college", 10)
            if yrs < 2:
                score -= 10
                reasons.append(f"{c.get('name','Child')} starts college in under 2 years")
            req = c.get("required_monthly", 0)
            curr = c.get("current_monthly", 0)
            if req > 0 and curr < req * 0.5:
                score -= 8
                reasons.append(f"{c.get('name','Child')} current savings well below required")

    # Aggressive assumptions
    if investment_return_before > 0.09:
        score -= 5
        reasons.append("Investment return assumption above 9% is aggressive")

    if scholarship_expectation == "Aggressive":
        score -= 5
        reasons.append("Heavy reliance on aggressive scholarship assumption")

    if loan_willingness in ("Moderate", "Flexible"):
        score -= 5
        reasons.append("Moderate to high planned loan usage")

    score = max(0, min(100, score))

    if score >= 80:
        band = "Strong / On Track"
        label = "On Track"
    elif score >= 60:
        band = "Manageable — needs monitoring"
        label = "Increase Savings"
    elif score >= 40:
        band = "Behind target"
        label = "Adjust School Cost Assumptions"
    else:
        band = "High Risk / Needs adjustment"
        label = "High Risk Gap"

    return {"score": score, "band": band, "label": label, "reasons": reasons}


# ---------------------------------------------------------------------------
# Savings plan per child
# ---------------------------------------------------------------------------

def savings_plan_for_child(
    child: Dict,
    annual_return_before: float,
    annual_return_during: float,
    college_inflation_rate: float,
    scholarship_pct: float,
    student_contribution_annual: float,
    parent_cashflow_annual: float,
    school_costs: Dict[str, Dict[str, float]],
) -> Dict:
    """
    Compute full savings plan for one child.
    child keys: name, current_age, college_start_age, years_in_college,
                current_savings, monthly_contribution, annual_increase_pct,
                target_funding_pct, preferred_school_type
    """
    years_until = max(child["college_start_age"] - child["current_age"], 0)
    years_in = child["years_in_college"]

    # Get cost breakdown
    school_key = child.get("preferred_school_type", "In-State Public")
    breakdown = school_costs.get(school_key, list(school_costs.values())[0])
    annual_today = annual_cost_from_breakdown(breakdown)

    total_inflated = calculate_total_inflated_college_cost(
        annual_today, years_until, years_in, college_inflation_rate
    )
    net_cost = calculate_net_college_cost(
        total_inflated, scholarship_pct, student_contribution_annual,
        parent_cashflow_annual, years_in
    )
    funding_target = net_cost * (child["target_funding_pct"] / 100)

    projected = calculate_projected_529_balance(
        child["current_savings"],
        child["monthly_contribution"],
        annual_return_before,
        years_until,
        child.get("annual_increase_pct", 0.0) / 100,
    )

    gap = calculate_funding_gap(funding_target, projected)
    required_monthly = calculate_required_monthly_savings(
        max(gap, 0), annual_return_before, years_until
    ) if gap > 0 else 0.0

    additional_needed = max(required_monthly - child["monthly_contribution"], 0)
    projected_pct = projected / funding_target if funding_target > 0 else 1.0

    # On-track status
    pct = projected_pct
    if pct >= 1.20:
        status = "Overfunded / Review Target"
    elif pct >= 0.95:
        status = "On Track"
    elif pct >= 0.80:
        status = "Slightly Behind"
    elif pct >= 0.50:
        status = "Behind"
    else:
        status = "Severely Underfunded"

    return {
        "name": child["name"],
        "years_until_college": years_until,
        "years_in_college": years_in,
        "total_inflated_cost": total_inflated,
        "net_cost": net_cost,
        "funding_target": funding_target,
        "projected_savings": projected,
        "funding_gap": gap,
        "required_monthly": required_monthly,
        "current_monthly": child["monthly_contribution"],
        "additional_needed": additional_needed,
        "projected_pct": projected_pct,
        "status": status,
        "school_type": school_key,
    }


# ---------------------------------------------------------------------------
# Markdown report
# ---------------------------------------------------------------------------

def generate_markdown_report(
    family: Dict,
    children: List[Dict],
    savings_results: List[Dict],
    score_result: Dict,
    school_costs: Dict,
) -> str:
    lines = []
    lines.append("# CollegeNest Planner — Summary Report\n")
    lines.append(
        "> **Disclaimer:** This tool is for educational planning purposes only and does "
        "not constitute financial, tax, college admissions, financial aid, or investment advice.\n"
    )
    lines.append(f"**Generated:** See app for date\n")

    lines.append("\n## Family Assumptions\n")
    lines.append(f"- Household annual income: ${family.get('gross_income', 0):,.0f}")
    lines.append(f"- College cost inflation: {family.get('college_inflation', 5):.1f}%")
    lines.append(f"- Investment return (before college): {family.get('return_before', 6):.1f}%")
    lines.append(f"- Investment return (during college): {family.get('return_during', 3):.1f}%")
    lines.append(f"- Scholarship/grant assumption: {family.get('scholarship_pct', 0):.1f}%")
    lines.append(f"- Student contribution/year: ${family.get('student_contribution', 0):,.0f}")
    lines.append(f"- Parent cash-flow contribution/year during college: ${family.get('parent_cashflow', 0):,.0f}")
    lines.append(f"- Number of children: {family.get('num_children', len(children))}")

    lines.append("\n## Children Summary\n")
    for child in children:
        lines.append(f"### {child['name']}")
        lines.append(f"- Current age: {child['current_age']}")
        lines.append(f"- College start age: {child['college_start_age']}")
        lines.append(f"- Years in college: {child['years_in_college']}")
        lines.append(f"- Preferred school type: {child.get('preferred_school_type', 'N/A')}")
        lines.append(f"- Target funding: {child['target_funding_pct']}%")
        lines.append(f"- Current savings: ${child['current_savings']:,.0f}")
        lines.append(f"- Monthly contribution: ${child['monthly_contribution']:,.0f}")

    lines.append("\n## Savings Plan Results\n")
    total_gap = 0
    total_curr_monthly = 0
    total_req_monthly = 0
    for r in savings_results:
        total_gap += max(r["funding_gap"], 0)
        total_curr_monthly += r["current_monthly"]
        total_req_monthly += r["required_monthly"]
        lines.append(f"### {r['name']}")
        lines.append(f"- School type: {r['school_type']}")
        lines.append(f"- Total inflated college cost: ${r['total_inflated_cost']:,.0f}")
        lines.append(f"- Funding target: ${r['funding_target']:,.0f}")
        lines.append(f"- Projected savings at college start: ${r['projected_savings']:,.0f}")
        lines.append(f"- Funding gap: ${r['funding_gap']:,.0f}")
        lines.append(f"- Status: **{r['status']}**")
        lines.append(f"- Required monthly savings: ${r['required_monthly']:,.0f}")
        lines.append(f"- Additional monthly needed: ${r['additional_needed']:,.0f}")

    lines.append("\n## Overall Summary\n")
    lines.append(f"- Total funding gap: ${total_gap:,.0f}")
    lines.append(f"- Current total monthly savings: ${total_curr_monthly:,.0f}")
    lines.append(f"- Required total monthly savings: ${total_req_monthly:,.0f}")
    lines.append(f"- Additional monthly savings needed: ${max(total_req_monthly - total_curr_monthly, 0):,.0f}")

    lines.append("\n## CollegeNest Score\n")
    lines.append(f"**Score: {score_result['score']}/100 — {score_result['band']}**\n")
    lines.append(f"**Recommendation: {score_result['label']}**\n")
    if score_result["reasons"]:
        lines.append("\nRisk factors identified:")
        for r in score_result["reasons"]:
            lines.append(f"- {r}")

    lines.append("\n---")
    lines.append(
        "\n*This tool is for educational planning purposes only and does not constitute "
        "financial, tax, college admissions, financial aid, or investment advice.*"
    )
    return "\n".join(lines)
