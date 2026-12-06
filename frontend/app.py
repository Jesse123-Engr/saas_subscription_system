import streamlit as st
import requests
from datetime import datetime

# ---------------- CONFIGURATION ----------------

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Subscript | SaaS Management",
    page_icon="💳",
    layout="wide"
)

# ---------------- SESSION STATE ----------------

defaults = {
    "token": None,
    "customer_name": None,
    "customer_id": None,
    "page": "Login",
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ---------------- API FUNCTIONS ----------------

def api_request(method, endpoint, data=None, authenticated=False):
    headers = {}

    if authenticated and st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"

    try:
        response = requests.request(
            method=method,
            url=f"{API_URL}{endpoint}",
            json=data,
            headers=headers,
            timeout=30,
        )

        try:
            result = response.json()
        except ValueError:
            result = {"detail": response.text or "The server returned an invalid response."}

        if response.ok:
            return result

        if response.status_code == 401 and authenticated:
            st.error("Your session has expired. Please log in again.")
            st.session_state.token = None
            st.session_state.customer_name = None
            st.session_state.customer_id = None
            st.session_state.page = "Login"
            st.rerun()

        detail = result.get("detail", "Request failed") if isinstance(result, dict) else "Request failed"
        st.error(str(detail))

    except requests.RequestException as error:
        st.error(f"Could not connect to the backend: {error}")

    return None


def format_date(value):
    """Format an API date safely for display."""
    if not value:
        return "Not available"

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.strftime("%d %B %Y")
    except (ValueError, AttributeError):
        return str(value)


def load_plans():
    result = api_request("GET", "/plans/")
    return result if isinstance(result, list) else []


def load_subscriptions():
    result = api_request("GET", "/subscriptions/", authenticated=True)
    return result if isinstance(result, list) else []


# ---------------- CUSTOM STYLING ----------------

st.markdown("""
<style>
.stApp {
    background-color: #f4f7fb;
}
header {
    background-color: transparent !important;
}
.main-title {
    font-size: 38px;
    font-weight: 800;
    color: #102344;
}
.subtitle {
    color: #64748b;
    font-size: 16px;
}
div.stButton > button {
    background-color: #1d4ed8;
    color: white;
    border-radius: 8px;
    border: none;
    padding: 10px 20px;
    font-weight: bold;
}
div.stButton > button:hover {
    background-color: #102344;
    color: white;
}
</style>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------

with st.sidebar:
    st.markdown("# 💳 SUBSCRIPT")
    st.caption("Subscription Management Platform")
    st.divider()

    if st.session_state.token:
        st.success(f"Welcome, {st.session_state.customer_name}")

        if st.button("Dashboard", use_container_width=True):
            st.session_state.page = "Dashboard"
            st.rerun()

        if st.button("Subscription Plans", use_container_width=True):
            st.session_state.page = "Plans"
            st.rerun()

        if st.button("My Subscriptions", use_container_width=True):
            st.session_state.page = "Subscriptions"
            st.rerun()

        st.divider()

        if st.button("Logout", use_container_width=True):
            for key, value in defaults.items():
                st.session_state[key] = value
            st.rerun()
    else:
        st.info("Please log in to access your account.")


# ---------------- AUTHENTICATION ----------------

if not st.session_state.token:
    st.markdown(
        '<p class="main-title">SUBSCRIPT</p>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<p class="subtitle">Manage your subscriptions with ease.</p>',
        unsafe_allow_html=True
    )

    login_tab, register_tab = st.tabs(["Login", "Create Account"])

    with login_tab:
        st.subheader("Welcome Back")
        email = st.text_input("Email Address", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")

        if st.button("Login", key="login_button"):
            if not email or not password:
                st.warning("Please enter your email and password.")
            else:
                result = api_request(
                    "POST",
                    "/customers/login",
                    {"email": email, "password": password},
                )

                if result and result.get("access_token"):
                    st.session_state.token = result["access_token"]
                    st.session_state.customer_name = result.get("full_name", "Customer")
                    st.session_state.customer_id = result.get("customer_id")
                    st.session_state.page = "Dashboard"
                    st.success("Login successful!")
                    st.rerun()
                elif result:
                    st.error("The login response did not contain an access token.")

    with register_tab:
        st.subheader("Create Your Account")
        full_name = st.text_input("Full Name", key="register_name")
        reg_email = st.text_input("Email Address", key="register_email")
        reg_password = st.text_input("Password", type="password", key="register_password")
        confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password")

        if st.button("Create Account", key="register_button"):
            if not full_name or not reg_email or not reg_password:
                st.warning("Please complete all fields.")
            elif reg_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                result = api_request(
                    "POST",
                    "/customers/register",
                    {
                        "full_name": full_name,
                        "email": reg_email,
                        "password": reg_password,
                    },
                )
                if result:
                    st.success("Account created successfully! Please log in.")


# ---------------- AUTHENTICATED PAGES ----------------

else:
    # Load current data for pages that need it
    if st.session_state.page == "Dashboard":
        st.markdown('<p class="main-title">Dashboard</p>', unsafe_allow_html=True)
        st.write(f"Welcome back, **{st.session_state.customer_name}**!")

        subscriptions = load_subscriptions()
        plans = load_plans()
        plan_lookup = {plan["id"]: plan for plan in plans}

        active_count = sum(1 for item in subscriptions if item.get("status") == "active")
        pending_count = sum(1 for item in subscriptions if item.get("status") == "pending")

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Subscriptions", len(subscriptions))
        col2.metric("Active Subscriptions", active_count)
        col3.metric("Pending Subscriptions", pending_count)

        st.divider()
        st.subheader("Quick Actions")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Explore Plans", use_container_width=True):
                st.session_state.page = "Plans"
                st.rerun()
        with col2:
            if st.button("View Subscriptions", use_container_width=True):
                st.session_state.page = "Subscriptions"
                st.rerun()

        st.subheader("Recent Subscriptions")
        if subscriptions:
            for item in reversed(subscriptions[-5:]):
                plan = plan_lookup.get(item.get("plan_id"), {})
                plan_name = plan.get("name", f"Plan #{item.get('plan_id')}")
                st.write(
                    f"**Subscription #{item.get('id')}** — "
                    f"{plan_name} — Status: **{item.get('status', 'unknown').upper()}**"
                )
        else:
            st.info("You have not subscribed to any plan yet.")

    # ---------------- SUBSCRIPTION PLANS ----------------

    elif st.session_state.page == "Plans":
        st.markdown('<p class="main-title">Subscription Plans</p>', unsafe_allow_html=True)
        st.write("Choose a plan that works for you.")
        st.info("Choose a plan and your subscription will be activated immediately. No online payment is required.")

        plans = load_plans()
        subscriptions = load_subscriptions()
        has_current_subscription = any(
            item.get("status") in ("active", "pending")
            for item in subscriptions
        )

        available_plans = [
            plan for plan in plans
            if plan.get("is_active")
        ]

        if not available_plans:
            st.info("No active subscription plans are available.")
        else:
            columns = st.columns(min(3, len(available_plans)))

            for index, plan in enumerate(available_plans):
                with columns[index % len(columns)]:
                    with st.container(border=True):
                        st.subheader(plan.get("name", "Subscription Plan"))
                        st.markdown(f"## ₦{float(plan.get('price', 0)):,.2f}")
                        st.write(plan.get("description") or "Subscription plan")
                        st.write(f"**Billing cycle:** {plan.get('billing_cycle', 'N/A')}")
                        st.write(f"**Duration:** {plan.get('duration_days', 'N/A')} days")

                        if has_current_subscription:
                            st.button(
                                "Already Subscribed",
                                key=f"disabled_plan_{plan['id']}",
                                disabled=True,
                                use_container_width=True,
                            )
                        elif st.button(
                            f"Subscribe to {plan.get('name', 'Plan')}",
                            key=f"subscribe_plan_{plan['id']}",
                            use_container_width=True,
                        ):
                            result = api_request(
                                "POST",
                                f"/subscriptions/?plan_id={plan['id']}",
                                authenticated=True,
                            )

                            if result:
                                st.success(
                                    f"You are now subscribed to {plan.get('name', 'this plan')}!"
                                )
                                st.session_state.page = "Subscriptions"
                                st.rerun()

        if has_current_subscription:
            st.caption(
                "You already have an active or pending subscription. "
                "Cancel it before choosing another plan."
            )

    # ---------------- MY SUBSCRIPTIONS ----------------

    elif st.session_state.page == "Subscriptions":
        st.markdown('<p class="main-title">My Subscriptions</p>', unsafe_allow_html=True)

        subscriptions = load_subscriptions()
        plans = load_plans()
        plan_lookup = {plan["id"]: plan for plan in plans}

        if subscriptions:
            for item in reversed(subscriptions):
                plan = plan_lookup.get(item.get("plan_id"), {})
                plan_name = plan.get("name", f"Plan #{item.get('plan_id')}")
                plan_price = plan.get("price")

                with st.container(border=True):
                    st.subheader(f"Subscription #{item.get('id')}")

                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Plan:** {plan_name}")
                        if plan_price is not None:
                            st.write(f"**Price:** ₦{float(plan_price):,.2f}")
                        st.write(f"**Status:** {item.get('status', 'unknown').upper()}")

                    with col2:
                        st.write(f"**Start date:** {format_date(item.get('start_date'))}")
                        st.write(f"**Expiry date:** {format_date(item.get('end_date'))}")
                        st.write(f"**Duration:** {plan.get('duration_days', 'N/A')} days")

                    if item.get("status") in ("active", "pending"):
                        if st.button(
                            "Cancel Subscription",
                            key=f"cancel_subscription_{item['id']}",
                        ):
                            st.session_state[f"confirm_cancel_{item['id']}"] = True

                        if st.session_state.get(f"confirm_cancel_{item['id']}", False):
                            st.warning("Are you sure you want to cancel this subscription?")
                            confirm_col, back_col = st.columns(2)

                            with confirm_col:
                                if st.button(
                                    "Yes, cancel",
                                    key=f"confirm_yes_{item['id']}",
                                ):
                                    result = api_request(
                                        "PATCH",
                                        f"/subscriptions/{item['id']}/cancel",
                                        authenticated=True,
                                    )
                                    if result:
                                        st.session_state[f"confirm_cancel_{item['id']}"] = False
                                        st.success("Subscription cancelled successfully.")
                                        st.rerun()

                            with back_col:
                                if st.button(
                                    "Keep subscription",
                                    key=f"confirm_no_{item['id']}",
                                ):
                                    st.session_state[f"confirm_cancel_{item['id']}"] = False
                                    st.rerun()

                    st.divider()
        else:
            st.info("You have no subscriptions yet.")
            if st.button("Browse Subscription Plans"):
                st.session_state.page = "Plans"
                st.rerun()
