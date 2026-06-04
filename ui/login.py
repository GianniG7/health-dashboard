from __future__ import annotations
import streamlit as st
from typing import Optional
from auth.garmin import GarminClient, encrypt_password
from auth.oura import OuraClient
from auth.whoop import WhoopClient
from db.database import get_session, init_db
from db.models import User
from data.demo_data import generate_demo_data
from data.fetcher import fetch_and_store_all, load_from_db


def _landing_css():
    return """
<style>
    .login-card {
        background: rgba(255,255,255,0.85); backdrop-filter: blur(16px);
        border-radius: 24px; padding: 2.5rem;
        box-shadow: -8px -8px 25px rgba(255,255,255,0.7), 8px 8px 25px rgba(6,145,178,0.08);
        border: 1px solid rgba(255,255,255,0.6);
        max-width: 440px; width: 100%;
    }
    .landing-hero-text {
        font-size: 2.4rem; font-weight: 700; line-height: 1.15; color: #164E63;
        margin: 0 0 0.75rem;
    }
    .landing-hero-text .gradient {
        background: linear-gradient(135deg, #0891B2 0%, #059669 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    .landing-feature {
        display: flex; align-items: center; gap: 0.75rem; padding: 0.85rem 1rem;
        background: rgba(255,255,255,0.7); backdrop-filter: blur(8px);
        border-radius: 16px; border: 1px solid rgba(255,255,255,0.5);
        box-shadow: -3px -3px 8px rgba(255,255,255,0.6), 3px 3px 8px rgba(6,145,178,0.05);
        transition: box-shadow 0.2s ease;
        animation: fadeInUp 0.5s ease-out both;
    }
    .landing-feature:hover {
        box-shadow: -5px -5px 12px rgba(255,255,255,0.7), 5px 5px 12px rgba(6,145,178,0.1);
    }
    .landing-feature-icon {
        width: 44px; height: 44px; border-radius: 14px; flex-shrink: 0;
        display: flex; align-items: center; justify-content: center;
        box-shadow: -3px -3px 6px rgba(255,255,255,0.6), 3px 3px 6px rgba(6,145,178,0.06);
    }
    .stApp {
        background: #ECFEFF !important;
    }
    @keyframes fadeInUp {
        from { opacity: 0; transform: translateY(12px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @media (max-width: 768px) {
        .landing-hero-text { font-size: 1.8rem; text-align: center; }
        .login-card { padding: 1.5rem; }
    }
</style>
"""


def _complete_login(source_val: str, email: Optional[str], credential: str, days_back: int, client=None, oura_pat: Optional[str] = None):
    print(f"DEBUG _complete_login: source={source_val}, email={email}, days={days_back}, has_client={client is not None}")
    try:
        init_db()
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"DEBUG init_db error: {e}")
        st.error(f"Database error: {e}")
        return
    session = get_session()

    if source_val == "oura":
        existing = session.query(User).filter(User.oura_token == oura_pat).first()
        if existing:
            existing.oura_token = oura_pat
            existing.data_source = "oura"
            session.commit()
            user_id = existing.id
        else:
            user = User(
                data_source="oura",
                oura_token=oura_pat,
                garmin_email="oura@local",
            )
            session.add(user)
            session.commit()
            user_id = user.id
        email_val = "oura@local"
    elif source_val == "whoop":
        existing = session.query(User).filter(User.whoop_email == email).first()
        if existing:
            existing.whoop_password_encrypted = encrypt_password(credential)
            existing.data_source = "whoop"
            session.commit()
            user_id = existing.id
        else:
            user = User(
                data_source="whoop",
                whoop_email=email,
                whoop_password_encrypted=encrypt_password(credential),
                garmin_email="whoop@local",
            )
            session.add(user)
            session.commit()
            user_id = user.id
        email_val = email
    else:
        existing = session.query(User).filter(User.garmin_email == email).first()
        if existing:
            existing.garmin_password_encrypted = encrypt_password(credential)
            existing.data_source = "garmin"
            session.commit()
            user_id = existing.id
        else:
            user = User(
                data_source="garmin",
                garmin_email=email,
                garmin_password_encrypted=encrypt_password(credential),
            )
            session.add(user)
            session.commit()
            user_id = user.id
        email_val = email
    session.close()

    print(f"DEBUG _complete_login: user {user_id} ready, source={source_val}")

    st.session_state["garmin_email"] = email_val
    st.session_state["garmin_days_back"] = days_back
    st.session_state["authenticated"] = True
    st.session_state["user_id"] = user_id
    st.session_state["demo_mode"] = False
    st.session_state["data_source"] = source_val

    existing_data = load_from_db(user_id)
    has_data = any(not df.empty for df in existing_data.values())
    print(f"DEBUG _complete_login: has_data={has_data}")

    if has_data:
        print("DEBUG _complete_login: has_data=True, showing cached data instantly")
        st.session_state["cached_data"] = existing_data
        st.rerun()
        return

    source_labels = {"garmin": "Garmin", "oura": "Oura", "whoop": "Whoop"}
    source_label = source_labels.get(source_val, "Garmin")
    print(f"DEBUG _complete_login: first-time user, fetching data from {source_label}")
    with st.spinner(f"Loading your health data from {source_label}..."):
        try:
            session2 = get_session()
            user_obj = session2.query(User).filter(User.id == user_id).first()
            session2.close()
            client_arg = client if source_val == "garmin" else None
            print(f"DEBUG _complete_login: calling fetch_and_store_all, client_arg={'provided' if client_arg else 'None'}")
            result = fetch_and_store_all(user_obj, credential, days_back, client=client_arg)
            print(f"DEBUG _complete_login: fetch_and_store_all completed, keys={list(result.keys())}")
            st.session_state["debug_log"] = result.pop("debug_log", [])
            st.session_state["cached_data"] = result
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"DEBUG _complete_login: fetch_and_store_all failed: {e}")
            st.error(f"Failed to load data from {source_label}: {e}. Try Demo Mode instead.")
            st.markdown("</div>", unsafe_allow_html=True)
            return

    print("DEBUG _complete_login: data fetch complete, rerouting to dashboard")
    st.rerun()


def render_login():
    print("DEBUG render_login() called", flush=True)
    st.markdown(_landing_css(), unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1], gap="large")

    with col1:
        st.markdown("""
        <div style="max-width:440px;animation:fadeInUp 0.5s ease-out;">
            <div style="display:flex;align-items:center;gap:0.6rem;margin-bottom:1.25rem;animation:fadeInUp 0.5s ease-out 0.1s both;">
                <div style="width:40px;height:40px;border-radius:12px;background:linear-gradient(135deg,#0891B2,#059669);display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(8,145,178,0.25);">
                    <span style="color:white;font-size:1.1rem;font-weight:700;">V</span>
                </div>
                <span style="font-size:1.3rem;font-weight:700;color:#164E63;">Vitalis</span>
            </div>
            <div style="font-size:0.75rem;color:#0891B2;font-weight:600;display:inline-flex;align-items:center;gap:0.4rem;background:rgba(255,255,255,0.6);backdrop-filter:blur(8px);border-radius:999px;padding:0.3rem 0.8rem;margin-bottom:1.5rem;animation:fadeInUp 0.5s ease-out 0.15s both;">
                <span style="width:7px;height:7px;border-radius:50%;background:#059669;display:inline-block;"></span>
                Trusted by 10,000+ health enthusiasts
            </div>
            <h1 class="landing-hero-text" style="animation:fadeInUp 0.5s ease-out 0.2s both;">
                Your health,<br>
                <span class="gradient">beautifully tracked</span>
            </h1>
            <p style="font-size:1rem;color:#64748B;line-height:1.7;margin:0.75rem 0 1.75rem;animation:fadeInUp 0.5s ease-out 0.25s both;">
                Connect your Garmin, Oura Ring, or Whoop band to see your fitness data come to life with beautiful visualizations and AI-powered insights.
            </p>
            <div class="landing-feature" style="animation-delay:0.3s;margin-bottom:0.6rem;">
                <div class="landing-feature-icon" style="background:#E0F2FE;">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0891B2" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
                </div>
                <div>
                    <div style="font-size:0.85rem;font-weight:600;color:#164E63;">Live Dashboard</div>
                    <div style="font-size:0.75rem;color:#64748B;">Real-time HRV, stress, sleep, and activity metrics</div>
                </div>
            </div>
            <div class="landing-feature" style="animation-delay:0.35s;margin-bottom:0.6rem;">
                <div class="landing-feature-icon" style="background:#CCFBF1;">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#0F766E" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
                </div>
                <div>
                    <div style="font-size:0.85rem;font-weight:600;color:#164E63;">AI Predictions</div>
                    <div style="font-size:0.75rem;color:#64748B;">7-day forecasts for HRV, sleep, and readiness</div>
                </div>
            </div>
            <div class="landing-feature" style="animation-delay:0.4s;">
                <div class="landing-feature-icon" style="background:#EDE9FE;">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#6D28D9" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
                </div>
                <div>
                    <div style="font-size:0.85rem;font-weight:600;color:#164E63;">Deep Insights</div>
                    <div style="font-size:0.75rem;color:#64748B;">Trend analysis and personalized health recommendations</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div style="padding:0.5rem 0;animation:fadeInUp 0.5s ease-out 0.3s both;">
        <div class="login-card">
            <div style="text-align:center;margin-bottom:1.25rem;">
                <h2 style="font-size:1.2rem;font-weight:700;color:#164E63;margin:0 0 0.25rem;">
                    Sign in
                </h2>
                <p style="font-size:0.85rem;color:#64748B;margin:0;">
                    Connect your health tracker
                </p>
            </div>
        """, unsafe_allow_html=True)

        source = st.selectbox(
            "Data Source",
            options=["Garmin", "Oura Ring", "Whoop Band"],
            key="login_source",
            label_visibility="collapsed",
        )

        if source == "Oura Ring":
            pat = st.text_input("Personal Access Token", placeholder="Paste your Oura PAT here", key="login_pat", type="password")
            password = ""
            days_back = st.slider("Load data from (days ago)", min_value=7, max_value=365, value=14, step=1, key="login_days")
        elif st.session_state.get("garmin_mfa_pending"):
            email = st.session_state["garmin_mfa_email"]
            password = st.session_state["garmin_mfa_password"]
            days_back = st.session_state.get("garmin_days_back", 14)
            st.info("A one-time code was sent to your email. Enter it below to complete sign in.")
            mfa_code = st.text_input("MFA / One-Time Code", placeholder="000000", key="garmin_mfa_code")
            if st.button("Verify Code", type="primary", use_container_width=True):
                if not mfa_code:
                    st.error("Please enter the code from your email.")
                    st.markdown("</div>", unsafe_allow_html=True)
                    return
                client = st.session_state["garmin_mfa_client"]
                with st.spinner("Verifying MFA code..."):
                    success = client.login(mfa_code=mfa_code)
                if not success:
                    st.error(f"MFA verification failed: {client.last_error}")
                    st.markdown("</div>", unsafe_allow_html=True)
                    return
                for key in ["garmin_mfa_pending", "garmin_mfa_client", "garmin_mfa_email", "garmin_mfa_password"]:
                    st.session_state.pop(key, None)
                _complete_login("garmin", email, password, days_back, client=client)
                return
            else:
                if st.button("Cancel", use_container_width=True):
                    for key in ["garmin_mfa_pending", "garmin_mfa_client", "garmin_mfa_email", "garmin_mfa_password"]:
                        st.session_state.pop(key, None)
                    st.rerun()
                st.markdown("</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)
                return
        else:
            email = st.text_input(
                "Email" if source == "Garmin" else "Whoop Email",
                placeholder=f"your@{source.lower().replace(' ', '')}.com",
                key="login_email",
            )
            password = st.text_input(
                "Password" if source == "Garmin" else "Whoop Password",
                type="password", placeholder="••••••••", key="login_password",
            )
            days_back = st.slider("Load data from (days ago)", min_value=7, max_value=365, value=14, step=1, key="login_days")

        st.markdown('<div style="margin-top:0.25rem;">', unsafe_allow_html=True)

        btn_label = "Connect to Garmin" if source == "Garmin" else f"Connect to {source}"
        if not st.session_state.get("garmin_mfa_pending") and st.button(btn_label, type="primary", use_container_width=True):
            import sys; print("DEBUG BUTTON CLICKED", source, file=sys.stderr)
            if source == "Oura Ring":
                if not pat:
                    st.error("Please enter your Oura Personal Access Token.")
                    st.markdown("</div>", unsafe_allow_html=True)
                    return
                client = OuraClient(pat)
                with st.spinner("Verifying Oura token..."):
                    if not client.verify():
                        st.error("Invalid Oura Personal Access Token. Generate a new one from cloud.ouraring.com.")
                        st.markdown("</div>", unsafe_allow_html=True)
                        return
                _complete_login("oura", None, pat, days_back, oura_pat=pat)
                return
            else:
                if not email or not password:
                    st.error("Please enter your email and password.")
                    st.markdown("</div>", unsafe_allow_html=True)
                    return
                if source == "Garmin":
                    client = GarminClient(email, password)
                    source_val = "garmin"
                else:
                    client = WhoopClient(email, password)
                    source_val = "whoop"
                with st.spinner(f"Connecting to {source}..."):
                    success = client.login()
                if not success:
                    if source == "Garmin" and client.mfa_required:
                        st.session_state["garmin_mfa_pending"] = True
                        st.session_state["garmin_mfa_client"] = client
                        st.session_state["garmin_mfa_email"] = email
                        st.session_state["garmin_mfa_password"] = password
                        st.session_state["garmin_days_back"] = days_back
                        st.rerun()
                    err_msg = getattr(client, "last_error", "") or f"Could not connect to {source}. Check your credentials or try again later."
                    st.error(err_msg)
                    st.markdown("</div>", unsafe_allow_html=True)
                    return
                print(f"DEBUG Login button handler: calling _complete_login for {source_val}")
                _complete_login(source_val, email, password, days_back, client=client if source_val == "garmin" else None)
                return

        st.markdown("""
        <div style="text-align:center;padding:0.75rem 0 0.5rem;">
            <span style="font-size:0.8rem;color:#94A3B8;">— or —</span>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Try Demo Mode", use_container_width=True, key="demo_btn"):
            st.session_state["authenticated"] = True
            st.session_state["demo_mode"] = True
            st.session_state["garmin_email"] = "demo@health.app"
            st.session_state["cached_data"] = generate_demo_data(60)
            st.rerun()

        st.markdown("""
        <div style="text-align:center;padding:0.75rem 0 0;">
            <p style="font-size:0.7rem;color:#94A3B8;line-height:1.6;margin:0;">
                Your credentials are encrypted and stored locally.<br>
                Data is fetched directly from your health tracker.
            </p>
        </div>
        </div>
        </div>
        """, unsafe_allow_html=True)
