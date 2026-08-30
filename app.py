import streamlit as st
import pandas as pd
from pathlib import Path


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="AI Job Intelligence System",
    page_icon="🤖",
    layout="wide",
)


# ============================================================
# PROJECT PATH
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

JOBS_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "ai_job_recommendations.csv"
)


# ============================================================
# HEADER
# ============================================================

st.title("🤖 AI Job Intelligence System")

st.caption(
    "AI-powered job filtering, ranking and personalized candidate matching"
)


# ============================================================
# LOAD JOB DATA
# ============================================================

if not JOBS_FILE.exists():

    st.error("❌ Job data CSV file was not found.")

    st.write("Expected file:")

    st.code(str(JOBS_FILE))

    st.stop()


try:

    jobs = pd.read_csv(JOBS_FILE)

except Exception as e:

    st.error("❌ Could not read the job CSV file.")

    st.exception(e)

    st.stop()


# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = [
    "title",
    "company",
    "source",
    "location",
    "date",
    "final_score",
    "recommendation",
    "why_recommended",
    "technical_score",
    "freshness_score",
    "experience_score",
    "role_quality_score",
    "application_score",
    "url",
]


missing_columns = [
    column
    for column in required_columns
    if column not in jobs.columns
]


if missing_columns:

    st.error("❌ Some required columns are missing.")

    st.write("Missing columns:")

    st.write(missing_columns)

    st.write("Available columns:")

    st.write(list(jobs.columns))

    st.stop()


# ============================================================
# CLEAN DATA
# ============================================================

jobs = jobs.copy()

jobs["final_score"] = pd.to_numeric(
    jobs["final_score"],
    errors="coerce",
).fillna(0)


for column in [
    "technical_score",
    "freshness_score",
    "experience_score",
    "role_quality_score",
    "application_score",
]:

    jobs[column] = pd.to_numeric(
        jobs[column],
        errors="coerce",
    ).fillna(0)


# Convert text columns safely

for column in [
    "title",
    "company",
    "source",
    "location",
    "date",
    "recommendation",
    "why_recommended",
    "url",
]:

    jobs[column] = jobs[column].fillna("").astype(str)


# ============================================================
# CANDIDATE PROFILE
# ============================================================

st.divider()

st.subheader("👤 Your Candidate Profile")

col1, col2 = st.columns(2)


with col1:

    candidate_skills_text = st.text_input(
        "Your Skills",
        value=(
            "Python, "
            "Machine Learning, "
            "Artificial Intelligence, "
            "C++, "
            "HTML, "
            "CSS, "
            "JavaScript, "
            "DSA, "
            "OOPS"
        ),
    )


with col2:

    target_roles_text = st.text_input(
        "Target Roles",
        value=(
            "Machine Learning Engineer, "
            "AI Engineer, "
            "Software Engineer"
        ),
    )


preferred_locations_text = st.text_input(
    "Preferred Locations",
    value="India, Remote, Anywhere",
)


# ============================================================
# PARSE PROFILE
# ============================================================

candidate_skills = [
    skill.strip().lower()
    for skill in candidate_skills_text.split(",")
    if skill.strip()
]


target_roles = [
    role.strip().lower()
    for role in target_roles_text.split(",")
    if role.strip()
]


preferred_locations = [
    location.strip().lower()
    for location in preferred_locations_text.split(",")
    if location.strip()
]


# ============================================================
# PERSONALIZED MATCH FUNCTION
# ============================================================

def calculate_candidate_match(
    job,
    candidate_skills,
    target_roles,
    preferred_locations,
):

    title = str(job.get("title", "")).lower()
    company = str(job.get("company", "")).lower()
    location = str(job.get("location", "")).lower()

    # --------------------------------------------------------
    # JOB TEXT
    # --------------------------------------------------------

    job_text = " ".join(
        [
            str(job.get("title", "")),
            str(job.get("company", "")),
            str(job.get("why_recommended", "")),
            str(job.get("recommendation", "")),
        ]
    ).lower()


    # --------------------------------------------------------
    # SKILL MATCHING
    # --------------------------------------------------------

    matched_skills = []

    missing_skills = []


    for skill in candidate_skills:

        if skill in job_text:

            matched_skills.append(skill)

        else:

            missing_skills.append(skill)


    # --------------------------------------------------------
    # SKILL SCORE
    # --------------------------------------------------------

    if candidate_skills:

        skill_score = (
            len(matched_skills)
            / len(candidate_skills)
        ) * 100

    else:

        skill_score = 0


    # --------------------------------------------------------
    # ROLE MATCH
    # --------------------------------------------------------

    role_match = False

    for role in target_roles:

        role_words = role.split()

        if all(
            word in title
            for word in role_words
            if len(word) > 2
        ):

            role_match = True
            break


    # Also check simpler keyword overlap

    if not role_match:

        for role in target_roles:

            important_words = [
                word
                for word in role.split()
                if len(word) > 3
            ]

            if any(
                word in title
                for word in important_words
            ):

                role_match = True
                break


    # --------------------------------------------------------
    # LOCATION MATCH
    # --------------------------------------------------------

    location_match = False

    for preferred in preferred_locations:

        if preferred in location:

            location_match = True
            break


    # Remote / Anywhere handling

    if (
        "remote" in preferred_locations
        and (
            "remote" in location
            or "anywhere" in location
        )
    ):

        location_match = True


    if (
        "anywhere" in preferred_locations
        and location.strip()
    ):

        location_match = True


    # --------------------------------------------------------
    # ORIGINAL AI SCORE
    # --------------------------------------------------------

    original_score = float(
        job.get("final_score", 0)
    )


    # --------------------------------------------------------
    # PERSONALIZED SCORE
    #
    # 40% skills
    # 30% role
    # 15% location
    # 15% original AI score
    # --------------------------------------------------------

    role_score = 100 if role_match else 0

    location_score = 100 if location_match else 0

    personalized_score = (
        skill_score * 0.40
        + role_score * 0.30
        + location_score * 0.15
        + original_score * 0.15
    )


    personalized_score = max(
        0,
        min(100, personalized_score),
    )


    # --------------------------------------------------------
    # EXPLANATION
    # --------------------------------------------------------

    reasons = []


    if matched_skills:

        reasons.append(
            f"{len(matched_skills)} candidate skill(s) matched"
        )


    if role_match:

        reasons.append(
            "target role matches the job"
        )


    if location_match:

        reasons.append(
            "location preference is compatible"
        )


    if not reasons:

        reasons.append(
            "limited direct profile match detected"
        )


    explanation = "; ".join(reasons)


    return {

        "candidate_match_score": round(
            personalized_score,
            2,
        ),

        "matched_skills": matched_skills,

        "missing_skills": missing_skills,

        "candidate_match_explanation": explanation,

    }


# ============================================================
# CALCULATE PERSONALIZED MATCHES
# ============================================================

personalized_jobs = []


for _, job in jobs.iterrows():

    result = calculate_candidate_match(
        job=job,
        candidate_skills=candidate_skills,
        target_roles=target_roles,
        preferred_locations=preferred_locations,
    )

    row = job.to_dict()

    row.update(result)

    personalized_jobs.append(row)


personalized_jobs = pd.DataFrame(
    personalized_jobs
)


# ============================================================
# PERSONALIZED METRICS
# ============================================================

st.divider()

st.subheader("🎯 Personalized AI Analysis")


if personalized_jobs.empty:

    st.warning("No jobs available.")

    st.stop()


top_personalized_score = personalized_jobs[
    "candidate_match_score"
].max()


excellent_personalized = (
    personalized_jobs[
        "candidate_match_score"
    ] >= 80
).sum()


good_personalized = (
    (
        personalized_jobs[
            "candidate_match_score"
        ] >= 60
    )
    &
    (
        personalized_jobs[
            "candidate_match_score"
        ] < 80
    )
).sum()


col1, col2, col3, col4 = st.columns(4)


with col1:

    st.metric(
        "Jobs Analyzed",
        len(personalized_jobs),
    )


with col2:

    st.metric(
        "Best Candidate Match",
        f"{top_personalized_score:.0f}/100",
    )


with col3:

    st.metric(
        "Excellent Matches",
        excellent_personalized,
    )


with col4:

    st.metric(
        "Good Matches",
        good_personalized,
    )


# ============================================================
# FILTERS
# ============================================================

st.divider()

st.subheader("🔎 Filter Jobs")


col1, col2, col3 = st.columns(3)


with col1:

    min_score = st.slider(
        "Minimum Personalized Score",
        min_value=0,
        max_value=100,
        value=0,
    )


with col2:

    companies = ["All"]

    companies += sorted(
        personalized_jobs[
            "company"
        ]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )


    selected_company = st.selectbox(
        "Company",
        companies,
    )


with col3:

    recommendation_types = ["All"]

    recommendation_types += sorted(
        personalized_jobs[
            "recommendation"
        ]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )


    selected_recommendation = st.selectbox(
        "AI Recommendation",
        recommendation_types,
    )


# ============================================================
# APPLY FILTERS
# ============================================================

filtered = personalized_jobs.copy()


filtered = filtered[
    filtered[
        "candidate_match_score"
    ] >= min_score
]


if selected_company != "All":

    filtered = filtered[
        filtered["company"]
        == selected_company
    ]


if selected_recommendation != "All":

    filtered = filtered[
        filtered["recommendation"]
        == selected_recommendation
    ]


# ============================================================
# SORT
# ============================================================

filtered = filtered.sort_values(
    by=[
        "candidate_match_score",
        "final_score",
    ],
    ascending=False,
)


st.write(
    f"Showing **{len(filtered)}** "
    f"of **{len(personalized_jobs)}** jobs"
)


# ============================================================
# BEST JOB
# ============================================================

if not filtered.empty:

    top_job = filtered.iloc[0]

    st.divider()

    st.subheader("🏆 Best Job For You")


    with st.container(border=True):

        top_score = float(
            top_job[
                "candidate_match_score"
            ]
        )


        original_score = float(
            top_job[
                "final_score"
            ]
        )


        st.markdown(
            f"## {top_job['title']}"
        )


        st.write(
            f"**Company:** "
            f"{top_job['company']}"
        )


        st.write(
            f"**Location:** "
            f"{top_job['location']}"
        )


        st.write(
            f"**Original AI Job Score:** "
            f"{original_score:.0f}/100"
        )


        st.write(
            f"**Personalized Candidate Match:** "
            f"{top_score:.0f}/100"
        )


        st.write(
            f"**Why it matches you:** "
            f"{top_job['candidate_match_explanation']}"
        )


        matched = top_job[
            "matched_skills"
        ]


        missing = top_job[
            "missing_skills"
        ]


        if matched:

            st.write(
                "**Matched Skills:** "
                + ", ".join(matched)
            )


        if missing:

            st.write(
                "**Potential Skills to Learn:** "
                + ", ".join(
                    missing[:10]
                )
            )


        url = str(
            top_job["url"]
        ).strip()


        if (
            url
            and url.lower() != "nan"
            and url.startswith(("http://", "https://"))
        ):

            st.link_button(
                "🚀 Apply to Top Recommendation",
                url,
            )


# ============================================================
# ALL RECOMMENDATIONS
# ============================================================

st.divider()

st.subheader(
    "💼 Personalized AI Job Recommendations"
)


for _, job in filtered.iterrows():

    candidate_score = float(
        job[
            "candidate_match_score"
        ]
    )


    original_score = float(
        job["final_score"]
    )


    title = str(
        job["title"]
    )


    company = str(
        job["company"]
    )


    source = str(
        job["source"]
    )


    location = str(
        job["location"]
    )


    date = str(
        job["date"]
    )


    why = str(
        job["why_recommended"]
    )


    explanation = str(
        job[
            "candidate_match_explanation"
        ]
    )


    recommendation = str(
        job["recommendation"]
    )


    url = str(
        job["url"]
    ).strip()


    # --------------------------------------------------------
    # MATCH BADGE
    # --------------------------------------------------------

    if candidate_score >= 80:

        badge = "🟢 EXCELLENT CANDIDATE MATCH"


    elif candidate_score >= 60:

        badge = "🟡 GOOD CANDIDATE MATCH"


    elif candidate_score >= 40:

        badge = "🟠 MODERATE CANDIDATE MATCH"


    else:

        badge = "🔴 LOW CANDIDATE MATCH"


    # --------------------------------------------------------
    # JOB CARD
    # --------------------------------------------------------

    with st.container(border=True):

        col1, col2 = st.columns(
            [5, 1]
        )


        with col1:

            st.markdown(
                f"### {title}"
            )


            st.write(
                f"**Company:** "
                f"{company}"
            )


            st.write(
                f"**Location:** "
                f"{location}"
            )


            st.write(
                f"**Source:** "
                f"{source}"
            )


            st.write(
                f"**Posted:** "
                f"{date}"
            )


            st.write(
                f"**System Recommendation:** "
                f"{recommendation}"
            )


            st.write(
                f"**Candidate Match:** "
                f"{badge}"
            )


        with col2:

            st.metric(
                "Personalized Score",
                f"{candidate_score:.0f}/100",
            )


        # ----------------------------------------------------
        # ORIGINAL AI REASON
        # ----------------------------------------------------

        st.markdown(
            "🤖 **Why the original AI recommended it:**"
        )


        st.write(
            why
        )


        # ----------------------------------------------------
        # PERSONALIZED REASON
        # ----------------------------------------------------

        st.markdown(
            "🎯 **Why it matches your profile:**"
        )


        st.write(
            explanation
        )


        # ----------------------------------------------------
        # SKILL ANALYSIS
        # ----------------------------------------------------

        with st.expander(
            "🧠 View Skill Analysis"
        ):

            matched_skills = job[
                "matched_skills"
            ]


            missing_skills = job[
                "missing_skills"
            ]


            if matched_skills:

                st.write(
                    "**Matched Skills**"
                )


                st.write(
                    ", ".join(
                        matched_skills
                    )
                )

            else:

                st.write(
                    "No direct skill matches detected."
                )


            if missing_skills:

                st.write(
                    "**Potential Skills to Learn**"
                )


                st.write(
                    ", ".join(
                        missing_skills[:15]
                    )
                )


        # ----------------------------------------------------
        # ORIGINAL SCORE BREAKDOWN
        # ----------------------------------------------------

        with st.expander(
            "📊 View Original AI Score Breakdown"
        ):

            c1, c2, c3 = st.columns(3)


            with c1:

                st.write(
                    f"Technical: "
                    f"{job['technical_score']:.0f}"
                )


                st.write(
                    f"Experience: "
                    f"{job['experience_score']:.0f}"
                )


            with c2:

                st.write(
                    f"Role Quality: "
                    f"{job['role_quality_score']:.0f}"
                )


                st.write(
                    f"Freshness: "
                    f"{job['freshness_score']:.0f}"
                )


            with c3:

                st.write(
                    f"Application: "
                    f"{job['application_score']:.0f}"
                )


                st.write(
                    f"Original Final Score: "
                    f"{original_score:.0f}/100"
                )


        # ----------------------------------------------------
        # APPLY BUTTON
        # ----------------------------------------------------

        if (
            url
            and url.lower() != "nan"
            and url.startswith(("http://", "https://"))
        ):

            st.link_button(
                "🚀 Apply for Job",
                url,
            )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "AI Job Intelligence System | "
    "Fresh Jobs → AI Relevance → Ranking → "
    "Recommendation → Personalized Candidate Matching"
)