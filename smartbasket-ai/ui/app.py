"""
Streamlit application for the SmartBasket AI interface.
Provides a premium dark-themed side-by-side chat interface and interactive optimizer dashboard.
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
        initial_sidebar_state="expanded"
    )

    # 1. Premium Dark Mode & Glowing Gradient Styling
    st.markdown(
        """
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        
        <style>
        /* Base App Overrides for Premium Midnight Canvas */
        html, body, .stApp {
            background-color: #0B0F19 !important;
            color: #E2E8F0 !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
        }
        
        /* Force high-visibility light colors for standard text blocks */
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6, .stApp p, .stApp label, .stApp span {
            color: #E2E8F0 !important;
        }
        
        h1, h2, h3, .brand-title {
            font-family: 'Space Grotesk', sans-serif !important;
        }
        
        /* Sidebar Styling (Deep Indigo Glassmorphism) */
        [data-testid="stSidebar"] {
            background-color: #060913 !important;
            border-right: 1px solid #1E293B !important;
        }
        [data-testid="stSidebar"] h1, 
        [data-testid="stSidebar"] h2, 
        [data-testid="stSidebar"] h3, 
        [data-testid="stSidebar"] p, 
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] div {
            color: #94A3B8 !important;
        }
        
        /* Neon Cyber Gradient Line Separators */
        .gradient-divider {
            height: 2px;
            background: linear-gradient(90deg, rgba(59,130,246,0) 0%, #3B82F6 50%, rgba(168,85,247,0) 100%);
            margin: 1.5rem 0;
            border: none;
        }
        
        /* Glowing Cyber Header Board */
        .brand-header {
            background: linear-gradient(135deg, #0F172A 0%, #060913 100%);
            padding: 28px;
            border-radius: 16px;
            margin-bottom: 2rem;
            border: 1px solid #1E293B;
            border-left: 6px solid #3B82F6;
            box-shadow: 0 0 25px rgba(59, 130, 246, 0.15);
        }
        .brand-title {
            font-size: 2.4rem;
            font-weight: 700;
            color: #FFFFFF !important;
            margin: 0;
            display: flex;
            align-items: center;
            gap: 12px;
            letter-spacing: -0.02em;
        }
        .brand-subtitle {
            font-size: 1.05rem;
            color: #64748B !important;
            margin-top: 6px;
            font-weight: 400;
        }
        
        /* Streamlit Element Dark Customizations */
        div[data-baseweb="tab-list"] {
            background-color: transparent !important;
            border-bottom: 1px solid #1E293B !important;
            gap: 8px;
        }
        button[data-baseweb="tab"] {
            color: #64748B !important;
            background-color: transparent !important;
        }
        button[aria-selected="true"] {
            color: #3B82F6 !important;
            border-bottom-color: #3B82F6 !important;
            font-weight: 600 !important;
        }
        
        /* Agent Workflow Badge Container */
        .agent-pill {
            display: inline-flex;
            align-items: center;
            padding: 6px 12px;
            border-radius: 8px;
            font-size: 0.85rem;
            font-weight: 600;
            background: #1E293B !important;
            color: #94A3B8 !important;
            border: 1px solid #334155;
            margin-right: 8px;
            margin-bottom: 8px;
        }
        .agent-active {
            background: linear-gradient(90deg, #3B82F6 0%, #8B5CF6 100%) !important;
            color: #FFFFFF !important;
            border-color: #6366F1;
            animation: pulse 2s infinite;
            box-shadow: 0 0 10px rgba(99, 102, 241, 0.4);
        }
        
        @keyframes pulse {
            0% { opacity: 0.8; }
            50% { opacity: 1; }
            100% { opacity: 0.8; }
        }
        
        /* Premium Matrix Table Styling (Cyber Dark Variant) */
        .matrix-table {
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
            margin: 1rem 0;
            border-radius: 12px;
            overflow: hidden;
            border: 1px solid #1E293B;
            background-color: #0F172A;
        }
        .matrix-table th {
            background-color: #060913;
            color: #94A3B8 !important;
            font-weight: 600;
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            text-align: left;
            padding: 14px 16px;
            border-bottom: 1px solid #1E293B;
        }
        .matrix-table td {
            padding: 14px 16px;
            border-bottom: 1px solid #1E293B;
            color: #CBD5E1 !important;
            font-size: 0.9rem;
            background: #0F172A;
        }
        .matrix-table tr:hover td {
            background-color: #1E293B;
        }
        
        /* Retailer Chips with Dark Glass Contrasts */
        .vendor-badge {
            display: inline-flex;
            align-items: center;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .vendor-keells { background-color: rgba(34, 197, 94, 0.15) !important; color: #4ADE80 !important; border: 1px solid rgba(74, 222, 128, 0.3); }
        .vendor-cargills { background-color: rgba(239, 68, 68, 0.15) !important; color: #F87171 !important; border: 1px solid rgba(248, 113, 113, 0.3); }
        .vendor-sunil { background-color: rgba(59, 130, 246, 0.15) !important; color: #60A5FA !important; border: 1px solid rgba(96, 165, 250, 0.3); }
        
        /* Winning Cell Highlight */
        .highlight-cell {
            background-color: rgba(34, 197, 94, 0.2) !important;
            color: #4ADE80 !important;
            font-weight: 700;
            padding: 6px 10px;
            border-radius: 6px;
            border: 1px solid #22C55E;
            display: inline-block;
        }
        
        /* Dark Schedule Blocks */
        .schedule-card {
            background: #0F172A;
            border-radius: 12px;
            padding: 1.25rem;
            border: 1px solid #1E293B;
            border-top: 4px solid #3B82F6;
            height: 100%;
        }
        .schedule-card p {
            color: #94A3B8 !important;
        }
        .meal-tag {
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            padding: 4px 10px;
            border-radius: 4px;
            display: inline-block;
            margin-bottom: 0.75rem;
        }
        .tag-breakfast { background-color: rgba(245, 158, 11, 0.15) !important; color: #FBBF24 !important; }
        .tag-lunch { background-color: rgba(16, 185, 129, 0.15) !important; color: #34D399 !important; }
        .tag-dinner { background-color: rgba(14, 165, 233, 0.15) !important; color: #38BDF8 !important; }
        
        /* Modernized Dark Explainer Callout */
        .creative-reasoning {
            background: #13111C;
            border: 1px solid #3B2E5C;
            padding: 1.25rem;
            border-radius: 12px;
            color: #C084FC !important;
            font-size: 0.95rem;
            line-height: 1.6;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    # 2. Glowing Brand Header
    st.markdown(
        """
        <div class="brand-header">
            <div class="brand-title">🛒 SmartBasket AI</div>
            <div class="brand-subtitle">LangGraph Autonomous Multi-Agent Multi-Store Grocery Optimization Workflow</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 3. Sidebar Configuration
    st.sidebar.markdown("### 🔑 Target Verification")
    env_api_key = os.environ.get("GEMINI_API_KEY", "")
    is_key_loaded = env_api_key != "" and env_api_key != "your_gemini_api_key_here"
    
    if is_key_loaded:
        st.sidebar.success("Core LLM Node Securely Connected.")
        api_key = st.sidebar.text_input("Override Target Engine Key", type="password", value=env_api_key)
    else:
        api_key = st.sidebar.text_input("Gemini API Node Key", type="password", placeholder="AI key expected...")
        
    if api_key:
        os.environ["GEMINI_API_KEY"] = api_key

    # Smooth Gradient Divider in Sidebar
    st.sidebar.markdown('<div class="gradient-divider"></div>', unsafe_allow_html=True)
    
    st.sidebar.markdown("### ⚙️ Engine Directives")
    st.sidebar.info(
        "Queries are captured by a supervisory routing agent that unpacks budgetary limits, localized pax constraints, and operational shopping preferences."
    )
    st.sidebar.markdown(
        """
        **Verified Distribution Channels:**
        * 🟢 Keells Super
        * 🔴 Cargills Food City
        * 🔵 Sunil Stores (Local)
        """
    )
    st.sidebar.markdown('<div class="gradient-divider"></div>', unsafe_allow_html=True)
    st.sidebar.caption("TEAM36_DARK_HORSE • AGENTRIX26")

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

    # 5. Side-by-Side Content Configuration
    col_chat, col_dash = st.columns([5, 7], gap="large")

    with col_chat:
        st.markdown("### 💬 Interactive Strategy Agent")
        
        chat_container = st.container(height=540)
        with chat_container:
            for msg in st.session_state.messages:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

        user_query = st.chat_input("Input plan metrics or target item arrays...")

        if user_query:
            st.session_state.messages.append({"role": "user", "content": user_query})
            
            with chat_container:
                with st.chat_message("user"):
                    st.markdown(user_query)
                    
            with chat_container:
                with st.chat_message("assistant"):
                    status_placeholder = st.empty()
                    
                    # Creative Agentic Progress Matrix Loop
                    steps = [
                        ("🤖 Supervisor Node", "Extracting constraints, travel thresholds, and optimization modes..."),
                        ("📅 Scheduler Engine", "Running combinatorial recipes mapping daily variant sets..."),
                        ("🛒 Ingredient Linker", "Re-scaling compound ingredients arrays against family density..."),
                        ("💸 Linear Cost Matrix Optimizer", "Evaluating multi-store travel distance vs shelf item costs...")
                    ]
                    
                    for idx, (agent_name, task) in enumerate(steps):
                        pills_html = "<div style='margin-bottom:12px;'>"
                        for i, (name, _) in enumerate(steps):
                            active_cls = "agent-active" if i == idx else ""
                            pills_html += f'<span class="agent-pill {active_cls}">{name}</span>'
                        pills_html += "</div>"
                        
                        status_placeholder.markdown(
                            f"{pills_html}<p style='font-size:0.9rem; color:#A0AEC0 !important;'>⚡ <b>Active:</b> {task}</p>", 
                            unsafe_allow_html=True
                        )
                        time.sleep(0.7)
                        
                    try:
                        app = create_workflow()
                        result = app.invoke({"user_request": user_query})
                        
                        st.session_state.last_result = result
                        intent = result.get("intent", "meal_planning")
                        
                        if intent in ["greeting", "help", "general_conversation"]:
                            status_placeholder.success("🚀 Request processed successfully!")
                            response_text = result.get("reasoning", "")
                            st.session_state.messages.append({"role": "assistant", "content": response_text})
                            st.write(response_text)
                        else:
                            status_placeholder.success("🚀 Optimization Matrices Restructured Successfully!")
                            stores_list = result.get('shopping_plan', {}).get('stores_visited', [])
                            stores_str = ", ".join(stores_list) if stores_list else "Selected stores"
                            
                            if intent == "shopping_list":
                                response_text = (
                                    f"I have successfully optimized your requested grocery list. "
                                    f"The total optimized cost is **Rs. {result.get('total_cost', 0.0):,.2f} LKR** shopping from **{stores_str}**.\n\n"
                                    f"Please review the detailed tabs on the right dashboard to view the complete side-by-side grocery comparison and checklist."
                                )
                            else:
                                response_text = (
                                    f"I have successfully generated your customized SmartBasket plan. "
                                    f"The total optimized cost is **Rs. {result.get('total_cost', 0.0):,.2f} LKR** shopping from **{stores_str}**.\n\n"
                                    f"Please review the detailed tabs on the right dashboard to view the Meal Schedule, complete side-by-side grocery comparison, and checklist."
                                )
                            st.session_state.messages.append({"role": "assistant", "content": response_text})
                            st.write(response_text)
                        
                    except Exception as e:
                        status_placeholder.error(f"❌ Core Exception Identified: {e}")
                        st.session_state.messages.append({"role": "assistant", "content": f"Sorry, I encountered an error: {e}"})
                        st.write(f"Sorry, I encountered an error: {e}")
                        
            st.rerun()

    with col_dash:
        st.markdown("### 📊 Live Optimization Matrix Workspace")
        
        result = st.session_state.last_result
        intent = result.get("intent", "") if result else ""
        
        if not result or intent in ["greeting", "help", "general_conversation"]:
            st.markdown(
                """
                <div style="background-color: #0F172A; border: 2px dashed #334155; border-radius: 16px; padding: 75px 40px; text-align: center; margin-top: 1rem;">
                    <span style="font-size: 3.5rem;">🧠</span>
                    <h4 style="margin: 15px 0 5px 0; color: #FFFFFF !important; font-weight: 700;">Optimization Profile Suspended</h4>
                    <p style="font-size: 0.9rem; max-width: 440px; margin: 0 auto; color: #94A3B8 !important; line-height:1.6;">
                        Initiate a sequence via the strategist node interface on the left (e.g. <i>"Plan meals for a family of 4"</i> or <i>"Shopping list for 1kg rice, 500g dhal"</i>) to display automated store pricing matrices.
                    </p>
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            budget = result.get("budget", 10000.0)
            family_size = result.get("family_size", 4)
            days = result.get("days", 7)
            shopping_mode = result.get("shopping_mode", "Balanced")
            total_cost = result.get("total_cost", 0.0)
            
            is_over_budget = total_cost > budget
            budget_delta = total_cost - budget
            
            m_cols = st.columns(4)
            m_cols[0].metric(label="👨‍👩‍👧‍👦 Active Constraints", value=f"{family_size} Pax")
            m_cols[1].metric(label="📅 Plan Window", value=f"{days} Days")
            m_cols[2].metric(label="💵 Target Ceiling", value=f"Rs. {budget:,.0f}")
            
            if is_over_budget:
                m_cols[3].metric(label="💰 Cost Footprint", value=f"Rs. {total_cost:,.2f}", delta=f"Rs. {budget_delta:,.2f} Exceeded", delta_color="inverse")
            else:
                m_cols[3].metric(label="💰 Cost Footprint", value=f"Rs. {total_cost:,.2f}", delta=f"Rs. {budget - total_cost:,.2f} Retained", delta_color="normal")
                
            # Inter-dashboard Gradient Divider Line
            st.markdown('<div class="gradient-divider"></div>', unsafe_allow_html=True)

            if intent == "shopping_list":
                tab_basket, tab_checklist = st.tabs(["🛒 Retailer Price Matrix", "📋 Stockroom Verification"])
                tab2 = tab_basket
                tab3 = tab_checklist
            else:
                tab_schedule, tab_basket, tab_checklist = st.tabs(["🗓️ Targeted Daily Schedule", "🛒 Retailer Price Matrix", "📋 Stockroom Verification"])
                tab1 = tab_schedule
                tab2 = tab_basket
                tab3 = tab_checklist
                
                # TAB 1: Structural Schedule Mapping
                with tab1:
                    st.markdown("<p style='font-size:1rem; font-weight:700; color:#E2E8F0; margin: 12px 0;'>Automated Caloric Distribution Schedule</p>", unsafe_allow_html=True)
                    meal_plan = result.get("meal_plan", [])
                    
                    if meal_plan:
                        grouped_plan = {}
                        for item in meal_plan:
                            day = item.get("day", 1)
                            if day not in grouped_plan:
                                grouped_plan[day] = []
                            grouped_plan[day].append(item)
                        
                        for d in sorted(grouped_plan.keys()):
                            st.markdown(f"**🗓️ Segment Timeline Horizon: Day {d}**")
                            day_meals = grouped_plan[d]
                            
                            b_list = [m for m in day_meals if m.get("meal", "").lower() == "breakfast"]
                            l_list = [m for m in day_meals if m.get("meal", "").lower() == "lunch"]
                            d_list = [m for m in day_meals if m.get("meal", "").lower() == "dinner"]
                            
                            cols = st.columns(3)
                            with cols[0]:
                                st.markdown('<div class="schedule-card"><span class="meal-tag tag-breakfast">Breakfast</span>', unsafe_allow_html=True)
                                for m in b_list:
                                    st.markdown(f"<p style='margin: 0 0 6px 0; font-size:0.88rem; color:#94A3B8 !important;'>• {m.get('recipe')}</p>", unsafe_allow_html=True)
                                st.markdown('</div>', unsafe_allow_html=True)
                            with cols[1]:
                                st.markdown('<div class="schedule-card"><span class="meal-tag tag-lunch">Lunch</span>', unsafe_allow_html=True)
                                for m in l_list:
                                    st.markdown(f"<p style='margin: 0 0 6px 0; font-size:0.88rem; color:#94A3B8 !important;'>• {m.get('recipe')}</p>", unsafe_allow_html=True)
                                st.markdown('</div>', unsafe_allow_html=True)
                            with cols[2]:
                                st.markdown('<div class="schedule-card"><span class="meal-tag tag-dinner">Dinner</span>', unsafe_allow_html=True)
                                for m in d_list:
                                    st.markdown(f"<p style='margin: 0 0 6px 0; font-size:0.88rem; color:#94A3B8 !important;'>• {m.get('recipe')}</p>", unsafe_allow_html=True)
                                st.markdown('</div>', unsafe_allow_html=True)
                            st.markdown('<div style="margin-bottom: 1rem;"></div>', unsafe_allow_html=True)
                    else:
                        st.warning("No structural calendar schedules mapped.")

            # TAB 2: Clean Cross-Comparison Supplier Table
            with tab2:
                st.markdown("<p style='font-size:1rem; font-weight:700; color:#E2E8F0; margin: 12px 0;'>Competitive Supplier Pricing Evaluator</p>", unsafe_allow_html=True)
                
                shopping_plan = result.get("shopping_plan", {})
                stores_visited = shopping_plan.get("stores_visited", [])
                product_cost = shopping_plan.get("product_cost", 0.0)
                travel_cost = shopping_plan.get("travel_cost", 0.0)
                
                sub_col1, sub_col2 = st.columns(2)
                sub_col1.metric("📦 Cumulative Products Base", f"Rs. {product_cost:,.2f}")
                sub_col2.metric("🚗 Logistics Variable Overheads", f"Rs. {travel_cost:,.2f}")
                
                visited_badges_html = ""
                for store in stores_visited:
                    cls = "vendor-keells" if "keells" in store.lower() else ("vendor-cargills" if "cargills" in store.lower() else "vendor-sunil")
                    visited_badges_html += f'<span class="vendor-badge {cls}" style="margin-right:6px;">{store}</span>'
                
                st.markdown(
                    f"""
                    <div style="background-color: #0F172A; border-radius: 8px; padding: 12px 16px; border: 1px solid #1E293B; margin:12px 0; display:flex; align-items:center; gap:10px;">
                        <span style="font-weight:600; font-size:0.88rem; color:#94A3B8 !important;">📍 Selected Logistics Path:</span>
                        <div>{visited_badges_html}</div>
                        <span style="font-size:0.82rem; color:#64748B !important; margin-left:auto;">[Profile Mode: {shopping_mode}]</span>
                    </div>
                    """, 
                    unsafe_allow_html=True
                )
                
                items_list = shopping_plan.get("items", [])
                if items_list:
                    table_html = """
                    <table class="matrix-table">
                      <thead>
                        <tr>
                          <th>Item Group</th>
                          <th>Qty Required</th>
                          <th>Identified Store Variant Match</th>
                          <th>Keells</th>
                          <th>Cargills</th>
                          <th>Sunil Stores</th>
                          <th>Selected Target</th>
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
                                    prices_str[store] = f'<span class="highlight-cell">Rs. {price_val:,.2f}</span>'
                                else:
                                    prices_str[store] = f"Rs. {price_val:,.2f}"
                            else:
                                prices_str[store] = '<span style="color:#475569 !important;">-</span>'
                        
                        badge_cls = "vendor-keells" if "keells" in chosen_vendor.lower() else ("vendor-cargills" if "cargills" in chosen_vendor.lower() else "vendor-sunil")
                        vendor_badge_html = f'<span class="vendor-badge {badge_cls}">{chosen_vendor}</span>'
                                
                        table_html += f"""
                        <tr>
                          <td><strong>{ing_name}</strong></td>
                          <td style="font-weight:600; color:#E2E8F0 !important;">{qty}</td>
                          <td style="font-size: 0.78rem; color: #64748B !important; font-style: italic;">{matched_prod}</td>
                          <td>{prices_str.get('Keells')}</td>
                          <td>{prices_str.get('Cargills')}</td>
                          <td>{prices_str.get('Sunil Stores')}</td>
                          <td>{vendor_badge_html}</td>
                        </tr>
                        """
                    table_html += "</tbody></table>"
                    st.markdown(table_html, unsafe_allow_html=True)
                else:
                    st.warning("No product distribution records generated.")
                
                reasoning = result.get("reasoning", "")
                if reasoning:
                    st.markdown(f'<div class="creative-reasoning">✨ <b>Optimizer Engine Logic Context:</b><br/>{reasoning}</div>', unsafe_allow_html=True)

            # TAB 3: Checklist
            with tab3:
                st.markdown("<p style='font-size:1rem; font-weight:700; color:#E2E8F0; margin: 12px 0;'>Stockroom Deduction Check</p>", unsafe_allow_html=True)
                st.info("Check items you already have inside your home storage matrix to deduct them from procurement lines.")
                
                ingredients = result.get("ingredients", [])
                if ingredients:
                    half = (len(ingredients) + 1) // 2
                    c_cols = st.columns(2)
                    for idx, item in enumerate(ingredients):
                        col = c_cols[0] if idx < half else c_cols[1]
                        with col:
                            st.checkbox(f"{item.get('name')} ({item.get('quantity')})", key=f"checklist_item_{idx}")
                else:
                    st.warning("No raw element summaries cataloged.")


if __name__ == "__main__":
    main()