import streamlit as st
import os
import re
import shutil
import sqlite3
import pdfplumber
import pandas as pd
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
import plotly.express as px
import plotly.graph_objects as go

# Import modular project layers
from db import get_db_connection, init_db
from ai_engine import (
    classify_complaint,
    detect_duplicate,
    summarize_complaint,
    predict_priority_and_time,
    get_lime_explanations,
    get_resolution_recommendation,
    extract_text_via_ocr,
    get_chatbot_response,
    get_sentiment,
    get_urgency_score
)
from model_comparison import run_model_comparison

# Page Configuration & Aesthetics
st.set_page_config(
    page_title="ResolveAI: An Intelligent AI-powered Complaint Intelligence and Decision Support System",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize DB on start
init_db()

# Create upload directory
UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# SMTP Email Configuration (Optional fallback)
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))
EMAIL_USER = os.getenv("EMAIL_USER", "hariman006355@gmail.com")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "oexx yljl ptgy yvxv")

# Department heads in-charge mapping
department_incharge = {
    "Adi Dravidar and Tribal Welfare Department (ADW)": {"name": "Amit Sharma", "id": "ADW001"},
    "Agriculture and Farmers Welfare Department (AGRI)": {"name": "Priya Singh", "id": "AGRI002"},
    "Animal Husbandry and Dairying and Fisheries and Fishermen Welfare Department (AHFISH)": {"name": "Rahul Verma", "id": "AHFISH003"},
    "BC MBC and Minorities Welfare Department (BCMBC)": {"name": "Sneha Gupta", "id": "BCMBC004"},
    "Co-operation Food and Consumer Protection Department (FOODCO)": {"name": "Vikram Patel", "id": "FOODCO005"},
    "Commercial Taxes and Registration Department (CTREG)": {"name": "Anjali Rao", "id": "CTREG006"},
    "Energy Department (ENERGY)": {"name": "Kiran Desai", "id": "ENERGY007"},
    "Environment Climate Change and Forests Department (ENVFOR)": {"name": "Ravi Kumar", "id": "ENVFOR008"},
    "Finance Department (FIN)": {"name": "Neha Joshi", "id": "FIN009"},
    "Handlooms Handicrafts Textiles and Khadi Department (HHTK)": {"name": "Suresh Menon", "id": "HHTK010"},
    "Health and Family Welfare Department (HEALTH)": {"name": "Dr. Anil Kapoor", "id": "HEALTH011"},
    "Higher Education Department (HIGHEDU)": {"name": "Prof. Meera Nair", "id": "HIGHEDU012"},
    "Highways and Minor Ports Department (HWY)": {"name": "Arjun Reddy", "id": "HWY013"},
    "Human Resources Management Department (PAR)": {"name": "Shalini Iyer", "id": "PAR014"},
    "Home Prohibition and Excise Department (HOMEEXC)": {"name": "Inspector Rajesh", "id": "HOMEEXC015"},
    "Housing and Urban Development Department (HUD)": {"name": "Deepak Shah", "id": "HUD016"},
    "Industries Department (IND)": {"name": "Manish Aggarwal", "id": "IND017"},
    "Information Technology Department (IT)": {"name": "Sonia Malhotra", "id": "IT018"},
    "Labour Welfare and Skill Development Department (LBREMP)": {"name": "Vivek Chawla", "id": "LBREMP019"},
    "Law Department (LAW)": {"name": "Advocate Priyanka", "id": "LAW020"},
    "Legislative Assembly Department (LEGIS)": {"name": "MLA Sanjay", "id": "LEGIS021"},
    "Micro Small and Medium Enterprises Department (MSME)": {"name": "Rohit Bansal", "id": "MSME022"},
    "Municipal Administration and Water Supply Department (MAWS)": {"name": "Officer Lakshmi", "id": "MAWS023"},
    "Public Elections Department (ELECTION)": {"name": "Election Officer Vinod", "id": "ELECTION024"},
    "Public Department (PUBLIC)": {"name": "Clerk Ramesh", "id": "PUBLIC025"},
    "Public Works Department (PWD)": {"name": "Engineer Suman", "id": "PWD026"},
    "Revenue and Disaster Management Department (REV)": {"name": "Collector Aruna", "id": "REV027"},
    "Rural Development and Panchayat Raj Department (RDPR)": {"name": "Panchayat Head Mohan", "id": "RDPR028"},
    "School Education Department (SCHOOL)": {"name": "Principal Geeta", "id": "SCHOOL029"},
    "Social Welfare and Women Empowerment Department (SWNM)": {"name": "Officer Shanti", "id": "SWNM030"},
    "Tamil Dev. and Information Department (TAMINF)": {"name": "Director Karthik", "id": "TAMINF031"},
    "Tourism Culture and Religious Endowments Department (TOURCUL)": {"name": "Curator Anil", "id": "TOURCUL032"},
    "Transport Department (TRANS)": {"name": "Transport Officer Sunil", "id": "TRANS033"},
    "Welfare of Differently Abled Persons (DIFFABLE)": {"name": "Coordinator Rekha", "id": "DIFFABLE034"},
    "Youth Welfare and Sports Development Department (YOUTHSP)": {"name": "Coach Vikram", "id": "YOUTHSP035"},
    "Water Resources Department (WRD)": {"name": "Engineer Priya", "id": "WRD036"},
    "Planning Development Department (PLGDEV)": {"name": "Planner Rohan", "id": "PLGDEV037"},
    "Special Programme Implementation (SPI)": {"name": "Coordinator Nisha", "id": "SPI038"}
}

# Progress steps descriptions per department (standardized)
progress_steps = {
    1: ("Registration & Verification", "The petition is officially logged and checked for initial details."),
    2: ("Field Inspection", "Field officers are assigned to verify the ground reality of the complaint."),
    3: ("Redressal Action", "Technical work, funds disbursement, or repair is actively being executed."),
    4: ("Closure & Review", "Action is completed and citizen feedback is collected.")
}

# Inject premium styling
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
        
        * {
            font-family: 'Outfit', sans-serif;
        }
        
        .main {
            background-color: #0f111a;
            color: #e2e8f0;
        }
        
        /* Sidebar styling */
        section[data-testid="stSidebar"] {
            background-color: #161925;
            border-right: 1px solid #1f2937;
        }
        
        /* Metric cards */
        .metric-card {
            background: rgba(22, 25, 37, 0.7);
            border: 1px solid #1f2937;
            border-radius: 12px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            backdrop-filter: blur(8px);
            margin-bottom: 15px;
        }
        
        .metric-value {
            font-size: 2rem;
            font-weight: 800;
            color: #3b82f6;
        }
        
        .metric-label {
            font-size: 0.9rem;
            color: #94a3b8;
        }
        
        /* Highlight words container */
        .highlight-container {
            line-height: 2;
            background: rgba(30, 41, 59, 0.5);
            padding: 15px;
            border-radius: 8px;
            border: 1px solid #334155;
        }
        
        .highlight-word {
            background-color: rgba(234, 179, 8, 0.2);
            border-bottom: 2px solid #eab308;
            padding: 2px 6px;
            border-radius: 4px;
            font-weight: bold;
            color: #fef08a;
        }
        
        /* Chat styling */
        .chat-bubble-user {
            background: #1d4ed8;
            padding: 12px 18px;
            border-radius: 18px 18px 0px 18px;
            margin-bottom: 10px;
            text-align: right;
            max-width: 75%;
            margin-left: auto;
            color: white;
        }
        
        .chat-bubble-bot {
            background: #334155;
            padding: 12px 18px;
            border-radius: 18px 18px 18px 0px;
            margin-bottom: 10px;
            text-align: left;
            max-width: 75%;
            color: white;
        }
        
        /* Headers */
        h1, h2, h3 {
            color: #f8fafc;
            font-weight: 800;
        }
    </style>
""", unsafe_allow_html=True)

# Session States
if "page" not in st.session_state:
    st.session_state.page = "login"
if "logged_in_user" not in st.session_state:
    st.session_state.logged_in_user = None
if "user_details" not in st.session_state:
    st.session_state.user_details = {}
if "official_id" not in st.session_state:
    st.session_state.official_id = None
if "groq_api_key" not in st.session_state:
    st.session_state.groq_api_key = os.getenv("GROQ_API_KEY", "")

# Sidebar Global Settings
with st.sidebar:
    st.image("https://img.icons8.com/nolan/96/brain.png", width=70)
    st.title("Settings")
    st.markdown("---")
    
    if st.session_state.logged_in_user or st.session_state.official_id:
        st.write(f"Logged in as: **{st.session_state.logged_in_user or 'Official'}**")
        if st.button("Logout", use_container_width=True):
            st.session_state.logged_in_user = None
            st.session_state.official_id = None
            st.session_state.user_details = {}
            st.session_state.page = "login"
            st.rerun()

# Helper: Email Validator
def is_valid_email(email):
    import re
    return re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email) is not None

# Helper: Mobile Validator
def is_valid_mobile(mobile):
    import re
    return re.match(r'^\d{10}$', mobile) is not None

# Helper: Send Email notification
def send_email(to_email, subject, body):
    msg = MIMEText(body)
    msg['Subject'] = subject
    msg['From'] = EMAIL_USER
    msg['To'] = to_email
    try:
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
            server.starttls()
            server.login(EMAIL_USER, EMAIL_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        return False

# Extract text from pdfplumber helper
def extract_text_from_pdf(pdf_file):
    try:
        text = ""
        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                text += page.extract_text() or ""
        return text
    except Exception as e:
        return ""

# Login Page
def login_page():
    st.title("⚖️ ResolveAI")
    st.subheader("An Intelligent AI-powered Complaint Intelligence and Decision Support System")
    st.write("Leveraging Deep Transformers, Semantic Graph Networks, and Vector DBs to streamline citizen complaints.")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
            <div class="metric-card">
                <h3>Citizen Portal</h3>
                <p>Register complaints, track in real-time, view explainable AI predictions, and converse with our AI assistant.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Citizen Sign In", use_container_width=True):
            st.session_state.page = "citizen_sign_in"
            st.rerun()
        if st.button("Register New Account", use_container_width=True):
            st.session_state.page = "citizen_sign_up"
            st.rerun()
            
    with col2:
        st.markdown("""
            <div class="metric-card">
                <h3>Department Head Portal</h3>
                <p>Track load heatmaps, check incoming prediction confidences, interact with citizens, and update resolution paths.</p>
            </div>
        """, unsafe_allow_html=True)
        if st.button("Official Sign In", use_container_width=True):
            st.session_state.page = "official_sign_in"
            st.rerun()

# Citizen Sign Up
def citizen_sign_up_page():
    st.title("👤 Citizen Registration")
    name = st.text_input("Name")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    mobile = st.text_input("Mobile Number (10 digits)")
    email = st.text_input("Email ID")
    address = st.text_area("Address")

    if st.button("Register", use_container_width=True):
        if not all([name, username, password, mobile, email, address]):
            st.error("All fields are required.")
            return
        if not is_valid_email(email):
            st.error("Invalid email format.")
            return
        if not is_valid_mobile(mobile):
            st.error("Mobile number must be 10 digits.")
            return
            
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT username FROM log_details WHERE username = ?", (username,))
            if cursor.fetchone():
                st.error("Username already exists.")
                return
            cursor.execute("""
                INSERT INTO log_details (name, username, password, mobile, email, address)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, username, password, mobile, email, address))
            conn.commit()
            st.success("Account created successfully! Please sign in.")
            st.session_state.page = "citizen_sign_in"
            st.rerun()
        except Exception as e:
            st.error(f"Error during registration: {e}")
        finally:
            conn.close()

# Citizen Sign In
def citizen_sign_in_page():
    st.title("🔑 Citizen Sign In")
    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    
    if st.button("Login", use_container_width=True):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT username, name, mobile, email, address 
            FROM log_details WHERE username = ? AND password = ?
        """, (username, password))
        user = cursor.fetchone()
        conn.close()
        
        if user:
            st.session_state.logged_in_user = user["username"]
            st.session_state.user_details = {
                "name": user["name"],
                "mobile": user["mobile"],
                "email": user["email"],
                "address": user["address"]
            }
            st.session_state.page = "citizen_home"
            st.rerun()
        else:
            st.error("Invalid credentials. Try again or Register.")

# Official Sign In
def official_sign_in_page():
    st.title("👮 Official Sign In")
    official_id = st.text_input("Enter Official ID (e.g. AGRI002, MAWS023):", help="Refer to the department incharge mapping ID.")
    
    if st.button("Login", use_container_width=True):
        official_dept = None
        for dept, info in department_incharge.items():
            if info["id"] == official_id:
                official_dept = dept
                break
        if official_dept:
            st.session_state.official_id = official_id
            st.session_state.logged_in_user = official_id
            st.session_state.page = "official_home"
            st.rerun()
        else:
            st.error("Invalid Official ID. Check the official mapping list.")

# Citizen Dashboard
def citizen_home():
    st.title("⚖️ Citizen Portal")
    
    tab1, tab2 = st.tabs(["✍️ Submit New Petition", "🔍 Track Submitted Petitions"])
    
    with tab1:
        st.subheader("Grievance Registration Engine")
        st.write("Upload a PDF file or an image (PNG/JPG) of the written complaint. The pipeline will automatically parse, categorize, predict priority, look up duplicates, and generate resolutions.")
        
        uploaded_file = st.file_uploader("Upload complaint file", type=["pdf", "png", "jpg", "jpeg"])
        
        if uploaded_file:
            # Save file
            file_path = os.path.join(UPLOAD_DIR, uploaded_file.name)
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
                
            with st.spinner("Executing multi-stage AI pipeline..."):
                # 1. Extract Text
                if uploaded_file.name.lower().endswith(".pdf"):
                    raw_text = extract_text_from_pdf(file_path)
                else:
                    raw_text = extract_text_via_ocr(file_path)
                    
                if not raw_text.strip():
                    st.error("Could not extract any text from the file. Please check file legibility.")
                    return
                    
                st.info("📄 Extracted Text Preview:")
                st.text_area("Parsed Content", raw_text, height=120)
                
                # 2. Semantic Duplicate Search (FAISS)
                dup_result = detect_duplicate(raw_text, st.session_state.logged_in_user)
                has_dup = dup_result is not None
                
                # 3. Transformer Classification
                predictions = classify_complaint(raw_text)
                top_pred = predictions[0]
                category = top_pred["department"]
                confidence = top_pred["confidence"]
                
                # 4. Summarizer
                summary, action = summarize_complaint(raw_text, st.session_state.groq_api_key)
                
                # 5. Priority & Time Predictions (ML Regression + XGBoost)
                priority, expected_days, shap_vals = predict_priority_and_time(raw_text, has_duplicate=has_dup)
                
                # 6. Resolution DSS Mapping
                rec = get_resolution_recommendation(category, priority)
                
            st.success("✅ AI Processing Complete!")
            
            # Display results
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 🏷️ Category Classification (BERT)")
                st.write(f"**Predicted Department**: `{category}`")
                st.write(f"**Confidence**: `{confidence * 100:.1f}%`")
                
                # Display Top 3
                st.write("**Alternative Predictions:**")
                for pred in predictions:
                    st.write(f"- {pred['department']}: {pred['confidence']*100:.1f}%")
                    
                st.markdown("### 👥 Semantic Duplicate Detector (FAISS)")
                if has_dup:
                    st.error(f"⚠️ Potential Duplicate Found! Matches **{dup_result['petition_code']}** ({dup_result['similarity']:.1f}% similarity)")
                else:
                    st.success("✅ No semantic duplicate detected (Unique Petition).")
                    
                st.markdown("### 📝 AI Summarizer & Action Extraction")
                st.write(f"**AI Summary**: *{summary}*")
                st.write(f"**Requested Action**: *{action}*")
                
            with col2:
                st.markdown("### ⚡ Priority & expected duration (ML)")
                st.write(f"**Priority Score**: `{priority}`")
                st.write(f"**Predicted Completion**: `{expected_days} Days`")
                
                # SHAP Explainability Graph
                st.markdown("**Explainable AI - SHAP Feature Importance:**")
                fig = go.Figure(go.Bar(
                    x=list(shap_vals.values()),
                    y=list(shap_vals.keys()),
                    orientation='h',
                    marker_color=['#ef4444' if v > 0 else '#3b82f6' for v in shap_vals.values()]
                ))
                fig.update_layout(height=180, margin=dict(l=20, r=20, t=10, b=10))
                st.plotly_chart(fig, use_container_width=True)
                
                # Highlight words (LIME-style)
                st.markdown("**Explainable AI - Classification Important Keywords:**")
                imp_words = get_lime_explanations(raw_text, category)
                highlighted_text = raw_text
                for w in imp_words:
                    highlighted_text = re.sub(
                        r'\b(' + re.escape(w) + r')\b', 
                        r'<span class="highlight-word">\1</span>', 
                        highlighted_text, 
                        flags=re.IGNORECASE
                    )
                st.markdown(f'<div class="highlight-container">{highlighted_text[:350]}...</div>', unsafe_allow_html=True)
                
            st.markdown("---")
            st.markdown("### 💡 Decision Support System (DSS) Resolution Plan")
            st.info(f"""
            - **Suggested Resolution**: {rec['resolution']}
            - **Responsible Officer**: {rec['officer']}
            - **Eligible Government Scheme**: *{rec['scheme']}*
            - **Required Documents to Submit**: `{rec['docs']}`
            """)
            
            # Submit Button
            if st.button("Confirm and File Petition", use_container_width=True):
                conn = get_db_connection()
                cursor = conn.cursor()
                # Get code
                cursor.execute("SELECT MAX(id) FROM complaints")
                max_id = cursor.fetchone()[0] or 105
                petition_code = f"PE-{max_id + 1:04d}"
                
                cursor.execute("""
                    INSERT INTO complaints (
                        petition_code, user_id, filename, text_content, department, upload_time, 
                        incharge, priority, progress, expected_days, duplicate_of, 
                        suggested_resolution, gov_scheme, required_docs, sentiment_score, urgency_score
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    petition_code, st.session_state.logged_in_user, uploaded_file.name, raw_text, category, 
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"), rec['officer'].split(" (")[0], priority, 1, 
                    expected_days, dup_result['petition_code'] if has_dup else None,
                    rec['resolution'], rec['scheme'], rec['docs'], get_sentiment(raw_text), get_urgency_score(raw_text)
                ))
                conn.commit()
                conn.close()
                st.success(f"🎉 Petition successfully filed! Code: **{petition_code}**.")
                st.rerun()
                
    with tab2:
        st.subheader("Your Active Petitions")
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT petition_code, filename, department, upload_time, priority, progress, expected_days 
            FROM complaints WHERE user_id = ? ORDER BY id DESC
        """, (st.session_state.logged_in_user,))
        petitions = cursor.fetchall()
        conn.close()
        
        if not petitions:
            st.info("No petitions filed yet.")
            return
            
        for p in petitions:
            with st.expander(f"Petition {p['petition_code']} - {p['filename']}"):
                col1, col2 = st.columns([1, 1])
                
                with col1:
                    st.write(f"**Department**: {p['department']}")
                    st.write(f"**Filing Date**: {p['upload_time']}")
                    st.write(f"**Priority Level**: {p['priority']}")
                    st.write(f"**Predicted Resolution Time**: {p['expected_days']} Days")
                    
                    # Progress representation
                    progress_percentage = p['progress'] / 4.0
                    st.markdown(f"**Petition Progress: {progress_percentage*100:.0f}%**")
                    st.progress(progress_percentage)
                    st.write(f"*Status*: {progress_steps[p['progress']][0]} - {progress_steps[p['progress']][1]}")
                    
                with col2:
                    st.markdown("### 💬 AI Chatbot Assistant (LangGraph)")
                    st.write("Ask questions regarding progress, why it's assigned, scheme guidelines, or compensation rules.")
                    
                    # Fetch chat history
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT sender, message FROM chat_messages 
                        WHERE petition_code = ? ORDER BY id ASC
                    """, (p['petition_code'],))
                    messages = cursor.fetchall()
                    conn.close()
                    
                    # Render Chat
                    chat_container = st.container(height=200)
                    with chat_container:
                        for m in messages:
                            if m['sender'] == st.session_state.logged_in_user:
                                st.markdown(f'<div class="chat-bubble-user">{m["message"]}</div>', unsafe_allow_html=True)
                            else:
                                st.markdown(f'<div class="chat-bubble-bot"><b>{m["sender"]}:</b> {m["message"]}</div>', unsafe_allow_html=True)
                                
                    # Send message
                    user_msg = st.text_input("Ask a question:", key=f"chat_input_{p['petition_code']}")
                    if st.button("Send", key=f"send_btn_{p['petition_code']}"):
                        if user_msg:
                            # Save user msg
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            cursor.execute("INSERT INTO chat_messages (petition_code, sender, message) VALUES (?, ?, ?)", 
                                           (p['petition_code'], st.session_state.logged_in_user, user_msg))
                            conn.commit()
                            
                            # Get bot response
                            with st.spinner("AI thinking..."):
                                bot_res = get_chatbot_response(user_msg, p['petition_code'], st.session_state.groq_api_key)
                                
                            cursor.execute("INSERT INTO chat_messages (petition_code, sender, message) VALUES (?, ?, ?)", 
                                           (p['petition_code'], "AI Assistant", bot_res))
                            conn.commit()
                            conn.close()
                            st.rerun()

# Official Dashboard & Analytics
def official_home():
    # Identify department
    official_id = st.session_state.official_id
    official_dept = None
    official_name = None
    for dept, info in department_incharge.items():
        if info["id"] == official_id:
            official_dept = dept
            official_name = info["name"]
            break
            
    st.title(f"👮 Department Head Portal - {official_dept}")
    st.write(f"Welcome, **{official_name}**. Monitor load details, resolve citizen complaints, and explore analytics.")
    
    tab1, tab2, tab3 = st.tabs(["📋 Assigned Petitions", "📊 Analytics Dashboard", "🤖 Model Comparison Arena"])
    
    with tab1:
        st.subheader("Citizen Petitions Queue")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, petition_code, user_id, filename, text_content, upload_time, priority, progress, expected_days
            FROM complaints WHERE department = ? ORDER BY id DESC
        """, (official_dept,))
        assigned = cursor.fetchall()
        conn.close()
        
        if not assigned:
            st.info("No complaints currently assigned to your department.")
        else:
            for c in assigned:
                with st.expander(f"Petition {c['petition_code']} - By {c['user_id']} ({c['priority']} Priority)"):
                    st.write(f"**Upload Date**: {c['upload_time']}")
                    st.write(f"**Expected Duration**: {c['expected_days']} Days")
                    st.write("**Parsed text content:**")
                    st.code(c['text_content'], language='text')
                    
                    # Update status
                    current_step = c['progress']
                    st.write(f"**Current Status Step**: `{current_step}/4` ({progress_steps[current_step][0]})")
                    
                    next_step = st.selectbox(
                        "Update Progress Path", 
                        options=[1, 2, 3, 4], 
                        format_func=lambda x: f"Step {x}: {progress_steps[x][0]}", 
                        index=current_step-1,
                        key=f"update_p_{c['petition_code']}"
                    )
                    
                    if st.button("Update Status", key=f"btn_up_{c['petition_code']}"):
                        conn = get_db_connection()
                        cursor = conn.cursor()
                        cursor.execute("UPDATE complaints SET progress = ? WHERE petition_code = ?", (next_step, c['petition_code']))
                        conn.commit()
                        conn.close()
                        st.success("Status updated successfully!")
                        st.rerun()
                        
                    st.markdown("---")
                    st.write("**Citizen Interactive Chat**")
                    
                    # Chat in Expandable
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT sender, message FROM chat_messages 
                        WHERE petition_code = ? ORDER BY id ASC
                    """, (c['petition_code'],))
                    messages = cursor.fetchall()
                    conn.close()
                    
                    chat_container = st.container(height=180)
                    with chat_container:
                        for m in messages:
                            if m['sender'] == official_id:
                                st.markdown(f'<div class="chat-bubble-user">{m["message"]}</div>', unsafe_allow_html=True)
                            else:
                                st.markdown(f'<div class="chat-bubble-bot"><b>{m["sender"]}:</b> {m["message"]}</div>', unsafe_allow_html=True)
                                
                    off_msg = st.text_input("Reply to citizen:", key=f"off_input_{c['petition_code']}")
                    if st.button("Send Reply", key=f"off_send_btn_{c['petition_code']}"):
                        if off_msg:
                            conn = get_db_connection()
                            cursor = conn.cursor()
                            cursor.execute("INSERT INTO chat_messages (petition_code, sender, message) VALUES (?, ?, ?)", 
                                           (c['petition_code'], official_id, off_msg))
                            conn.commit()
                            conn.close()
                            st.rerun()

    with tab2:
        st.subheader("Plotly Analytics Engine")
        
        # Load database metrics
        conn = get_db_connection()
        df = pd.read_sql_query("""
            SELECT department, priority, upload_time, expected_days, duplicate_of 
            FROM complaints
        """, conn)
        conn.close()
        
        # Parse Dates
        df['upload_time'] = pd.to_datetime(df['upload_time'])
        df['Month'] = df['upload_time'].dt.strftime('%b %Y')
        
        col1, col2, col3 = st.columns(3)
        with col1:
            total_cases = len(df)
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{total_cases}</div>
                    <div class="metric-label">Total Filed Complaints</div>
                </div>
            """, unsafe_allow_html=True)
        with col2:
            avg_res_time = df['expected_days'].mean()
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{avg_res_time:.1f} Days</div>
                    <div class="metric-label">Average Predicted Resolution</div>
                </div>
            """, unsafe_allow_html=True)
        with col3:
            duplicate_pct = (df['duplicate_of'].notna().sum() / total_cases) * 100
            st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{duplicate_pct:.1f}%</div>
                    <div class="metric-label">Duplicate Complaints Rate</div>
                </div>
            """, unsafe_allow_html=True)
            
        # Analytics Plotly Charts
        g1, g2 = st.columns(2)
        
        with g1:
            st.markdown("#### Department Load Analysis")
            dept_counts = df['department'].value_counts().reset_index()
            dept_counts.columns = ['Department', 'Count']
            fig1 = px.bar(
                dept_counts.head(10), 
                x='Count', 
                y='Department', 
                orientation='h',
                color='Count', 
                color_continuous_scale='blues',
                height=300
            )
            fig1.update_layout(margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig1, use_container_width=True)
            
        with g2:
            st.markdown("#### Priority Distribution Map")
            prio_counts = df['priority'].value_counts().reset_index()
            prio_counts.columns = ['Priority', 'Count']
            fig2 = px.pie(
                prio_counts, 
                values='Count', 
                names='Priority', 
                color_discrete_sequence=px.colors.sequential.RdBu,
                hole=0.4,
                height=300
            )
            fig2.update_layout(margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig2, use_container_width=True)
            
        g3, g4 = st.columns(2)
        
        with g3:
            st.markdown("#### Monthly Filing Trends")
            trends = df.groupby('Month').size().reset_index(name='Complaints')
            fig3 = px.line(
                trends, 
                x='Month', 
                y='Complaints', 
                markers=True,
                height=300
            )
            fig3.update_traces(line_color='#ef4444', line_width=3)
            fig3.update_layout(margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig3, use_container_width=True)
            
        with g4:
            st.markdown("#### Resolution Time by Priority")
            fig4 = px.box(
                df, 
                x='priority', 
                y='expected_days', 
                color='priority',
                height=300
            )
            fig4.update_layout(margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig4, use_container_width=True)

    with tab3:
        st.subheader("Model Comparison Arena")
        st.write("Compare the performance metrics (Accuracy, Precision, Recall, F1-Score, and Training Time) across multiple ML classifiers trained on the complaints dataset.")
        
        with st.spinner("Running evaluation cross-validation..."):
            df_comp = run_model_comparison()
            
        st.dataframe(df_comp.style.format(precision=3), use_container_width=True)
        
        c1, c2 = st.columns(2)
        
        with c1:
            st.markdown("#### Model Accuracy Comparison")
            fig_acc = px.bar(
                df_comp, 
                x='Model', 
                y='Accuracy', 
                color='Type',
                text='Accuracy',
                height=350
            )
            fig_acc.update_layout(yaxis_range=[0.5, 1.0])
            st.plotly_chart(fig_acc, use_container_width=True)
            
        with c2:
            st.markdown("#### Training Time (Log scale)")
            fig_time = px.bar(
                df_comp, 
                x='Model', 
                y='Training Time (s)', 
                color='Type',
                log_y=True,
                text='Training Time (s)',
                height=350
            )
            st.plotly_chart(fig_time, use_container_width=True)

# Main Application Routing
def main():
    if st.session_state.page == "login":
        login_page()
    elif st.session_state.page == "citizen_sign_up":
        citizen_sign_up_page()
    elif st.session_state.page == "citizen_sign_in":
        citizen_sign_in_page()
    elif st.session_state.page == "official_sign_in":
        official_sign_in_page()
    elif st.session_state.page == "citizen_home":
        citizen_home()
    elif st.session_state.page == "official_home":
        official_home()

if __name__ == "__main__":
    main()