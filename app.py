"""
CollegeNest Planner
Estimate future college costs and build a practical savings plan for each child.
"""

import io
import math
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px

from utils.calculations import (
    DEFAULT_SCHOOL_COSTS,
    annual_cost_from_breakdown,
    calculate_future_college_cost,
    calculate_total_inflated_college_cost,
    calculate_future_value_lump_sum,
    calculate_future_value_monthly_contributions,
    calculate_projected_529_balance,
    calculate_required_monthly_savings,
    calculate_funding_gap,
    calculate_net_college_cost,
    calculate_school_scenario_comparison,
    calculate_adjustment_levers,
    calculate_collegenest_score,
    savings_plan_for_child,
    generate_markdown_report,
)

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="CollegeNest Planner",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DISCLAIMER = (
    "⚠️ **Disclaimer:** This tool is for educational planning purposes only and does not "
    "constitute financial, tax, college admissions, financial aid, or investment advice."
)

STATUS_COLORS = {
    "On Track": "🟢",
    "Slightly Behind": "🟡",
    "Behind": "🟠",
    "Severely Underfunded": "🔴",
    "Overfunded / Review Target": "🔵",
}

# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------

def init_state():
    if "children" not in st.session_state:
        st.session_state["children"] = [
            {
                "name": "Child 1",
                "current_age": 8,
                "college_start_age": 18,
                "years_in_college": 4,
                "current_savings": 20_000.0,
                "monthly_contribution": 300.0,
                "annual_increase_pct": 0.0,
                "target_funding_pct": 75,
                "preferred_school_type": "In-State Public",
                "notes": "",
            }
        ]
    if "school_costs" not in st.session_state:
        st.session_state["school_costs"] = {k: dict(v) for k, v in DEFAULT_SCHOOL_COSTS.items()}


init_state()


# ---------------------------------------------------------------------------
# Helper: fmt money
# ---------------------------------------------------------------------------

def fmt(v: float) -> str:
    return f"${v:,.0f}"


def pct(v: float) -> str:
    return f"{v:.1f}%"


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.title("🎓 CollegeNest Planner")
st.markdown("**Estimate future college costs and build a practical savings plan for each child.**")
st.info(DISCLAIMER)

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------

tabs = st.tabs([
    "1 · Family Profile",
    "2 · Children & College",
    "3 · Cost Scenarios",
    "4 · Savings Plan",
    "5 · Funding Gap",
    "6 · 529 Planner",
    "7 · Summary Report",
])


# ============================================================
# TAB 1 — Family Profile
# ============================================================

with tabs[0]:
    st.header("Family Profile")
    st.markdown(
        "_Enter your household financial context. These inputs set planning assumptions "
        "used across the app._"
    )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Household Profile")
        gross_income = st.number_input(
            "Annual gross household income ($)", min_value=0, value=120_000, step=1_000
        )
        after_tax_income = st.number_input(
            "Annual after-tax income (optional, $)", min_value=0, value=0, step=1_000,
            help="Leave 0 to skip"
        )
        monthly_essential = st.number_input(
            "Monthly essential expenses ($)", min_value=0, value=5_000, step=100
        )
        monthly_discretionary = st.number_input(
            "Monthly discretionary expenses ($)", min_value=0, value=1_500, step=100
        )
        current_college_monthly = st.number_input(
            "Current monthly savings for college ($)", min_value=0, value=300, step=50
        )
        retirement_monthly = st.number_input(
            "Current monthly retirement contribution ($)", min_value=0, value=1_000, step=50
        )
        emergency_fund = st.number_input(
            "Current emergency fund balance ($)", min_value=0, value=20_000, step=1_000
        )
        num_children = st.number_input("Number of children to plan for", min_value=1, max_value=10, value=1)
        state_residence = st.text_input("State of residence (optional)", value="")
        risk_preference = st.selectbox(
            "Risk preference", ["Conservative", "Balanced", "Aggressive"]
        )

    with col2:
        st.subheader("Planning Assumptions")
        college_inflation = st.number_input(
            "Expected annual college cost inflation (%)", min_value=0.0, max_value=15.0,
            value=5.0, step=0.1
        )
        return_before = st.number_input(
            "Expected annual investment return before college (%)",
            min_value=0.0, max_value=20.0, value=6.0, step=0.1
        )
        return_during = st.number_input(
            "Expected annual investment return during college (%)",
            min_value=0.0, max_value=15.0, value=3.0, step=0.1
        )
        general_inflation = st.number_input(
            "General inflation (%)", min_value=0.0, max_value=15.0, value=3.0, step=0.1
        )
        scholarship_pct = st.number_input(
            "Expected scholarship/grant reduction (%)", min_value=0.0, max_value=100.0,
            value=0.0, step=1.0
        )
        student_contribution = st.number_input(
            "Expected student contribution per year ($)", min_value=0, value=0, step=500
        )
        parent_cashflow = st.number_input(
            "Expected parent cash-flow contribution per year during college ($)",
            min_value=0, value=0, step=500
        )
        loan_annual = st.number_input(
            "Expected annual loan amount (optional, $)", min_value=0, value=0, step=1_000
        )
        tax_rate = st.number_input(
            "Effective tax rate estimate (optional, %)", min_value=0.0, max_value=60.0,
            value=0.0, step=1.0
        )

    # Store in session state
    st.session_state["family"] = {
        "gross_income": gross_income,
        "after_tax_income": after_tax_income,
        "monthly_essential": monthly_essential,
        "monthly_discretionary": monthly_discretionary,
        "current_college_monthly": current_college_monthly,
        "retirement_monthly": retirement_monthly,
        "emergency_fund": emergency_fund,
        "num_children": num_children,
        "state_residence": state_residence,
        "risk_preference": risk_preference,
        "college_inflation": college_inflation,
        "return_before": return_before,
        "return_during": return_during,
        "general_inflation": general_inflation,
        "scholarship_pct": scholarship_pct,
        "student_contribution": student_contribution,
        "parent_cashflow": parent_cashflow,
        "loan_annual": loan_annual,
        "tax_rate": tax_rate,
    }

    # Derived outputs
    st.divider()
    st.subheader("Household Cash Flow Snapshot")

    monthly_income = (after_tax_income if after_tax_income > 0 else gross_income * 0.75) / 12
    monthly_outflow = monthly_essential + monthly_discretionary + retirement_monthly + current_college_monthly
    available_capacity = monthly_income - monthly_outflow
    emergency_months = emergency_fund / monthly_essential if monthly_essential > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Est. Monthly Take-Home", fmt(monthly_income))
    c2.metric("Monthly Outflows", fmt(monthly_outflow))
    c3.metric("Available Capacity", fmt(max(available_capacity, 0)))
    c4.metric("Emergency Fund Months", f"{emergency_months:.1f}")

    if emergency_months < 3:
        st.warning("⚠️ Emergency fund is below 3 months of essential expenses. Consider building this before increasing college savings.")
    elif emergency_months < 6:
        st.info("ℹ️ Emergency fund is between 3–6 months. A 6-month reserve is generally recommended.")

    ret_income_pct = (retirement_monthly / (gross_income / 12) * 100) if gross_income > 0 else 0
    if ret_income_pct < 10:
        st.warning(
            f"⚠️ Your retirement contribution is {ret_income_pct:.1f}% of gross income. "
            "Many planners suggest 10–15%+ for long-term retirement security."
        )

    st.info(
        "💡 **Remember:** College planning should be balanced with retirement savings and emergency reserves. "
        "Unlike college costs, retirement generally cannot be funded with loans."
    )


# ============================================================
# TAB 2 — Children & College Inputs
# ============================================================

with tabs[1]:
    st.header("Children & College Inputs")
    st.markdown("_Enter details for each child. Click **Add Child** to add more._")

    family = st.session_state.get("family", {})

    # Add / remove children
    col_add, col_remove = st.columns([1, 1])
    with col_add:
        if st.button("➕ Add Child"):
            n = len(st.session_state["children"]) + 1
            st.session_state["children"].append({
                "name": f"Child {n}",
                "current_age": 5,
                "college_start_age": 18,
                "years_in_college": 4,
                "current_savings": 0.0,
                "monthly_contribution": 0.0,
                "annual_increase_pct": 0.0,
                "target_funding_pct": 75,
                "preferred_school_type": "In-State Public",
                "notes": "",
            })
            st.rerun()

    with col_remove:
        if len(st.session_state["children"]) > 1:
            if st.button("➖ Remove Last Child"):
                st.session_state["children"].pop()
                st.rerun()

    school_type_options = list(DEFAULT_SCHOOL_COSTS.keys()) + ["Custom"]
    target_pct_options = [25, 50, 75, 100]

    for i, child in enumerate(st.session_state["children"]):
        with st.expander(f"👤 {child['name']}", expanded=(i == 0)):
            r1c1, r1c2, r1c3 = st.columns(3)
            child["name"] = r1c1.text_input("Name", value=child["name"], key=f"name_{i}")
            child["current_age"] = r1c2.number_input(
                "Current age", min_value=0, max_value=25, value=child["current_age"], key=f"age_{i}"
            )
            child["college_start_age"] = r1c3.number_input(
                "College start age", min_value=1, max_value=30, value=child["college_start_age"], key=f"csa_{i}"
            )

            r2c1, r2c2, r2c3 = st.columns(3)
            child["years_in_college"] = r2c1.number_input(
                "Years in college", min_value=1, max_value=6, value=child["years_in_college"], key=f"yic_{i}"
            )
            child["current_savings"] = r2c2.number_input(
                "Current education savings ($)", min_value=0.0, value=float(child["current_savings"]),
                step=1_000.0, key=f"cs_{i}"
            )
            child["monthly_contribution"] = r2c3.number_input(
                "Current monthly contribution ($)", min_value=0.0, value=float(child["monthly_contribution"]),
                step=50.0, key=f"mc_{i}"
            )

            r3c1, r3c2, r3c3 = st.columns(3)
            # Store as plain percentage; divide by 100 only when passed to calculations
            child["annual_increase_pct"] = r3c1.number_input(
                "Annual contribution increase (%)", min_value=0.0, max_value=20.0,
                value=float(child.get("annual_increase_pct", 0.0)), step=0.5, key=f"aip_{i}"
            )

            target_choice = r3c2.selectbox(
                "Target funding %",
                options=target_pct_options + ["Custom"],
                index=target_pct_options.index(child["target_funding_pct"])
                if child["target_funding_pct"] in target_pct_options else len(target_pct_options),
                key=f"tfp_{i}"
            )
            if target_choice == "Custom":
                child["target_funding_pct"] = r3c3.number_input(
                    "Custom target %", min_value=1, max_value=100,
                    value=child["target_funding_pct"], key=f"ctfp_{i}"
                )
            else:
                child["target_funding_pct"] = target_choice

            school_idx = school_type_options.index(child["preferred_school_type"]) \
                if child["preferred_school_type"] in school_type_options else 0
            child["preferred_school_type"] = st.selectbox(
                "Preferred school type", options=school_type_options,
                index=school_idx, key=f"pst_{i}"
            )
            child["notes"] = st.text_input("Notes (optional)", value=child.get("notes", ""), key=f"notes_{i}")

            # Validation warnings
            years_until = child["college_start_age"] - child["current_age"]
            if child["current_age"] < 0:
                st.error("Age cannot be negative.")
            if child["college_start_age"] <= child["current_age"]:
                st.warning("⚠️ College start age should be greater than current age.")
            if years_until < 2 and years_until >= 0:
                st.warning(
                    "⚠️ College starts in under 2 years. Investment risk should likely be reduced — "
                    "consider shifting savings to lower-risk assets."
                )

    # Summary metrics
    st.divider()
    st.subheader("Children Summary")
    total_savings = sum(c["current_savings"] for c in st.session_state["children"])
    total_monthly = sum(c["monthly_contribution"] for c in st.session_state["children"])

    cols = st.columns(3)
    cols[0].metric("Total Children", len(st.session_state["children"]))
    cols[1].metric("Total Education Savings", fmt(total_savings))
    cols[2].metric("Total Monthly Education Savings", fmt(total_monthly))


# ============================================================
# TAB 3 — College Cost Scenarios
# ============================================================

with tabs[2]:
    st.header("College Cost Scenarios")
    st.markdown(
        "_Compare estimated total costs across school types. Edit default cost assumptions below._"
    )

    family = st.session_state.get("family", {
        "college_inflation": 5.0,
        "scholarship_pct": 0.0,
        "student_contribution": 0,
        "parent_cashflow": 0,
    })
    college_inflation = family["college_inflation"] / 100

    # Editable cost assumptions
    with st.expander("✏️ Edit Annual Cost Assumptions (Today's Dollars)", expanded=False):
        school_costs = st.session_state["school_costs"]
        cost_cols = st.columns(len(school_costs))
        for col, (school_name, breakdown) in zip(cost_cols, school_costs.items()):
            col.markdown(f"**{school_name}**")
            for cost_key in breakdown:
                label = cost_key.replace("_", " ").title()
                breakdown[cost_key] = col.number_input(
                    label, min_value=0, value=int(breakdown[cost_key]),
                    step=500, key=f"cost_{school_name}_{cost_key}"
                )

    # Custom school input
    with st.expander("🏫 Custom School Cost (optional)", expanded=False):
        cc1, cc2 = st.columns(2)
        custom_tuition = cc1.number_input("Annual tuition & fees ($)", min_value=0, value=0, step=500)
        custom_room = cc1.number_input("Annual room & board ($)", min_value=0, value=0, step=500)
        custom_books = cc2.number_input("Annual books & supplies ($)", min_value=0, value=500, step=100)
        custom_transport = cc2.number_input("Annual transportation ($)", min_value=0, value=500, step=100)
        custom_personal = cc2.number_input("Annual personal expenses ($)", min_value=0, value=1_000, step=100)
        if st.button("Apply Custom School"):
            st.session_state["school_costs"]["Custom"] = {
                "tuition_fees": custom_tuition,
                "room_board": custom_room,
                "books_supplies": custom_books,
                "transportation": custom_transport,
                "personal": custom_personal,
            }
            st.success("Custom school costs applied.")

    # Scenario table per child
    children = st.session_state["children"]
    if not children:
        st.info("Add children in Tab 2 to see scenarios.")
    else:
        for child in children:
            st.subheader(f"📊 {child['name']}")
            years_until = max(child["college_start_age"] - child["current_age"], 0)
            years_in = child["years_in_college"]

            rows = []
            for school_name, breakdown in st.session_state["school_costs"].items():
                annual_today = annual_cost_from_breakdown(breakdown)
                total_inflated = calculate_total_inflated_college_cost(
                    annual_today, years_until, years_in, college_inflation
                )
                net = calculate_net_college_cost(
                    total_inflated,
                    family["scholarship_pct"],
                    family["student_contribution"],
                    family["parent_cashflow"],
                    years_in,
                )
                target = net * (child["target_funding_pct"] / 100)
                rows.append({
                    "School Type": school_name,
                    "Annual Cost Today": annual_today,
                    "Total Inflated Cost": total_inflated,
                    "After Aid & Contributions": net,
                    f"Funding Target ({child['target_funding_pct']}%)": target,
                })

            df = pd.DataFrame(rows)
            df_display = df.copy()
            for col in df_display.columns[1:]:
                df_display[col] = df_display[col].apply(lambda v: f"${v:,.0f}")
            st.dataframe(df_display, use_container_width=True, hide_index=True)

            # Chart
            fig = px.bar(
                df,
                x="School Type",
                y="Total Inflated Cost",
                color="School Type",
                title=f"{child['name']} — Total Projected College Cost by School Type",
                labels={"Total Inflated Cost": "Total Cost ($)"},
                text_auto=".2s",
            )
            fig.update_layout(showlegend=False, height=300)
            st.plotly_chart(fig, use_container_width=True)

            # Plain-English
            costs = [r["Total Inflated Cost"] for r in rows]
            names = [r["School Type"] for r in rows]
            if len(costs) >= 2:
                low_idx = costs.index(min(costs))
                high_idx = costs.index(max(costs))
                diff = max(costs) - min(costs)
                preferred_cost = next(
                    (r["Total Inflated Cost"] for r in rows if r["School Type"] == child["preferred_school_type"]),
                    None
                )
                st.markdown(
                    f"- **Lowest-cost path:** {names[low_idx]} — estimated **{fmt(min(costs))}** in future dollars.\n"
                    f"- **Highest-cost path:** {names[high_idx]} — estimated **{fmt(max(costs))}** in future dollars.\n"
                    f"- The gap between highest and lowest cost paths is approximately **{fmt(diff)}**.\n"
                )
                if "Community College" in names[low_idx]:
                    st.markdown(
                        "- The community-college-transfer path materially reduces the funding need in this scenario."
                    )


# ============================================================
# TAB 4 — Savings Plan
# ============================================================

with tabs[3]:
    st.header("Savings Plan")
    st.markdown(
        "_How much should you save monthly to reach your funding targets?_"
    )

    family = st.session_state.get("family", {})
    college_inflation = family.get("college_inflation", 5.0) / 100
    return_before = family.get("return_before", 6.0) / 100
    return_during = family.get("return_during", 3.0) / 100
    scholarship_pct = family.get("scholarship_pct", 0.0)
    student_contribution = family.get("student_contribution", 0)
    parent_cashflow = family.get("parent_cashflow", 0)

    children = st.session_state["children"]
    school_costs = st.session_state["school_costs"]

    if not children:
        st.info("Add children in Tab 2 to see the savings plan.")
    else:
        results = []
        for child in children:
            r = savings_plan_for_child(
                child,
                return_before,
                return_during,
                college_inflation,
                scholarship_pct,
                student_contribution,
                parent_cashflow,
                school_costs,
            )
            results.append(r)

        st.session_state["savings_results"] = results

        # Summary cards
        total_gap = sum(max(r["funding_gap"], 0) for r in results)
        total_curr = sum(r["current_monthly"] for r in results)
        total_req = sum(r["required_monthly"] for r in results)
        total_add = sum(r["additional_needed"] for r in results)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Funding Gap", fmt(total_gap))
        c2.metric("Current Monthly Savings", fmt(total_curr))
        c3.metric("Required Monthly Savings", fmt(total_req))
        c4.metric("Additional Monthly Needed", fmt(total_add))

        # Per-child details
        for r in results:
            st.subheader(f"👤 {r['name']}")
            status_icon = STATUS_COLORS.get(r["status"], "⚪")
            st.markdown(f"**Status:** {status_icon} {r['status']}")

            mc1, mc2, mc3, mc4 = st.columns(4)
            mc1.metric("Projected Savings at College Start", fmt(r["projected_savings"]))
            mc2.metric("Funding Target", fmt(r["funding_target"]))
            mc3.metric("Funding Gap", fmt(max(r["funding_gap"], 0)))
            mc4.metric("Coverage", pct(min(r["projected_pct"] * 100, 999)))

            dc1, dc2, dc3 = st.columns(3)
            dc1.metric("Current Monthly", fmt(r["current_monthly"]))
            dc2.metric("Required Monthly", fmt(r["required_monthly"]))
            dc3.metric("Additional Needed", fmt(r["additional_needed"]))

            # Plain-English interpretation
            coverage_pct = r["projected_pct"] * 100
            if r["additional_needed"] > 0:
                st.info(
                    f"Based on your current savings and contributions, you are projected to cover "
                    f"**{coverage_pct:.0f}%** of your target for {r['name']}. "
                    f"To reach your **{children[results.index(r)]['target_funding_pct']}% funding goal**, "
                    f"you may need to increase monthly savings by approximately **{fmt(r['additional_needed'])}**."
                )
            else:
                st.success(
                    f"{r['name']} is currently projected to meet or exceed the funding target. "
                    f"Projected coverage: {coverage_pct:.0f}%."
                )

            # Projection chart
            years_until = r["years_until_college"]
            months = int(years_until * 12)
            if months > 0:
                month_range = list(range(months + 1))
                mr = return_before / 12
                balances = []
                for m in month_range:
                    lump = r["projected_savings"] / ((1 + mr) ** months) * (1 + mr) ** m if mr > 0 \
                        else (r["projected_savings"] / months * m if months > 0 else 0)
                    balances.append(lump)
                # Simplified: project linearly for chart
                proj_values = []
                cs = children[results.index(r)]["current_savings"]
                cm = children[results.index(r)]["monthly_contribution"]
                ai = children[results.index(r)].get("annual_increase_pct", 0.0) / 100
                bal = cs
                proj_values.append(bal)  # x=0 is the current balance
                for m in range(1, months + 1):
                    yr = m // 12
                    contrib = cm * (1 + ai) ** yr
                    if mr > 0:
                        bal = bal * (1 + mr) + contrib
                    else:
                        bal = bal + contrib
                    proj_values.append(bal)

                fig = go.Figure()
                x_years = [m / 12 for m in month_range]
                fig.add_trace(go.Scatter(
                    x=x_years, y=proj_values,
                    mode="lines", name="Projected Balance",
                    line=dict(color="#1f77b4", width=2)
                ))
                fig.add_hline(
                    y=r["funding_target"], line_dash="dash", line_color="green",
                    annotation_text=f"Target: {fmt(r['funding_target'])}"
                )
                fig.update_layout(
                    title=f"{r['name']} — Projected Savings Growth",
                    xaxis_title="Years from Now",
                    yaxis_title="Balance ($)",
                    height=280,
                    margin=dict(t=40, b=30),
                )
                st.plotly_chart(fig, use_container_width=True)


# ============================================================
# TAB 5 — Funding Gap Analyzer
# ============================================================

with tabs[4]:
    st.header("Funding Gap Analyzer")
    st.markdown("_What can you adjust if you are behind?_")

    family = st.session_state.get("family", {})
    savings_results = st.session_state.get("savings_results", [])

    if not savings_results:
        st.info("Complete the Savings Plan tab first to see gap analysis.")
    else:
        col_l, col_r = st.columns([1, 1])

        with col_l:
            st.subheader("Gap Levers")
            loan_willingness = st.selectbox(
                "Willingness to use student loans",
                ["None", "Limited", "Moderate", "Flexible"],
            )
            student_work = st.selectbox(
                "Willingness for student to work part-time",
                ["None", "Summer only", "Part-time during school"],
            )
            scholarship_expectation = st.selectbox(
                "Scholarship expectation",
                ["None", "Conservative ($2k–5k/yr)", "Moderate ($5k–10k/yr)", "Aggressive ($10k+/yr)"],
            )
            school_flexibility = st.selectbox(
                "School flexibility",
                [
                    "Must attend preferred school type",
                    "Open to in-state public",
                    "Open to community college transfer",
                    "Open to lower-cost options",
                ],
            )
            extra_parent = st.number_input(
                "Additional parent cash-flow contribution during college ($/year)", min_value=0, value=0, step=500
            )

        with col_r:
            st.subheader("Select Child")
            child_names = [r["name"] for r in savings_results]
            selected_name = st.selectbox("Child", child_names)

        result = next((r for r in savings_results if r["name"] == selected_name), savings_results[0])
        gap = max(result["funding_gap"], 0)
        years_until = max(result["years_until_college"], 0.1)
        mr = family.get("return_before", 6.0) / 100 / 12

        st.divider()
        if gap == 0:
            st.success(f"No funding gap for {selected_name}. Currently projected to meet or exceed target.")
        else:
            st.metric("Current Funding Gap", fmt(gap))

            # Build levers
            school_costs = st.session_state["school_costs"]
            preferred_key = next(
                (c["preferred_school_type"] for c in st.session_state["children"] if c["name"] == selected_name),
                "In-State Public"
            )
            preferred_cost_total = next(
                (r["total_inflated_cost"] for r in savings_results if r["name"] == selected_name),
                0
            )

            # School switch savings
            child_data = next(
                (c for c in st.session_state["children"] if c["name"] == selected_name),
                st.session_state["children"][0]
            )
            years_in = child_data["years_in_college"]
            ci = family.get("college_inflation", 5.0) / 100
            school_alternative_costs = {}
            for sname, breakdown in school_costs.items():
                if sname != preferred_key:
                    alt_total = calculate_total_inflated_college_cost(
                        annual_cost_from_breakdown(breakdown), years_until, years_in, ci
                    )
                    school_alternative_costs[sname] = alt_total

            levers = calculate_adjustment_levers(
                gap, mr, years_until,
                result["current_monthly"],
                school_alternative_costs,
                preferred_cost_total,
            )

            # Scholarship adjustment
            sch_map = {
                "Conservative ($2k–5k/yr)": 3_500 * years_in,
                "Moderate ($5k–10k/yr)": 7_500 * years_in,
                "Aggressive ($10k+/yr)": 12_000 * years_in,
            }
            if scholarship_expectation in sch_map:
                sch_reduction = sch_map[scholarship_expectation]
                levers.append({
                    "Lever": f"Scholarship assumption ({scholarship_expectation})",
                    "Gap Reduction": sch_reduction,
                    "Tradeoff": "Merit/need aid is not guaranteed",
                    "Difficulty": "Medium",
                })

            # Student work
            work_map = {
                "Summer only": 3_000 * years_in,
                "Part-time during school": 6_000 * years_in,
            }
            if student_work in work_map:
                levers.append({
                    "Lever": f"Student work ({student_work})",
                    "Gap Reduction": work_map[student_work],
                    "Tradeoff": "Academic workload tradeoff",
                    "Difficulty": "Low",
                })

            # Loan
            loan_map = {"Limited": 5_000, "Moderate": 10_000, "Flexible": 20_000}
            if loan_willingness in loan_map:
                levers.append({
                    "Lever": f"Student loans ({loan_willingness})",
                    "Gap Reduction": loan_map[loan_willingness] * years_in,
                    "Tradeoff": "Debt burden after graduation",
                    "Difficulty": "Low" if loan_willingness == "Limited" else "Medium",
                })

            if extra_parent > 0:
                levers.append({
                    "Lever": f"Extra parent cash-flow ${extra_parent:,.0f}/year",
                    "Gap Reduction": extra_parent * years_in,
                    "Tradeoff": "Requires income during college years",
                    "Difficulty": "Medium",
                })

            df_levers = pd.DataFrame(levers)
            df_levers["Remaining Gap"] = (gap - df_levers["Gap Reduction"]).clip(lower=0)
            df_levers["Gap Reduction"] = df_levers["Gap Reduction"].apply(fmt)
            df_levers["Remaining Gap"] = df_levers["Remaining Gap"].apply(fmt)
            st.dataframe(df_levers, use_container_width=True, hide_index=True)

            # Best levers
            raw_levers = calculate_adjustment_levers(
                gap, mr, years_until, result["current_monthly"],
                school_alternative_costs, preferred_cost_total
            )
            if raw_levers:
                low_friction = min(
                    (l for l in raw_levers if l["Difficulty"] == "Low"),
                    key=lambda x: -x["Gap Reduction"],
                    default=raw_levers[0],
                )
                high_impact = max(raw_levers, key=lambda x: x["Gap Reduction"])

                def _esc(s: str) -> str:
                    return s.replace("$", r"\$")
                st.subheader("Recommendations")
                st.markdown(f"**Best low-friction lever:** {_esc(low_friction['Lever'])} — could reduce gap by ~{_esc(fmt(low_friction['Gap Reduction']))}")
                st.markdown(f"**Best high-impact lever:** {_esc(high_impact['Lever'])} — could reduce gap by ~{_esc(fmt(high_impact['Gap Reduction']))}")

            st.info(
                "💡 A balanced approach might combine a modest savings increase, a realistic scholarship "
                "assumption, and modest student contribution — rather than relying heavily on any single lever."
            )


# ============================================================
# TAB 6 — 529 Impact & Contribution Planner
# ============================================================

with tabs[5]:
    st.header("529 Impact & Contribution Planner")
    st.markdown(
        "_Plan your 529 or education savings account balance and explore contribution scenarios._"
    )
    st.info(
        "ℹ️ 529 plans can be powerful college savings tools, but rules and tax benefits vary by state. "
        "This tool does not provide tax advice. Consult a qualified professional for your specific situation."
    )

    family = st.session_state.get("family", {})
    default_return = family.get("return_before", 6.0) / 100

    col_a, col_b = st.columns(2)

    with col_a:
        p529_balance = st.number_input("Current 529 / education savings balance ($)", min_value=0.0, value=20_000.0, step=1_000.0)
        p529_monthly = st.number_input("Current monthly 529 contribution ($)", min_value=0.0, value=300.0, step=50.0)
        p529_annual_increase = st.number_input("Planned annual contribution increase (%)", min_value=0.0, max_value=20.0, value=0.0, step=0.5)
        p529_return = st.number_input("Expected annual investment return (%)", min_value=0.0, max_value=15.0, value=default_return * 100, step=0.1)
        p529_years = st.number_input("Years until college", min_value=0, max_value=25, value=10)

    with col_b:
        p529_target = st.number_input("Target 529 balance at college start ($)", min_value=0.0, value=80_000.0, step=5_000.0)
        p529_state_benefit = st.selectbox("State tax benefit available?", ["Unknown", "Yes", "No"])
        p529_overfunding_concern = st.checkbox("Concerned about overfunding?")
        p529_loan_note = st.markdown(
            "_Annual 529 contribution limits are set by IRS gift tax rules (currently ~$18,000/year per beneficiary for 2024). "
            "Some states also have plan-specific contribution limits. Check with a tax professional._"
        )

    projected_529 = calculate_projected_529_balance(
        p529_balance,
        p529_monthly,
        p529_return / 100,
        p529_years,
        p529_annual_increase / 100,
    )
    gap_529 = calculate_funding_gap(p529_target, projected_529)
    req_529_monthly = calculate_required_monthly_savings(
        max(gap_529, 0), p529_return / 100, p529_years
    ) if gap_529 > 0 else 0.0
    funding_pct_529 = projected_529 / p529_target * 100 if p529_target > 0 else 100.0

    st.divider()
    st.subheader("529 Projection Results")

    mc1, mc2, mc3, mc4 = st.columns(4)
    mc1.metric("Projected Balance at College Start", fmt(projected_529))
    mc2.metric("Target Balance", fmt(p529_target))
    mc3.metric("529 Funding %", pct(funding_pct_529))
    mc4.metric("Required Monthly to Hit Target", fmt(req_529_monthly))

    if gap_529 > 0:
        st.warning(f"⚠️ Projected gap of {fmt(gap_529)} to reach your target.")
    else:
        st.success(f"✅ On track to meet target with projected surplus of {fmt(-gap_529)}.")

    if p529_overfunding_concern and projected_529 > p529_target * 1.2:
        st.warning(
            "⚠️ Your projected 529 balance may significantly exceed your target. "
            "Overfunding a 529 can create complications — withdrawals for non-education purposes "
            "may be subject to taxes and penalties. Consider adjusting contributions or exploring "
            "529 rollover options."
        )

    if p529_state_benefit == "Yes":
        st.info("ℹ️ You indicated a state tax benefit is available. Check your state's 529 deduction limit and rules.")

    # Extra contribution impact table
    st.subheader("Impact of Increasing Monthly Contribution")
    extra_rows = []
    for extra in [100, 250, 500]:
        new_proj = calculate_projected_529_balance(
            p529_balance, p529_monthly + extra, p529_return / 100, p529_years, p529_annual_increase / 100
        )
        new_gap = max(p529_target - new_proj, 0)
        extra_rows.append({
            "Extra Monthly ($)": f"+{fmt(extra)}",
            "New Projected Balance": fmt(new_proj),
            "New Gap": fmt(new_gap),
            "Gap Reduction": fmt(max(projected_529 - new_proj, new_proj - projected_529)),
        })
    st.dataframe(pd.DataFrame(extra_rows), use_container_width=True, hide_index=True)

    # Growth chart
    if p529_years > 0:
        mr_529 = p529_return / 100 / 12
        months_529 = int(p529_years * 12)
        balances_base = []
        bal = p529_balance
        balances_base.append(bal)  # x=0 is the current balance
        for m in range(1, months_529 + 1):
            yr = m // 12
            contrib = p529_monthly * (1 + p529_annual_increase / 100) ** yr
            if mr_529 > 0:
                bal = bal * (1 + mr_529) + contrib
            else:
                bal += contrib
            balances_base.append(bal)

        fig = go.Figure()
        x_yr = [m / 12 for m in range(months_529 + 1)]
        fig.add_trace(go.Scatter(x=x_yr, y=balances_base, mode="lines", name="Projected 529 Balance"))
        fig.add_hline(y=p529_target, line_dash="dash", line_color="green", annotation_text=f"Target: {fmt(p529_target)}")
        fig.update_layout(
            title="529 Balance Projection",
            xaxis_title="Years from Now",
            yaxis_title="Balance ($)",
            height=280,
            margin=dict(t=40, b=30),
        )
        st.plotly_chart(fig, use_container_width=True)

    st.info(
        "💡 Avoid assuming every dollar must be saved in a 529. Many families use a mix of 529 savings, "
        "taxable savings, scholarships, student contribution, and cash flow during college."
    )


# ============================================================
# TAB 7 — Summary Report
# ============================================================

with tabs[6]:
    st.header("Summary Report")

    family = st.session_state.get("family", {})
    children = st.session_state.get("children", [])
    savings_results = st.session_state.get("savings_results", [])

    if not savings_results:
        st.info("Complete earlier tabs to generate the summary report.")
    else:
        scholarship_expectation_map = {
            "None": "None",
            "Conservative ($2k–5k/yr)": "Conservative",
            "Moderate ($5k–10k/yr)": "Moderate",
            "Aggressive ($10k+/yr)": "Aggressive",
        }

        # Compute score
        emergency_months = (
            family.get("emergency_fund", 0) / family.get("monthly_essential", 1)
            if family.get("monthly_essential", 0) > 0 else 0
        )
        score_result = calculate_collegenest_score(
            children_results=savings_results,
            emergency_fund_months=emergency_months,
            retirement_contribution=family.get("retirement_monthly", 0),
            household_income=family.get("gross_income", 0),
            scholarship_expectation="None",
            loan_willingness="None",
            investment_return_before=family.get("return_before", 6.0) / 100,
        )
        st.session_state["score_result"] = score_result

        # Score card
        score = score_result["score"]
        band = score_result["band"]
        label = score_result["label"]

        score_color = "#2ecc71" if score >= 80 else "#f39c12" if score >= 60 else "#e74c3c"
        st.markdown(
            f"""
            <div style="background:{score_color}22; border-left:5px solid {score_color};
                 padding:16px 20px; border-radius:6px; margin-bottom:16px;">
                <h2 style="margin:0; color:{score_color};">CollegeNest Score: {score}/100</h2>
                <p style="margin:4px 0 0; font-size:1.1em;"><strong>{band}</strong> &nbsp;·&nbsp; Recommendation: <em>{label}</em></p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if score_result["reasons"]:
            with st.expander("Score risk factors"):
                for reason in score_result["reasons"]:
                    st.markdown(f"- {reason}")

        # Key metrics
        total_inflated = sum(r["total_inflated_cost"] for r in savings_results)
        total_target = sum(r["funding_target"] for r in savings_results)
        total_projected = sum(r["projected_savings"] for r in savings_results)
        total_gap = sum(max(r["funding_gap"], 0) for r in savings_results)
        total_curr_monthly = sum(r["current_monthly"] for r in savings_results)
        total_req_monthly = sum(r["required_monthly"] for r in savings_results)
        total_add_monthly = sum(r["additional_needed"] for r in savings_results)

        costs_by_school = {}
        for r in savings_results:
            costs_by_school[r["school_type"]] = costs_by_school.get(r["school_type"], 0) + r["total_inflated_cost"]

        c1, c2, c3 = st.columns(3)
        c1.metric("Total Projected College Cost", fmt(total_inflated))
        c2.metric("Total Funding Target", fmt(total_target))
        c3.metric("Total Projected Savings", fmt(total_projected))

        c4, c5, c6 = st.columns(3)
        c4.metric("Total Funding Gap", fmt(total_gap))
        c5.metric("Current Monthly Savings", fmt(total_curr_monthly))
        c6.metric("Additional Monthly Needed", fmt(total_add_monthly))

        # Per-child table
        st.subheader("Per-Child Summary")
        summary_rows = []
        for r in savings_results:
            summary_rows.append({
                "Child": r["name"],
                "School Type": r["school_type"],
                "Projected Cost": fmt(r["total_inflated_cost"]),
                "Funding Target": fmt(r["funding_target"]),
                "Projected Savings": fmt(r["projected_savings"]),
                "Funding Gap": fmt(max(r["funding_gap"], 0)),
                "Status": f"{STATUS_COLORS.get(r['status'], '')} {r['status']}",
                "Additional Monthly": fmt(r["additional_needed"]),
            })
        st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

        # Plain-English narrative
        st.subheader("Plain-English Summary")
        st.markdown(
            f"Your **CollegeNest Score is {score}**. {band}. "
            + (
                f"Your current monthly savings may need to increase by approximately **{fmt(total_add_monthly)}** "
                f"to reach your target funding levels."
                if total_add_monthly > 0 else
                "You appear to be on track to meet your funding targets based on current contributions."
            )
        )

        # Disclaimer
        st.warning(DISCLAIMER)

        # ---- Export section ----
        st.divider()
        st.subheader("Export")

        export_col1, export_col2, export_col3 = st.columns(3)

        # CSV 1: Child plan
        child_csv_rows = []
        for r in savings_results:
            child_csv_rows.append({
                "Child": r["name"],
                "School Type": r["school_type"],
                "Total Inflated Cost": r["total_inflated_cost"],
                "Net Cost After Aid": r["net_cost"],
                "Funding Target": r["funding_target"],
                "Projected Savings": r["projected_savings"],
                "Funding Gap": r["funding_gap"],
                "Required Monthly": r["required_monthly"],
                "Current Monthly": r["current_monthly"],
                "Additional Monthly Needed": r["additional_needed"],
                "Status": r["status"],
            })
        child_df_csv = pd.DataFrame(child_csv_rows)
        csv1 = child_df_csv.to_csv(index=False)
        export_col1.download_button(
            "📥 Download Savings Plan CSV",
            data=csv1,
            file_name="collegenest_savings_plan.csv",
            mime="text/csv",
        )

        # CSV 2: Scenario comparison
        scenario_rows = []
        college_inflation = family.get("college_inflation", 5.0) / 100
        scholarship_pct = family.get("scholarship_pct", 0.0)
        student_contribution = family.get("student_contribution", 0)
        parent_cashflow = family.get("parent_cashflow", 0)
        for child in children:
            years_until = max(child["college_start_age"] - child["current_age"], 0)
            years_in = child["years_in_college"]
            for school_name, breakdown in st.session_state["school_costs"].items():
                annual_today = annual_cost_from_breakdown(breakdown)
                total_inf = calculate_total_inflated_college_cost(annual_today, years_until, years_in, college_inflation)
                net = calculate_net_college_cost(total_inf, scholarship_pct, student_contribution, parent_cashflow, years_in)
                target = net * (child["target_funding_pct"] / 100)
                scenario_rows.append({
                    "Child": child["name"],
                    "School Type": school_name,
                    "Annual Cost Today": annual_today,
                    "Total Inflated Cost": total_inf,
                    "After Aid & Contributions": net,
                    "Funding Target": target,
                })
        csv2 = pd.DataFrame(scenario_rows).to_csv(index=False)
        export_col2.download_button(
            "📥 Download Scenario Comparison CSV",
            data=csv2,
            file_name="collegenest_scenarios.csv",
            mime="text/csv",
        )

        # Markdown report
        md_report = generate_markdown_report(
            family=family,
            children=children,
            savings_results=savings_results,
            score_result=score_result,
            school_costs=st.session_state["school_costs"],
        )
        export_col3.download_button(
            "📥 Download Markdown Report",
            data=md_report,
            file_name="collegenest_report.md",
            mime="text/markdown",
        )
