"""
RetailFlow Analytics Dashboard - Streamlit
Demonstrates: Data Visualization, SQL Querying, Dashboard Design, Business Intelligence

Executive dashboard showcasing:
- Revenue trends with moving averages
- Customer segmentation (RFM analysis)
- Product performance matrix
- Key business metrics (KPIs)
"""

import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sqlalchemy import create_engine, text

# ============================================================
# Page Configuration
# ============================================================
st.set_page_config(
    page_title="RetailFlow Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# Database Connection
# ============================================================
@st.cache_resource
def get_engine():
    host = os.getenv("WAREHOUSE_HOST", "localhost")
    port = os.getenv("WAREHOUSE_PORT", "5432")
    db = os.getenv("WAREHOUSE_DB", "retailflow_warehouse")
    user = os.getenv("WAREHOUSE_USER", "retailflow")
    password = os.getenv("WAREHOUSE_PASSWORD", "retailflow_pass")
    return create_engine(f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db}")


@st.cache_data(ttl=300)
def run_query(sql: str) -> pd.DataFrame:
    engine = get_engine()
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)


# ============================================================
# Sidebar
# ============================================================
st.sidebar.title("🛒 RetailFlow")
st.sidebar.markdown("**E-Commerce Analytics Platform**")
st.sidebar.divider()

page = st.sidebar.radio(
    "Navigate",
    ["Executive Overview", "Customer Analytics", "Product Performance", "Pipeline Health"],
)

# ============================================================
# Page: Executive Overview
# ============================================================
if page == "Executive Overview":
    st.title("📊 Executive Dashboard")
    st.markdown("Real-time e-commerce performance metrics powered by RetailFlow pipeline")

    # KPI Cards
    try:
        kpis = run_query("""
            SELECT
                COUNT(DISTINCT order_id) AS total_orders,
                SUM(gross_revenue) AS total_revenue,
                AVG(avg_order_value) AS avg_order_value,
                SUM(unique_customers) AS total_customers,
                AVG(profit_margin_pct) AS avg_margin,
                AVG(cancellation_rate) AS avg_cancel_rate
            FROM marts.fct_daily_sales
        """)

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Revenue", f"${kpis['total_revenue'].iloc[0]:,.0f}")
        with col2:
            st.metric("Total Orders", f"{kpis['total_orders'].iloc[0]:,.0f}")
        with col3:
            st.metric("Avg Order Value", f"${kpis['avg_order_value'].iloc[0]:,.2f}")
        with col4:
            st.metric("Avg Profit Margin", f"{kpis['avg_margin'].iloc[0]:.1f}%")

        st.divider()

        # Revenue Trend Chart
        daily_sales = run_query("""
            SELECT order_date, gross_revenue, revenue_7d_avg, revenue_30d_avg,
                   order_count, unique_customers
            FROM marts.fct_daily_sales
            ORDER BY order_date
        """)

        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.08,
            subplot_titles=("Daily Revenue with Moving Averages", "Daily Order Count"),
            row_heights=[0.65, 0.35],
        )

        fig.add_trace(
            go.Bar(x=daily_sales["order_date"], y=daily_sales["gross_revenue"],
                   name="Daily Revenue", marker_color="lightblue", opacity=0.6),
            row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(x=daily_sales["order_date"], y=daily_sales["revenue_7d_avg"],
                       name="7-Day Avg", line=dict(color="orange", width=2)),
            row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(x=daily_sales["order_date"], y=daily_sales["revenue_30d_avg"],
                       name="30-Day Avg", line=dict(color="red", width=2)),
            row=1, col=1,
        )
        fig.add_trace(
            go.Scatter(x=daily_sales["order_date"], y=daily_sales["order_count"],
                       name="Orders", line=dict(color="green", width=1.5)),
            row=2, col=1,
        )

        fig.update_layout(height=600, showlegend=True, template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

        # Monthly summary
        st.subheader("Monthly Revenue Breakdown")
        monthly = run_query("""
            SELECT
                order_year_month,
                SUM(gross_revenue) AS revenue,
                SUM(order_count) AS orders,
                AVG(avg_order_value) AS aov,
                AVG(profit_margin_pct) AS margin
            FROM marts.fct_daily_sales ds
            JOIN marts.fct_orders fo ON ds.order_date = fo.order_date
            GROUP BY order_year_month
            ORDER BY order_year_month
        """)

        if not monthly.empty:
            fig2 = px.bar(monthly, x="order_year_month", y="revenue",
                         title="Monthly Revenue", color="margin",
                         color_continuous_scale="RdYlGn",
                         labels={"revenue": "Revenue ($)", "order_year_month": "Month"})
            fig2.update_layout(height=400, template="plotly_white")
            st.plotly_chart(fig2, use_container_width=True)

    except Exception as e:
        st.warning(f"Dashboard data not yet available. Run the pipeline first! Error: {e}")
        st.info("Start the pipeline: `docker compose up -d` then trigger the DAG in Airflow at localhost:8080")

# ============================================================
# Page: Customer Analytics
# ============================================================
elif page == "Customer Analytics":
    st.title("👥 Customer Analytics")

    try:
        # Customer Tier Distribution
        tiers = run_query("""
            SELECT
                customer_tier,
                COUNT(*) AS customer_count,
                ROUND(AVG(lifetime_revenue), 2) AS avg_ltv,
                ROUND(AVG(total_orders), 1) AS avg_orders,
                ROUND(AVG(recency_days), 0) AS avg_recency
            FROM marts.dim_customers
            GROUP BY customer_tier
            ORDER BY avg_ltv DESC
        """)

        col1, col2 = st.columns(2)

        with col1:
            fig = px.pie(tiers, values="customer_count", names="customer_tier",
                        title="Customer Tier Distribution",
                        color_discrete_sequence=px.colors.qualitative.Set2)
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.bar(tiers, x="customer_tier", y="avg_ltv",
                        title="Average Lifetime Value by Tier",
                        color="avg_orders", color_continuous_scale="Viridis",
                        labels={"avg_ltv": "Avg LTV ($)", "customer_tier": "Tier"})
            fig.update_layout(height=400, template="plotly_white")
            st.plotly_chart(fig, use_container_width=True)

        # RFM Scatter Plot
        st.subheader("RFM Analysis")
        rfm = run_query("""
            SELECT customer_tier, recency_score, frequency_score, monetary_score,
                   lifetime_revenue, total_orders
            FROM marts.dim_customers
            WHERE total_orders > 0
            LIMIT 2000
        """)

        fig = px.scatter(rfm, x="recency_score", y="frequency_score",
                        size="lifetime_revenue", color="customer_tier",
                        hover_data=["total_orders", "lifetime_revenue"],
                        title="RFM Segmentation Scatter",
                        labels={"recency_score": "Recency Score", "frequency_score": "Frequency Score"})
        fig.update_layout(height=500, template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

        # Top customers table
        st.subheader("Top 20 Customers by Revenue")
        top_customers = run_query("""
            SELECT full_name, email, customer_tier, total_orders,
                   lifetime_revenue, avg_order_value, recency_days
            FROM marts.dim_customers
            ORDER BY lifetime_revenue DESC
            LIMIT 20
        """)
        st.dataframe(top_customers, use_container_width=True)

    except Exception as e:
        st.warning(f"Customer data not available. Run the pipeline first! Error: {e}")

# ============================================================
# Page: Product Performance
# ============================================================
elif page == "Product Performance":
    st.title("📦 Product Performance")

    try:
        # Category performance
        categories = run_query("""
            SELECT category, sub_category,
                   SUM(total_revenue) AS revenue,
                   SUM(total_units_sold) AS units,
                   SUM(total_profit) AS profit,
                   AVG(profit_margin_pct) AS margin,
                   COUNT(*) AS product_count
            FROM marts.dim_products
            WHERE total_revenue > 0
            GROUP BY category, sub_category
            ORDER BY revenue DESC
        """)

        fig = px.treemap(categories, path=["category", "sub_category"],
                        values="revenue", color="margin",
                        color_continuous_scale="RdYlGn",
                        title="Revenue by Category (color = profit margin %)")
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)

        # Product scatter: Revenue vs Margin
        products = run_query("""
            SELECT product_name, category, total_revenue, profit_margin_pct,
                   total_units_sold, performance_tier
            FROM marts.dim_products
            WHERE total_revenue > 0
        """)

        fig = px.scatter(products, x="total_revenue", y="profit_margin_pct",
                        color="category", size="total_units_sold",
                        hover_data=["product_name", "performance_tier"],
                        title="Product Performance Matrix: Revenue vs Margin",
                        labels={"total_revenue": "Total Revenue ($)", "profit_margin_pct": "Profit Margin %"})
        fig.update_layout(height=500, template="plotly_white")
        st.plotly_chart(fig, use_container_width=True)

        # Performance tier summary
        st.subheader("Performance Tier Summary")
        tier_summary = run_query("""
            SELECT performance_tier,
                   COUNT(*) AS product_count,
                   ROUND(SUM(total_revenue), 2) AS total_revenue,
                   ROUND(AVG(profit_margin_pct), 1) AS avg_margin
            FROM marts.dim_products
            GROUP BY performance_tier
            ORDER BY total_revenue DESC
        """)
        st.dataframe(tier_summary, use_container_width=True)

    except Exception as e:
        st.warning(f"Product data not available. Run the pipeline first! Error: {e}")

# ============================================================
# Page: Pipeline Health
# ============================================================
elif page == "Pipeline Health":
    st.title("🔧 Pipeline Health Monitor")

    try:
        # Recent pipeline runs
        st.subheader("Recent Pipeline Runs")
        runs = run_query("""
            SELECT pipeline_name, run_id, step_name, status,
                   records_processed, duration_seconds, started_at,
                   error_message
            FROM raw_data.pipeline_audit_log
            ORDER BY started_at DESC
            LIMIT 50
        """)
        st.dataframe(runs, use_container_width=True)

        # Data quality results
        st.subheader("Latest Data Quality Results")
        quality = run_query("""
            SELECT check_name, table_name, check_type, passed,
                   records_checked, records_failed, failure_pct, details, checked_at
            FROM raw_data.data_quality_results
            ORDER BY checked_at DESC
            LIMIT 30
        """)

        # Color-code pass/fail
        if not quality.empty:
            col1, col2, col3 = st.columns(3)
            passed = quality["passed"].sum()
            failed = len(quality) - passed
            with col1:
                st.metric("Checks Passed", passed)
            with col2:
                st.metric("Checks Failed", failed)
            with col3:
                st.metric("Pass Rate", f"{passed/len(quality)*100:.0f}%")

            st.dataframe(quality, use_container_width=True)

        # Table row counts
        st.subheader("Warehouse Table Stats")
        tables = run_query("""
            SELECT 'raw_data.raw_customers' AS table_name, COUNT(*) AS row_count FROM raw_data.raw_customers
            UNION ALL
            SELECT 'raw_data.raw_products', COUNT(*) FROM raw_data.raw_products
            UNION ALL
            SELECT 'raw_data.raw_orders', COUNT(*) FROM raw_data.raw_orders
            UNION ALL
            SELECT 'raw_data.raw_order_items', COUNT(*) FROM raw_data.raw_order_items
        """)
        st.dataframe(tables, use_container_width=True)

    except Exception as e:
        st.warning(f"Pipeline data not available. Error: {e}")


# Footer
st.sidebar.divider()
st.sidebar.markdown(
    "Built with **RetailFlow** | "
    "[GitHub](https://github.com/rakeshtiya/retailflow)"
)
