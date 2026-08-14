import streamlit as st
import pandas as pd
import os
import requests

st.set_page_config(page_title="Smart Blood AI", layout="wide")

# ================= CONFIG =================
BASE_URL = "https://your-actual-ngrok-link.ngrok-free.app"
API_KEY = "PASTE_YOUR_NEW_API_KEY_HERE"

# ================= SESSION =================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False

# ================= RESPONSE FILE =================
RESP_FILE = "responses.csv"

def save_response(donor_id, response):
    new = pd.DataFrame([{
        "donor_id": str(donor_id),
        "response": response
    }])

    if os.path.exists(RESP_FILE):
        new.to_csv(RESP_FILE, mode="a", header=False, index=False)
    else:
        new.to_csv(RESP_FILE, index=False)

def get_response(donor_id):
    if not os.path.exists(RESP_FILE):
        return None

    df = pd.read_csv(RESP_FILE)
    df["donor_id"] = df["donor_id"].astype(str)

    row = df[df["donor_id"] == str(donor_id)]

    if not row.empty:
        return row.iloc[-1]["response"]
    return None

# ================= DONOR RESPONSE =================
query_params = st.query_params

if "donor_id" in query_params:
    donor_id = query_params.get("donor_id")

    if isinstance(donor_id, list):
        donor_id = donor_id[0]

    donor_id = str(donor_id)

    st.title("🩸 Donor Response Portal")
    st.info(f"Donor ID: {donor_id}")

    existing = get_response(donor_id)

    if existing:
        if existing == "accepted":
            st.success("✅ You already ACCEPTED this request ❤️")
        else:
            st.error("❌ You already REJECTED this request")
        st.stop()

    col1, col2 = st.columns(2)

    if col1.button("✅ Accept Request", key=f"accept_{donor_id}"):
        save_response(donor_id, "accepted")
        st.success("You accepted the request ❤️")
        st.rerun()

    if col2.button("❌ Reject Request", key=f"reject_{donor_id}"):
        save_response(donor_id, "rejected")
        st.error("You rejected the request")
        st.rerun()

    st.stop()

# ================= UI =================
st.markdown("""
<style>
body { background: #0e1117; color: white; }
h1, h2, h3 { color: #ff4b4b; }
.stButton>button {
    background: #ff4b4b;
    color: white;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)

# ================= LOGIN =================
def login():
    st.title("🩸 Smart Blood AI Login")

    u = st.text_input("Username")
    p = st.text_input("Password", type="password")

    if st.button("Login"):
        if u == "admin" and p == "1234":
            st.session_state.logged_in = True
            st.session_state.is_admin = True
            st.rerun()
        elif u != "" and p != "":
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Invalid credentials")

if not st.session_state.logged_in:
    login()
    st.stop()

# ================= LOAD DATA =================
def load():
    if not os.path.exists("donors_dataset.csv"):
        return pd.DataFrame()

    df = pd.read_csv("donors_dataset.csv", on_bad_lines='skip', engine='python')

    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    required_cols = ["donor_id", "name", "blood_group", "city", "phone", "eligible"]
    for col in required_cols:
        if col not in df.columns:
            df[col] = ""

    df["donor_id"] = df["donor_id"].astype(str)
    df["name"] = df["name"].astype(str)
    df["blood_group"] = df["blood_group"].astype(str).str.strip()
    df["city"] = df["city"].astype(str)
    df["phone"] = df["phone"].astype(str)
    df["eligible"] = df["eligible"].astype(str)

    df["location"] = df["city"]
    df["contact"] = df["phone"]

    return df

df = load()

# ================= SMS =================
def send_sms(phone, message):
    url = "https://www.fast2sms.com/dev/bulkV2"

    phone = str(phone).replace("+", "")
    if not phone.startswith("91"):
        phone = "91" + phone

    headers = {
        "authorization": "JKjgyIQdOuZ3U6pnrVmiNBla80Y7HAxb1vefCwFWE5oXshtTDGWclTC3FgQJvArVP7X0qORUD5Y8wxef",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    data = {
        "route": "q",
        "message": message,
        "language": "english",
        "numbers": phone
    }

    try:
        response = requests.post(url, headers=headers, data=data)
        return response.json()
    except Exception as e:
        return {"error": str(e)}

# ================= MENU =================
menu = st.sidebar.selectbox("Menu", [
    "Request Blood",
    "Register Donor",
    "View Donors",
    "Make Payment"
])

# ================= REQUEST BLOOD =================
if menu == "Request Blood":
    st.title("🚨 Emergency Blood Request")

    name = st.text_input("Receiver Name")
    contact = st.text_input("Contact Number")
    city = st.text_input("City")
    blood = st.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"])
    emergency = st.selectbox("Emergency Level", ["Low", "Medium", "High"])

    # ✅ FIXED MATCH LOGIC
    if st.button("🔍 Find Donors"):

        if df.empty:
            st.error("⚠️ No donor data available")

        elif "blood_group" not in df.columns:
            st.error("⚠️ Dataset issue: 'blood_group' missing")

        else:
            match = df[
                (df["blood_group"].str.upper() == blood.upper()) &
                (df["location"].str.lower().str.contains(city.lower(), na=False)) &
                (df["eligible"].str.lower() == "yes")
            ]

            if match.empty:
                st.warning("No donors found")
            else:
                st.session_state.match = match

    if "match" in st.session_state:
        for i, row in st.session_state.match.iterrows():

            st.markdown(f"### 🧑 {row['name']} ({row['blood_group']}) - {row['location']}")

            phone = str(row["contact"])
            donor_id = str(row["donor_id"])

            if st.button(f"📩 Notify {row['name']}", key=f"notify_{i}"):

                link = f"{BASE_URL}/?donor_id={donor_id}"

                msg = f"""🚨 BLOOD REQUEST
{name} needs {blood}
City: {city}
Emergency: {emergency}
Contact: {contact}

👉 Respond here:
{link}
"""

                result = send_sms(phone, msg)

                if isinstance(result, dict) and result.get("return") is True:
                    st.success("✅ SMS Sent Successfully")
                    st.session_state[f"status_{donor_id}"] = True
                else:
                    st.error("❌ SMS Failed")

            if st.session_state.get(f"status_{donor_id}"):

                response = get_response(donor_id)

                if response is None:
                    st.warning("⏳ Waiting for donor response...")
                elif response == "accepted":
                    st.success("🎉 Donor Accepted!")
                    st.balloons()
                    st.write(f"📞 Contact: {phone}")
                elif response == "rejected":
                    st.error("❌ Donor Rejected")

# ================= REGISTER DONOR =================
elif menu == "Register Donor":
    st.title("🧪 Become a Life Saver ❤️")

    donor_id = st.text_input("Donor ID")
    name = st.text_input("Name")
    age = st.number_input("Age", min_value=0)
    gender = st.selectbox("Gender", ["Male", "Female", "Other"])
    weight = st.number_input("Weight (kg)")
    hb = st.number_input("Hemoglobin (g/dL)")
    blood = st.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"])
    city = st.text_input("City")
    phone = st.text_input("Phone")

    last_donation = st.number_input("Last Donation (Months Ago)", min_value=0)
    chronic = st.selectbox("Chronic Disease", ["No", "Yes"])
    surgery = st.selectbox("Recent Surgery", ["No", "Yes"])
    alcohol = st.selectbox("Alcohol in last 24 hrs", ["No", "Yes"])

    if st.button("Register"):
        eligible = (
            age >= 18 and weight >= 50 and hb >= 12.5 and
            last_donation >= 3 and chronic == "No" and
            surgery == "No" and alcohol == "No"
        )

        if eligible:
            if not phone.startswith("+"):
                phone = "+91" + phone

            new = pd.DataFrame([{
                "donor_id": donor_id,
                "name": name,
                "blood_group": blood,
                "city": city,
                "phone": phone,
                "eligible": "Yes"
            }])

            new.to_csv("donors_dataset.csv", mode="a", header=not os.path.exists("donors_dataset.csv"), index=False)
            st.success("Registered Successfully ✅")
        else:
            st.error("❌ Not Eligible")

# ================= VIEW DONORS =================
elif menu == "View Donors":
    st.title("📊 Donor Database 🔒")

    if not df.empty:
        safe = df.copy()
        safe["phone"] = "🔒 Hidden"
        st.dataframe(safe)
    else:
        st.warning("No donor data")

# ================= PAYMENT =================
elif menu == "Make Payment":
    st.title("💳 Complete Your Subscription")

    plan = st.selectbox("Choose Plan", ["Monthly ₹199", "Yearly ₹999"])
    user_type = st.radio("User Type", ["Donor", "Receiver"])

    base = 199 if plan == "Monthly ₹199" else 999

    if user_type == "Donor":
        final = base - 49
    else:
        final = base

    upi_id = "yourupi@upi"

    st.image(f"https://api.qrserver.com/v1/create-qr-code/?size=250x250&data=upi://pay?pa={upi_id}&am={final}")

    if st.button("I Have Paid"):
        st.success("Payment Successful ✅")
        st.balloons()