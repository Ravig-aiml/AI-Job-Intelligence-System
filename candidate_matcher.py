"""
Candidate Match Engine
----------------------
Calculates how well a candidate matches each job.

Scoring:
- Skill Match:       60 points
- Target Role Match: 25 points
- Location Match:    15 points

Total: 100 points
"""

import re


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(value):
    """Convert any value into safe lowercase searchable text."""

    if value is None:
        return ""

    try:
        text = str(value)
    except Exception:
        return ""

    if text.lower() in {"nan", "none"}:
        return ""

    return text.lower().strip()


# ============================================================
# SKILL DATABASE
# ============================================================

SKILLS = [
    "python",
    "c++",
    "java",
    "javascript",
    "typescript",
    "sql",

    "machine learning",
    "deep learning",
    "artificial intelligence",
    "nlp",
    "natural language processing",
    "computer vision",

    "tensorflow",
    "pytorch",
    "scikit-learn",
    "pandas",
    "numpy",

    "docker",
    "kubernetes",

    "aws",
    "azure",
    "gcp",

    "git",
    "github",

    "flask",
    "fastapi",
    "react",

    "data science",
    "data analysis",
    "statistics",

    "llm",
    "generative ai",
    "generative artificial intelligence",

    "agents",
    "ai agents",

    "rest api",
    "apis",

    "html",
    "css",

    "dsa",
    "oops",
]


# ============================================================
# SKILL EXTRACTION
# ============================================================

def extract_skills(text):
    """
    Detect known technical skills from text.
    """

    text = normalize_text(text)

    found = []

    for skill in SKILLS:

        # Escape special characters such as c++
        pattern = re.escape(skill)

        if re.search(pattern, text):
            found.append(skill)

    return sorted(set(found))


# ============================================================
# ROLE MATCHING
# ============================================================

def calculate_role_score(job_title, target_roles):
    """
    Calculate target-role compatibility.

    Maximum: 25 points.
    """

    if not target_roles:
        return 0

    job_title = normalize_text(job_title)

    if not job_title:
        return 0

    best_score = 0

    for role in target_roles:

        role = normalize_text(role)

        if not role:
            continue

        # Exact phrase match
        if role in job_title:
            best_score = max(best_score, 25)
            continue

        # Word-level similarity
        role_words = [
            word
            for word in re.findall(r"[a-zA-Z]+", role)
            if len(word) >= 3
        ]

        if not role_words:
            continue

        matches = sum(
            1
            for word in role_words
            if word in job_title
        )

        ratio = matches / len(role_words)

        if ratio >= 0.75:
            best_score = max(best_score, 22)

        elif ratio >= 0.50:
            best_score = max(best_score, 18)

        elif ratio > 0:
            best_score = max(best_score, 10)

    return best_score


# ============================================================
# LOCATION MATCHING
# ============================================================

def calculate_location_score(
    job_location,
    preferred_locations
):
    """
    Calculate location compatibility.

    Maximum: 15 points.
    """

    job_location = normalize_text(job_location)

    if not preferred_locations:
        return 0

    if not job_location:
        return 0

    for location in preferred_locations:

        location = normalize_text(location)

        if not location:
            continue

        # Direct location match
        if location in job_location:
            return 15

        # Remote compatibility
        if location == "remote" and "remote" in job_location:
            return 15

        # Anywhere compatibility
        if location == "anywhere" and "anywhere" in job_location:
            return 15

        # India compatibility
        if location == "india":

            india_terms = [
                "india",
                "indian",
                "bangalore",
                "bengaluru",
                "delhi",
                "mumbai",
                "pune",
                "hyderabad",
                "chennai",
                "noida",
                "gurgaon",
                "gurugram",
                "indore",
            ]

            if any(
                term in job_location
                for term in india_terms
            ):
                return 15

    # A job marked Anywhere is generally compatible
    if "anywhere" in job_location:
        return 15

    # Remote jobs are compatible with remote preference
    if "remote" in job_location:

        for location in preferred_locations:

            if normalize_text(location) in {
                "remote",
                "anywhere",
            }:
                return 15

    return 0


# ============================================================
# MAIN CANDIDATE MATCH FUNCTION
# ============================================================

def calculate_candidate_match(
    job,
    candidate_skills,
    target_roles=None,
    preferred_locations=None,
):
    """
    Calculate personalized candidate-job compatibility.

    Returns:
        candidate_match_score
        matched_skills
        missing_skills
        candidate_match_explanation
    """

    # --------------------------------------------------------
    # CLEAN INPUTS
    # --------------------------------------------------------

    candidate_skills = [
        normalize_text(skill)
        for skill in (candidate_skills or [])
        if normalize_text(skill)
    ]

    candidate_skills = sorted(
        set(candidate_skills)
    )

    target_roles = [
        normalize_text(role)
        for role in (target_roles or [])
        if normalize_text(role)
    ]

    preferred_locations = [
        normalize_text(location)
        for location in (preferred_locations or [])
        if normalize_text(location)
    ]

    # --------------------------------------------------------
    # JOB INFORMATION
    # --------------------------------------------------------

    job_title = normalize_text(
        job.get("title")
    )

    job_company = normalize_text(
        job.get("company")
    )

    job_location = normalize_text(
        job.get("location")
    )

    # Combine all useful job information
    job_text = " ".join(
        [
            normalize_text(job.get("title")),
            normalize_text(job.get("company")),
            normalize_text(job.get("location")),
            normalize_text(job.get("why_recommended")),
            normalize_text(job.get("recommendation")),
            normalize_text(job.get("description")),
            normalize_text(job.get("skills")),
            normalize_text(job.get("requirements")),
        ]
    )

    # --------------------------------------------------------
    # DETECT JOB SKILLS
    # --------------------------------------------------------

    detected_job_skills = extract_skills(
        job_text
    )

    # --------------------------------------------------------
    # MATCH CANDIDATE SKILLS
    # --------------------------------------------------------

    matched_skills = []

    for candidate_skill in candidate_skills:

        # Direct match
        if candidate_skill in detected_job_skills:
            matched_skills.append(
                candidate_skill
            )
            continue

        # Search candidate skill in complete job text
        if candidate_skill in job_text:
            matched_skills.append(
                candidate_skill
            )

    matched_skills = sorted(
        set(matched_skills)
    )

    # --------------------------------------------------------
    # MISSING JOB SKILLS
    # --------------------------------------------------------

    missing_skills = [
        skill
        for skill in detected_job_skills
        if skill not in matched_skills
    ]

    # ========================================================
    # 1. SKILL SCORE — 60 POINTS
    # ========================================================

    if detected_job_skills:

        skill_ratio = (
            len(matched_skills)
            / len(detected_job_skills)
        )

        skill_score = skill_ratio * 60

    elif candidate_skills:

        # If the job contains no detectable skills,
        # do not give a strong skill score.
        skill_score = 0

    else:

        skill_score = 30

    skill_score = min(
        max(skill_score, 0),
        60
    )

    # ========================================================
    # 2. TARGET ROLE SCORE — 25 POINTS
    # ========================================================

    role_score = calculate_role_score(
        job_title,
        target_roles
    )

    # ========================================================
    # 3. LOCATION SCORE — 15 POINTS
    # ========================================================

    location_score = calculate_location_score(
        job_location,
        preferred_locations
    )

    # ========================================================
    # FINAL SCORE
    # ========================================================

    final_score = (
        skill_score
        + role_score
        + location_score
    )

    final_score = round(
        min(max(final_score, 0), 100),
        1
    )

    # ========================================================
    # MATCH LEVEL
    # ========================================================

    if final_score >= 80:

        match_level = "Excellent Match"

    elif final_score >= 60:

        match_level = "Good Match"

    elif final_score >= 40:

        match_level = "Moderate Match"

    else:

        match_level = "Low Match"

    # ========================================================
    # EXPLANATION
    # ========================================================

    reasons = []

    if matched_skills:

        reasons.append(
            f"{len(matched_skills)} relevant "
            f"candidate skill(s) matched"
        )

    if role_score >= 25:

        reasons.append(
            "target role directly matches the job"
        )

    elif role_score >= 18:

        reasons.append(
            "job is closely related to target roles"
        )

    elif role_score > 0:

        reasons.append(
            "job has partial target-role overlap"
        )

    if location_score == 15:

        reasons.append(
            "location preference is compatible"
        )

    if not reasons:

        reasons.append(
            "limited direct candidate-job overlap"
        )

    explanation = "; ".join(
        reasons
    )

    # ========================================================
    # RETURN RESULT
    # ========================================================

    return {
        "candidate_match_score": final_score,

        "matched_skills": matched_skills,

        "missing_skills": missing_skills,

        "candidate_match_explanation": explanation,

        "candidate_match_level": match_level,

        "candidate_skill_score": round(
            skill_score,
            1
        ),

        "candidate_role_score": round(
            role_score,
            1
        ),

        "candidate_location_score": round(
            location_score,
            1
        ),
    }


# ============================================================
# CONVENIENCE WRAPPER
# ============================================================

def match_job_to_candidate(
    job,
    candidate_skills,
    target_roles=None,
    preferred_locations=None,
):
    """
    Match a single job against a candidate.
    """

    result = calculate_candidate_match(
        job=job,
        candidate_skills=candidate_skills,
        target_roles=target_roles,
        preferred_locations=preferred_locations,
    )

    # Convert pandas Series/dict safely
    if hasattr(job, "to_dict"):
        job_data = job.to_dict()
    else:
        job_data = dict(job)

    return {
        **job_data,
        **result,
    }