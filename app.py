import streamlit as st
import pandas as pd
import numpy as np
import requests
import os
import folium
from streamlit_folium import st_folium
from sklearn.linear_model import LinearRegression

# ================= CONFIG =================
st.set_page_config(page_title="Smart Blood AI Hospital", layout="wide")

# ================= SESSION =================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ================= LOAD DATA =================
def load_data():
    if not os.path.exists("donors_dataset.csv"):
        return pd.DataFrame(columns=["donor_id","name","blood_group","city","phone","eligible"])

    df = pd.read_csv("donors_dataset.csv")
    df.columns = df.columns.str.lower()
    return df

df = load_data()

# ================= ML MODEL (BLOOD DEMAND PREDICTION) =================
def train_model():
    # synthetic dataset (real hospitals use historical data)
    data = pd.DataFrame({
        "day": np.arange(1, 31),
        "requests": [5,7,6,8,10,12,11,13,15,14,18,20,22,21,19,25,27,30,28,26,24,23,21,20,18,17,16,15,14,13]
    })

    X = data[["day"]]
    y = data["requests"]

    model = LinearRegression()
    model.fit(X, y)
    return model

model = train_model()

def predict_demand(day):
    return model.predict([[day]])[0]

# ================= AI SCORE =================
def ai_score(row):
    score = 0
    if row["eligible"].lower() == "yes":
        score += 50
    if len(str(row["city"])) > 0:
        score += 20
    return score

# ================= PAYMENT (RAZORPAY DEMO LINK) =================
def payment_ui():
    st.title("💳 Hospital Subscription")

    st.info("Real payment gateway integration (Razorpay-ready structure)")

    plan = st.selectbox("Plan", ["Basic ₹199", "Pro ₹499", "Hospital ₹999"])
    amount = int(plan.split("₹")[1])

    st.write(f"Amount: ₹{amount}")

    st.markdown("### 🔗 Pay using Razorpay (Demo Link)")
    st.code("https://rzp.io/l/your-payment-link")

    st.warning("Replace with your Razorpay LIVE KEY in production")

# ================= LOGIN =================
def login():
    st.title("🏥 Smart Blood AI Hospital System")

    u = st.text_input("Username")
    p = st.text_input("Password", type="password")

    if st.button("Login"):
        if u and p:
            st.session_state.logged_in = True
            st.rerun()

# ================= DONOR MAP =================
def donor_map():
    st.title("📍 Live Donor Map")

    m = folium.Map(location=[18.5204, 73.8567], zoom_start=6)

    sample_locations = [
        (18.5204, 73.8567, "Pune Donor"),
        (19.0760, 72.8777, "Mumbai Donor"),
        (28.7041, 77.1025, "Delhi Donor")
    ]

    for lat, lon, name in sample_locations:
        folium.Marker([lat, lon], popup=name).add_to(m)

    st_folium(m, width=700, height=500)

# ================= DASHBOARD =================
def dashboard():
    st.title("📊 Hospital Dashboard")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Donors", len(df))
    col2.metric("Eligible Donors", len(df[df["eligible"] == "yes"]))
    col3.metric("Cities Covered", df["city"].nunique())

# ================= MAIN APP =================
def app():

    menu = st.sidebar.selectbox(
        "Menu",
        [
            "Dashboard",
            "Predict Blood Demand",
            "Donor Map",
            "Payment System"
        ]
    )

    # ---------------- DASHBOARD ----------------
    if menu == "Dashboard":
        dashboard()

    # ---------------- AI PREDICTION ----------------
    elif menu == "Predict Blood Demand":
        st.title("🧠 AI Blood Demand Prediction")

        day = st.slider("Select Day", 1, 30)

        prediction = predict_demand(day)

        st.success(f"Predicted Blood Requests: {int(prediction)}")

        st.line_chart(pd.DataFrame({
            "day": list(range(1,31)),
            "requests": [predict_demand(i) for i in range(1,31)]
        }))

    # ---------------- MAP ----------------
    elif menu == "Donor Map":
        donor_map()

    # ---------------- PAYMENT ----------------
    elif menu == "Payment System":
        payment_ui()

# ================= RUN =================
login()

if st.session_state.logged_in:
    app()