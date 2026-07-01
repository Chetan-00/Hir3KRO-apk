import os
import streamlit as st
from datetime import date, time

from database import connect, create_tables
from auth_utils import hash_password, verify_password
from resume_engine import extract_text_from_resume, compute_ats_score

create_tables()

UPLOAD_DIR = "uploads/resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)

st.set_page_config(page_title="hir3kro | AI Recruitment Platform", page_icon="🧑‍💼", layout="wide")

# ---------------------------------------------------------------
# SESSION STATE INIT
# ---------------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.user_type = None   # "company" or "candidate"
    st.session_state.user_id = None
    st.session_state.user_name = None


def logout():
    st.session_state.logged_in = False
    st.session_state.user_type = None
    st.session_state.user_id = None
    st.session_state.user_name = None
    st.rerun()


# ---------------------------------------------------------------
# SIDEBAR NAVIGATION
# ---------------------------------------------------------------
st.sidebar.title("🧑‍💼 hir3kro")
st.sidebar.caption("Smarter Hiring. Smarter Careers.")

if st.session_state.logged_in:
    st.sidebar.success(f"Logged in as **{st.session_state.user_name}** ({st.session_state.user_type})")
    if st.sidebar.button("Logout"):
        logout()
    menu = "Company Dashboard" if st.session_state.user_type == "company" else "Candidate Dashboard"
else:
    menu = st.sidebar.radio(
        "Navigation",
        ["Home", "Company Login", "Candidate Login", "Register Company", "Register Candidate"],
    )

st.title("🧑‍💼 hir3kro — AI Recruitment Platform")

# ---------------------------------------------------------------
# HOME
# ---------------------------------------------------------------
if menu == "Home":
    st.success("Welcome to hir3kro — AI powered hiring for companies & job seekers")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🏢 For Companies")
        st.write("- Post job requirements\n- Auto-screen resumes with AI matching\n- Shortlist top candidates\n- Schedule walk-in / online interviews")
    with col2:
        st.subheader("🎓 For Candidates")
        st.write("- Browse open jobs\n- Upload your resume & apply in one click\n- Get instant ATS match score\n- Track interview schedule")

# ---------------------------------------------------------------
# REGISTER COMPANY
# ---------------------------------------------------------------
elif menu == "Register Company":
    st.header("🏢 Register Company")
    company_name = st.text_input("Company Name")
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Register"):
        if not (company_name and email and password):
            st.error("Please fill all fields.")
        else:
            conn = connect()
            cur = conn.cursor()
            try:
                cur.execute(
                    "INSERT INTO company (company_name, email, password) VALUES (?, ?, ?)",
                    (company_name, email, hash_password(password)),
                )
                conn.commit()
                st.success("Company registered successfully! Please login.")
            except Exception:
                st.error("Email already registered.")
            finally:
                conn.close()

# ---------------------------------------------------------------
# REGISTER CANDIDATE
# ---------------------------------------------------------------
elif menu == "Register Candidate":
    st.header("🎓 Register Candidate")
    name = st.text_input("Full Name")
    email = st.text_input("Email")
    phone = st.text_input("Phone Number")
    password = st.text_input("Password", type="password")

    if st.button("Register"):
        if not (name and email and phone and password):
            st.error("Please fill all fields.")
        else:
            conn = connect()
            cur = conn.cursor()
            try:
                cur.execute(
                    "INSERT INTO candidate (name, email, phone, password) VALUES (?, ?, ?, ?)",
                    (name, email, phone, hash_password(password)),
                )
                conn.commit()
                st.success("Registered successfully! Please login.")
            except Exception:
                st.error("Email already registered.")
            finally:
                conn.close()

# ---------------------------------------------------------------
# COMPANY LOGIN
# ---------------------------------------------------------------
elif menu == "Company Login":
    st.header("🏢 Company Login")
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        conn = connect()
        cur = conn.cursor()
        cur.execute("SELECT id, company_name, password FROM company WHERE email=?", (email,))
        row = cur.fetchone()
        conn.close()

        if row and verify_password(password, row[2]):
            st.session_state.logged_in = True
            st.session_state.user_type = "company"
            st.session_state.user_id = row[0]
            st.session_state.user_name = row[1]
            st.rerun()
        else:
            st.error("Invalid email or password.")

# ---------------------------------------------------------------
# CANDIDATE LOGIN
# ---------------------------------------------------------------
elif menu == "Candidate Login":
    st.header("🎓 Candidate Login")
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        conn = connect()
        cur = conn.cursor()
        cur.execute("SELECT id, name, password FROM candidate WHERE email=?", (email,))
        row = cur.fetchone()
        conn.close()

        if row and verify_password(password, row[2]):
            st.session_state.logged_in = True
            st.session_state.user_type = "candidate"
            st.session_state.user_id = row[0]
            st.session_state.user_name = row[1]
            st.rerun()
        else:
            st.error("Invalid email or password.")

# =================================================================
# COMPANY DASHBOARD
# =================================================================
elif menu == "Company Dashboard":
    company_id = st.session_state.user_id
    tab1, tab2, tab3 = st.tabs(["➕ Post New Job", "📋 My Jobs", "👥 Applicants"])

    # ---------------- Post New Job ----------------
    with tab1:
        st.subheader("Post a New Job Requirement")
        title = st.text_input("Job Title")
        skills = st.text_input("Required Skills (comma separated)", placeholder="Python, SQL, Streamlit")
        experience = st.text_input("Required Experience", placeholder="e.g. 1-3 years")
        location = st.text_input("Location")
        salary = st.text_input("Salary Range")
        interview_mode = st.selectbox("Interview Mode", ["Walk-in", "Online", "Office Visit"])
        col1, col2 = st.columns(2)
        with col1:
            interview_date = st.date_input("Interview Date", value=date.today())
        with col2:
            interview_time = st.time_input("Interview Time", value=time(10, 0))
        venue = st.text_area("Venue / Address / Meeting Link")

        if st.button("Post Job"):
            if not (title and skills):
                st.error("Job Title and Skills are required.")
            else:
                conn = connect()
                cur = conn.cursor()
                cur.execute("""
                    INSERT INTO jobs (company_id, title, required_skills, required_experience,
                                       location, salary, interview_mode, interview_date, interview_time, venue)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (company_id, title, skills, experience, location, salary,
                      interview_mode, str(interview_date), str(interview_time), venue))
                conn.commit()
                conn.close()
                st.success(f"Job '{title}' posted successfully!")

    # ---------------- My Jobs ----------------
    with tab2:
        st.subheader("Jobs Posted by You")
        conn = connect()
        cur = conn.cursor()
        cur.execute("""
            SELECT j.id, j.title, j.required_skills, j.required_experience, j.location,
                   j.interview_mode, j.interview_date, j.interview_time,
                   (SELECT COUNT(*) FROM applications a WHERE a.job_id = j.id) as applicant_count
            FROM jobs j WHERE j.company_id=? ORDER BY j.id DESC
        """, (company_id,))
        jobs = cur.fetchall()
        conn.close()

        if not jobs:
            st.info("You haven't posted any jobs yet.")
        for j in jobs:
            with st.expander(f"🧾 {j[1]}  —  {j[8]} applicant(s)"):
                st.write(f"**Skills:** {j[2]}")
                st.write(f"**Experience Required:** {j[3] or 'Not specified'}")
                st.write(f"**Location:** {j[4] or 'Not specified'}")
                st.write(f"**Interview:** {j[5]} on {j[6]} at {j[7]}")

    # ---------------- Applicants ----------------
    with tab3:
        st.subheader("Review Applicants")
        conn = connect()
        cur = conn.cursor()
        cur.execute("SELECT id, title FROM jobs WHERE company_id=? ORDER BY id DESC", (company_id,))
        job_options = cur.fetchall()
        conn.close()

        if not job_options:
            st.info("Post a job first to see applicants here.")
        else:
            job_map = {f"{j[1]} (Job #{j[0]})": j[0] for j in job_options}
            selected_job_label = st.selectbox("Select a Job", list(job_map.keys()))
            selected_job_id = job_map[selected_job_label]

            conn = connect()
            cur = conn.cursor()
            cur.execute("""
                SELECT a.id, c.name, c.email, c.phone, a.extracted_experience,
                       a.matched_skills, a.ats_score, a.status, a.resume_path,
                       a.interview_date, a.interview_time, a.venue
                FROM applications a
                JOIN candidate c ON c.id = a.candidate_id
                WHERE a.job_id=?
                ORDER BY a.ats_score DESC
            """, (selected_job_id,))
            applicants = cur.fetchall()

            cur.execute("SELECT interview_date, interview_time, venue, interview_mode FROM jobs WHERE id=?", (selected_job_id,))
            job_interview = cur.fetchone()
            conn.close()

            if not applicants:
                st.info("No applications yet for this job.")

            for app_row in applicants:
                (app_id, name, email, phone, exp, matched_skills, score,
                 status, resume_path, i_date, i_time, venue) = app_row

                with st.container(border=True):
                    c1, c2 = st.columns([3, 1])
                    with c1:
                        st.markdown(f"### {name}  —  🎯 ATS Score: **{score}%**")
                        st.write(f"📧 {email}   |   📱 {phone}")
                        st.write(f"**Experience:** {exp}")
                        st.write(f"**Matched Skills:** {matched_skills or 'None'}")
                        st.write(f"**Status:** `{status}`")
                        if resume_path and os.path.exists(resume_path):
                            with open(resume_path, "rb") as f:
                                st.download_button("⬇️ Download Resume", f, file_name=os.path.basename(resume_path), key=f"dl_{app_id}")

                    with c2:
                        new_status = st.selectbox(
                            "Update Status", ["Pending", "Shortlisted", "Selected", "Rejected"],
                            index=["Pending", "Shortlisted", "Selected", "Rejected"].index(status),
                            key=f"status_{app_id}"
                        )
                        if new_status == "Selected":
                            sched_date = st.date_input("Interview Date", value=date.today(), key=f"date_{app_id}")
                            sched_time = st.time_input("Interview Time", value=time(10, 0), key=f"time_{app_id}")
                            sched_venue = st.text_input("Venue / Link", value=job_interview[2] if job_interview else "", key=f"venue_{app_id}")
                        if st.button("Save", key=f"save_{app_id}"):
                            conn = connect()
                            cur = conn.cursor()
                            if new_status == "Selected":
                                cur.execute("""
                                    UPDATE applications SET status=?, interview_date=?, interview_time=?, venue=?
                                    WHERE id=?
                                """, (new_status, str(sched_date), str(sched_time), sched_venue, app_id))
                            else:
                                cur.execute("UPDATE applications SET status=? WHERE id=?", (new_status, app_id))
                            conn.commit()
                            conn.close()
                            st.success("Updated!")
                            st.rerun()

# =================================================================
# CANDIDATE DASHBOARD
# =================================================================
elif menu == "Candidate Dashboard":
    candidate_id = st.session_state.user_id
    tab1, tab2 = st.tabs(["🔍 Browse Jobs", "📄 My Applications"])

    # ---------------- Browse Jobs ----------------
    with tab1:
        st.subheader("Open Positions")
        conn = connect()
        cur = conn.cursor()
        cur.execute("""
            SELECT j.id, j.title, j.required_skills, j.required_experience, j.location,
                   j.salary, j.interview_mode, comp.company_name
            FROM jobs j JOIN company comp ON comp.id = j.company_id
            WHERE j.is_active=1 ORDER BY j.id DESC
        """)
        jobs = cur.fetchall()

        cur.execute("SELECT job_id FROM applications WHERE candidate_id=?", (candidate_id,))
        applied_job_ids = {row[0] for row in cur.fetchall()}
        conn.close()

        if not jobs:
            st.info("No jobs posted yet. Check back soon!")

        for j in jobs:
            job_id, title, skills, exp, location, salary, mode, company_name = j
            with st.expander(f"💼 {title} @ {company_name}"):
                st.write(f"**Required Skills:** {skills}")
                st.write(f"**Experience:** {exp or 'Not specified'}")
                st.write(f"**Location:** {location or 'Not specified'}")
                st.write(f"**Salary:** {salary or 'Not disclosed'}")
                st.write(f"**Interview Mode:** {mode}")

                if job_id in applied_job_ids:
                    st.success("✅ You have already applied for this job.")
                else:
                    resume_file = st.file_uploader("Upload Resume (PDF/DOCX)", type=["pdf", "docx"], key=f"resume_{job_id}")
                    if st.button("Apply Now", key=f"apply_{job_id}"):
                        if resume_file is None:
                            st.error("Please upload your resume before applying.")
                        else:
                            save_path = os.path.join(UPLOAD_DIR, f"{candidate_id}_{job_id}_{resume_file.name}")
                            with open(save_path, "wb") as f:
                                f.write(resume_file.getbuffer())

                            resume_text = extract_text_from_resume(save_path)
                            result = compute_ats_score(resume_text, skills, title)

                            conn = connect()
                            cur = conn.cursor()
                            cur.execute("""
                                INSERT INTO applications
                                    (candidate_id, job_id, resume_path, extracted_experience, matched_skills, ats_score)
                                VALUES (?, ?, ?, ?, ?, ?)
                            """, (candidate_id, job_id, save_path, result["experience"],
                                  ", ".join(result["matched_skills"]), result["score"]))
                            conn.commit()
                            conn.close()

                            st.success(f"Applied successfully! Your AI-matched ATS Score: {result['score']}%")
                            st.rerun()

    # ---------------- My Applications ----------------
    with tab2:
        st.subheader("Your Applications")
        conn = connect()
        cur = conn.cursor()
        cur.execute("""
            SELECT j.title, comp.company_name, a.ats_score, a.status,
                   a.interview_date, a.interview_time, a.venue
            FROM applications a
            JOIN jobs j ON j.id = a.job_id
            JOIN company comp ON comp.id = j.company_id
            WHERE a.candidate_id=?
            ORDER BY a.id DESC
        """, (candidate_id,))
        my_apps = cur.fetchall()
        conn.close()

        if not my_apps:
            st.info("You haven't applied to any jobs yet.")

        for title, company_name, score, status, i_date, i_time, venue in my_apps:
            with st.container(border=True):
                st.markdown(f"### {title} — {company_name}")
                st.write(f"🎯 **ATS Score:** {score}%   |   📌 **Status:** `{status}`")
                if status == "Selected":
                    st.success(f"🎉 Interview Scheduled: {i_date} at {i_time}  |  Venue: {venue}")
