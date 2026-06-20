"""
Streamlit application for the SmartBasket AI interface.
Provides a premium side-by-side chat interface and visual optimizer dashboard.
"""
import sys
import os
import time

# Resolve project path to allow absolute imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from dotenv import load_dotenv
from graph.workflow import create_workflow

# Load environment variables
load_dotenv()


def main() -> None:
    st.set_page_config(
        page_title="SmartBasket AI - Sri Lankan Grocery Planner",
        page_icon="🛒",
        layout="wide",
        initial_sidebar_state="collapsed"
    )

    # 1. CSS Injection for premium typography, card design, and color palettes
    st.markdown(
        """
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Playfair+Display:ital,wght@0,600;1,600&display=swap" rel="stylesheet">
        
        <style>
        /* General layout and font styling */
        html, body, [class*="css"], .stApp, .stApp p, .stApp div, .stApp span, .stApp button, .stApp label, .stApp input {
            font-family: 'Outfit', sans-serif !important;
            color: #1F2937;
        }
        
        .main-header {
            background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 100%);
            padding: 20px;
            border-radius: 16px;
            color: white;
            margin-bottom: 20px;
            box-shadow: 0 4px 20px rgba(59, 130, 246, 0.15);
        }
        
        .main-title {
            font-family: 'Outfit', sans-serif;
            font-size: 2.5rem;
            font-weight: 700;
            margin: 0;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .subtitle {
            font-size: 1rem;
            opacity: 0.9;
            margin-top: 5px;
            font-weight: 300;
        }
        
        /* Dashboard Card Styling */
        .dashboard-card {
            background: #FFFFFF;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.03);
            border: 1px solid #E5E7EB;
            margin-bottom: 15px;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
        }
        
        .dashboard-card:hover {
            box-shadow: 0 8px 20px rgba(59, 130, 246, 0.06);
            transform: translateY(-1px);
        }
        
        .card-header {
            font-size: 1.25rem;
            font-weight: 600;
            color: #1E3A8A;
            margin-bottom: 12px;
            border-bottom: 2px solid #EFF6FF;
            padding-bottom: 6px;
        }
        
        /* Metric Styling */
        .metric-value {
            font-size: 1.8rem;
            font-weight: 700;
            color: #2563EB;
        }
        .metric-label {
            font-size: 0.8rem;
            color: #6B7280;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            font-weight: 600;
        }
        
        /* Comparison Table Styling */
        .comparison-table {
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
            font-size: 0.9rem;
        }
        .comparison-table th {
            background-color: #F8FAFC;
            color: #475569;
            font-weight: 600;
            text-align: left;
            padding: 10px 12px;
            border-bottom: 2px solid #E2E8F0;
        }
        .comparison-table td {
            padding: 10px 12px;
            border-bottom: 1px solid #F1F5F9;
            color: #334155;
            vertical-align: middle;
        }
        .comparison-table tr:hover {
            background-color: #F8FAFC;
        }
        .chosen-price {
            background-color: #D1FAE5;
            color: #065F46;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 6px;
            border: 1px solid #A7F3D0;
            display: inline-block;
        }
        
        /* Reasoning block styling */
        .reasoning-box {
            background-color: #F0F9FF;
            border-left: 5px solid #0284C7;
            padding: 15px;
            border-radius: 4px 12px 12px 4px;
            color: #0369A1;
            font-size: 0.95rem;
            line-height: 1.5;
            margin-top: 15px;
        }
        
        /* Meal cell tags */
        .meal-tag {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 6px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            margin-bottom: 5px;
        }
        .breakfast-tag { background-color: #FEF3C7; color: #D97706; }
        .lunch-tag { background-color: #D1FAE5; color: #059669; }
        .dinner-tag { background-color: #E0F2FE; color: #0284C7; }
        </style>
        """,
        unsafe_allow_html=True
    )

    # 2. Header Section
    st.markdown(
        """
        <div class="main-header">
            <div class="main-title">🛒 SmartBasket AI</div>
            <div class="subtitle">AI-Powered Grocery & Meal Planning Assistant Tailored for Sri Lanka</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 3. Sidebar Configuration
    st.sidebar.header("🔑 Credentials")
    env_api_key = os.environ.get("GEMINI_API_KEY", "")
    is_key_loaded = env_api_key != "" and env_api_key != "your_gemini_api_key_here"
    
    if is_key_loaded:
        st.sidebar.success("Gemini API Key loaded from `.env` file.")
        api_key = st.sidebar.text_input("Gemini API Key Override", type="password", value=env_api_key)
    else:
        api_key = st.sidebar.text_input("Gemini API Key", type="password", placeholder="Enter your Google Gemini API Key")
        
    if api_key:
        os.environ["GEMINI_API_KEY"] = api_key

    st.sidebar.markdown("---")
    st.sidebar.header("⚙️ App Info")
    st.sidebar.info(
        "Enter your query in the chat on the right. The supervisor agent automatically extracts "
        "the budget, family size, duration, and shopping preference to plan the meals and optimize the purchase plan."
    )
    st.sidebar.markdown(
        """
        ### Supported Retailers:
        * **Keells Super**
        * **Cargills Food City**
        * **Sunil Stores (Local)**
        """
    )

    # 4. Initialize session state variables
    if "messages" not in st.session_state or len(st.session_state.messages) == 0:
        st.session_state.messages = [{
            "role": "assistant",
            "content": "👋 **Welcome to SmartBasket AI!** I am your intelligent grocery and meal planning assistant tailored for Sri Lanka.\n\n"
                       "I can help you design delicious Sri Lankan meal plans, scale ingredient lists for your family, and optimize your shopping lists across **Keells**, **Cargills**, and local **Sunil Stores**.\n\n"
                       "**Try asking me:**\n"
                       "* \"Plan healthy meals for a family of 4 for 5 days under Rs. 5000 using Balanced mode.\"\n"
                       "* \"Suggest low-budget vegetarian meals for 2 people for 3 days.\"\n"
                       "* \"Plan weekly meals with chicken for 5 people in Convenience mode.\""
        }]
    if "last_result" not in st.session_state:
        st.session_state.last_result = None

    # 5. Create side-by-side layout: Left Column (Chat) & Right Column (Visual Dashboard)
    col_chat, col_dash = st.columns([5, 7])

    with col_chat:
        st.markdown("### 💬 Plan Planner Chat")
        
        # Chat container for scrollable history
        chat_container = st.container(height=520)
        with chat_container:
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.write(msg["content"])

        # Handle user inputs
        user_query = st.chat_input("Ask me to plan a weekly meal plan, optimize costs, or set grocery lists...")

        if user_query:
            # Append user message
            st.session_state.messages.append({"role": "user", "content": user_query})
            
            # Display immediately in chat container
            with chat_container:
                with st.chat_message("user"):
                    st.write(user_query)
                    
            # Invoke LangGraph sequential workflow
            with chat_container:
                with st.chat_message("assistant"):
                    status_placeholder = st.empty()
                    
                    with st.spinner("Processing workflow..."):
                        status_placeholder.info("🤖 Supervisor: Extracting budget, family constraints, and shopping mode...")
                        time.sleep(0.8)
                        
                        status_placeholder.info("📅 Meal Planner: Querying recipe databases and structuring daily schedule...")
                        time.sleep(0.8)
                        
                        status_placeholder.info("🛒 Ingredient Parser: Scaling and aggregating ingredients for your family size...")
                        time.sleep(0.8)
                        
                        status_placeholder.info("💸 Basket Optimizer: Comparing store prices and travel costs across Sri Lankan vendors...")
                        
                        try:
                            # Initialize and run graph
                            app = create_workflow()
                            result = app.invoke({"user_request": user_query})
                            
                            st.session_state.last_result = result
                            status_placeholder.success("✅ SmartBasket optimization plan created successfully!")
                            
                            # Formulate chat text response
                            stores_list = result.get('shopping_plan', {}).get('stores_visited', [])
                            stores_str = ", ".join(stores_list) if stores_list else "Selected stores"
                            response_text = (
                                f"I have successfully generated your customized SmartBasket plan. "
                                f"The total optimized cost is **Rs. {result.get('total_cost', 0.0):,.2f} LKR** shopping from **{stores_str}**.\n\n"
                                f"Please review the detailed tabs on the right dashboard to view the Meal Schedule, complete side-by-side grocery comparison, and checklist."
                            )
                            st.session_state.messages.append({"role": "assistant", "content": response_text})
                            st.write(response_text)
                            
                        except Exception as e:
                            status_placeholder.error(f"❌ Error during execution: {e}")
                            st.session_state.messages.append({"role": "assistant", "content": f"Sorry, I encountered an error: {e}"})
                            st.write(f"Sorry, I encountered an error: {e}")
                            
            # Rerun to refresh layout and display new results on the dashboard
            st.rerun()

    with col_dash:
        st.markdown("### 📊 Interactive Visual Dashboard")
        
        result = st.session_state.last_result
        if not result:
            st.markdown(
                """
                <div style="background-color: #F9FAFB; border: 2px dashed #D1D5DB; border-radius: 16px; padding: 40px; text-align: center; color: #6B7280; margin-top: 20px;">
                    <span style="font-size: 4rem;">🛒</span>
                    <h3 style="margin-top: 15px; color: #374151; font-weight: 600;">No Optimization Plan Active</h3>
                    <p style="font-size: 0.95rem; line-height: 1.5; max-width: 400px; margin: 10px auto;">
                        Enter a request in the chat on the left (e.g. <i>"Plan meals for a family of 4 for 5 days under Rs. 5000 using Balanced mode"</i>) to generate your custom meal schedule and optimized shopping cart.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            # 1. Render budget and details metrics
            budget = result.get("budget", 10000.0)
            family_size = result.get("family_size", 4)
            days = result.get("days", 7)
            shopping_mode = result.get("shopping_mode", "Balanced")
            total_cost = result.get("total_cost", 0.0)
            
            # Check budget status
            is_over_budget = total_cost > budget
            budget_color = "#DC2626" if is_over_budget else "#059669"
            budget_status_text = "⚠️ OVER BUDGET!" if is_over_budget else "✅ WITHIN BUDGET"
            
            m_cols = st.columns(4)
            with m_cols[0]:
                st.markdown(
                    f'<div class="dashboard-card" style="padding: 12px; text-align: center; border-bottom: 3px solid #1E3A8A;">'
                    f'<div class="metric-label">👨‍👩‍👧‍👦 Family Size</div>'
                    f'<div class="metric-value" style="font-size: 1.4rem; color: #1E3A8A;">{family_size} Pax</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
            with m_cols[1]:
                st.markdown(
                    f'<div class="dashboard-card" style="padding: 12px; text-align: center; border-bottom: 3px solid #1E3A8A;">'
                    f'<div class="metric-label">📅 Coverage</div>'
                    f'<div class="metric-value" style="font-size: 1.4rem; color: #1E3A8A;">{days} Days</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
            with m_cols[2]:
                st.markdown(
                    f'<div class="dashboard-card" style="padding: 12px; text-align: center; border-bottom: 3px solid #1E3A8A;">'
                    f'<div class="metric-label">💵 Budget Limit</div>'
                    f'<div class="metric-value" style="font-size: 1.4rem; color: #1E3A8A;">Rs. {budget:,.0f}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
            with m_cols[3]:
                st.markdown(
                    f'<div class="dashboard-card" style="padding: 12px; text-align: center; border-bottom: 3px solid {budget_color};">'
                    f'<div class="metric-label">💰 Final Cost</div>'
                    f'<div class="metric-value" style="font-size: 1.4rem; color: {budget_color};">Rs. {total_cost:,.2f}</div>'
                    f'<div style="font-size: 0.7rem; font-weight: 700; color: {budget_color};">{budget_status_text}</div>'
                    f'</div>',
                    unsafe_allow_html=True
                )
                
            # 2. Render Tabs
            tab1, tab2, tab3 = st.tabs(["📅 Daily Meal Schedule", "🛒 Optimized Grocery Basket", "📋 Checklist & Swaps"])
            
            # TAB 1: Daily Meal Plan
            with tab1:
                st.markdown('<div class="card-header">📅 Sri Lankan Meal Plan Schedule</div>', unsafe_allow_html=True)
                meal_plan = result.get("meal_plan", [])
                
                if meal_plan:
                    # Group meal items by day
                    grouped_plan = {}
                    for item in meal_plan:
                        day = item.get("day", 1)
                        if day not in grouped_plan:
                            grouped_plan[day] = []
                        grouped_plan[day].append(item)
                    
                    # Render meals day-by-day
                    for d in sorted(grouped_plan.keys()):
                        st.markdown(f"🗓️ **Day {d}**")
                        day_meals = grouped_plan[d]
                        
                        b_list = [m for m in day_meals if m.get("meal", "").lower() == "breakfast"]
                        l_list = [m for m in day_meals if m.get("meal", "").lower() == "lunch"]
                        d_list = [m for m in day_meals if m.get("meal", "").lower() == "dinner"]
                        
                        cols = st.columns(3)
                        with cols[0]:
                            st.markdown('<span class="meal-tag breakfast-tag">Breakfast</span>', unsafe_allow_html=True)
                            for m in b_list:
                                st.write(m.get("recipe"))
                        with cols[1]:
                            st.markdown('<span class="meal-tag lunch-tag">Lunch</span>', unsafe_allow_html=True)
                            for m in l_list:
                                st.write(m.get("recipe"))
                        with cols[2]:
                            st.markdown('<span class="meal-tag dinner-tag">Dinner</span>', unsafe_allow_html=True)
                            for m in d_list:
                                st.write(m.get("recipe"))
                        st.markdown('<hr style="margin: 8px 0; border: 0; border-top: 1px solid #F1F5F9;"/>', unsafe_allow_html=True)
                else:
                    st.warning("No meal plan generated yet.")

            # TAB 2: Optimized Grocery Basket (includes comparison across all stores!)
            with tab2:
                st.markdown('<div class="card-header">💸 Price and Vendor Mapping Optimization</div>', unsafe_allow_html=True)
                
                shopping_plan = result.get("shopping_plan", {})
                stores_visited = shopping_plan.get("stores_visited", [])
                product_cost = shopping_plan.get("product_cost", 0.0)
                travel_cost = shopping_plan.get("travel_cost", 0.0)
                
                # Show split costs
                s_cols = st.columns(2)
                with s_cols[0]:
                    st.markdown(
                        f'<div class="dashboard-card" style="padding: 10px 15px; margin-bottom: 12px; background-color: #F8FAFC;">'
                        f'<div class="metric-label">🎒 Product Total</div>'
                        f'<div style="font-size: 1.15rem; font-weight: 700; color: #475569;">Rs. {product_cost:,.2f}</div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                with s_cols[1]:
                    st.markdown(
                        f'<div class="dashboard-card" style="padding: 10px 15px; margin-bottom: 12px; background-color: #F8FAFC;">'
                        f'<div class="metric-label">🚗 Travel Cost (Rs. 150/km)</div>'
                        f'<div style="font-size: 1.15rem; font-weight: 700; color: #475569;">Rs. {travel_cost:,.2f}</div>'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                
                st.markdown(f"🧭 **Optimal Store Coverage**: Visiting **{', '.join(stores_visited)}** under **{shopping_mode}** mode minimizes the total sum of products and travel.")
                
                # Insert the side-by-side comparison table
                items_list = shopping_plan.get("items", [])
                if items_list:
                    st.markdown("### 🏬 Store Price Matrix (Best Choice Highlighted)")
                    
                    table_html = """
                    <table class="comparison-table">
                      <thead>
                        <tr>
                          <th>Ingredient</th>
                          <th>Qty</th>
                          <th>Best Match Product</th>
                          <th>Keells</th>
                          <th>Cargills</th>
                          <th>Sunil Stores</th>
                          <th>Selected Vendor</th>
                        </tr>
                      </thead>
                      <tbody>
                    """
                    for item in items_list:
                        ing_name = item.get('ingredient', '')
                        qty = item.get('quantity', '')
                        matched_prod = item.get('matched_product', '')
                        chosen_vendor = item.get('vendor', '')
                        chosen_price = item.get('price', 0.0)
                        all_prices = item.get('all_prices', {})
                        
                        if not all_prices:
                            all_prices = {chosen_vendor: chosen_price}
                            
                        prices_str = {}
                        for store in ["Keells", "Cargills", "Sunil Stores"]:
                            price_val = all_prices.get(store)
                            if price_val is not None:
                                if store == chosen_vendor:
                                    prices_str[store] = f'<span class="chosen-price">Rs. {price_val:,.2f}</span>'
                                else:
                                    prices_str[store] = f"Rs. {price_val:,.2f}"
                            else:
                                prices_str[store] = '<span style="color:#9CA3AF;">-</span>'
                                
                        table_html += f"""
                        <tr>
                          <td><strong>{ing_name}</strong></td>
                          <td>{qty}</td>
                          <td style="font-size: 0.8rem; color: #6B7280; font-style: italic;">{matched_prod}</td>
                          <td>{prices_str.get('Keells')}</td>
                          <td>{prices_str.get('Cargills')}</td>
                          <td>{prices_str.get('Sunil Stores')}</td>
                          <td><span style="font-weight:600; color:#1E3A8A;">{chosen_vendor}</span></td>
                        </tr>
                        """
                    table_html += "</tbody></table>"
                    st.markdown(table_html, unsafe_allow_html=True)
                else:
                    st.warning("No item assignments found.")
                
                # Optimizer reasoning
                reasoning = result.get("reasoning", "")
                if reasoning:
                    st.markdown("#### 💡 Optimizer Explanation")
                    st.markdown(f'<div class="reasoning-box">{reasoning}</div>', unsafe_allow_html=True)

            # TAB 3: Checklist
            with tab3:
                st.markdown('<div class="card-header">📋 Checklist & Interactive Swaps</div>', unsafe_allow_html=True)
                st.info("Check items you already have at home to subtract them from your grocery budget. In a future update, this will dynamically recalculate costs.")
                
                ingredients = result.get("ingredients", [])
                if ingredients:
                    # Double column checklist
                    half = (len(ingredients) + 1) // 2
                    c_cols = st.columns(2)
                    for idx, item in enumerate(ingredients):
                        col = c_cols[0] if idx < half else c_cols[1]
                        with col:
                            st.checkbox(f"{item.get('name')} - **{item.get('quantity')}**", key=f"checklist_item_{idx}")
                else:
                    st.warning("No ingredients lists generated yet.")


if __name__ == "__main__":
    main()
