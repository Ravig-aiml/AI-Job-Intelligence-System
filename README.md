AI Job Intelligence System

1. Project Overview

AI Job Intelligence System is an AI-powered job discovery and recommendation pipeline. It collects fresh job data, filters relevant opportunities, scores jobs using multiple signals, ranks them, and then personalizes the recommendations for a candidate.

2. Main Features

Fresh job collection from job sources

Relevance filtering

AI-based job scoring and ranking

Recommendation labels such as Excellent Match, Good Match, and Low Priority

Personalized candidate matching

Candidate skill matching and missing-skill identification

Target-role matching

Preferred-location matching

Interactive Streamlit dashboard

Direct application links

Original AI score breakdown

3. Current Dashboard

The Streamlit dashboard displays:

Jobs analyzed

Best candidate match score

Excellent and good matches

Candidate profile inputs

Job filters

Best job for the candidate

Personalized job cards

Matched and potential skills to learn

Original technical, freshness, experience, role-quality and application scores

4. Data Flow

Fresh Jobs → Relevance Filtering → AI Scoring → Ranking → Recommendation → Candidate Matching → Streamlit Dashboard

5. Project Structure

AI-Engineer-Demo/
├── dashboard/
│   └── app.py
├── data/
│   ├── raw/
│   │   ├── fresh_jobs.csv
│   │   └── research_papers.csv
│   └── processed/
│       ├── relevant_ai_jobs.csv
│       ├── ranked_ai_jobs.csv
│       ├── ai_job_recommendations.csv
│       └── research_papers_enriched.csv
├── src/
│   ├── crawlers/
│   ├── extraction/
│   ├── freshness/
│   ├── resolution/
│   ├── processors/
│   │   └── candidate_matcher.py
│   ├── storage/
│   ├── utils/
│   ├── config.py
│   ├── main.py
│   └── models.py
├── requirements.txt
├── .env.example
└── README.md

6. Running the Dashboard

Activate the project virtual environment and run:

streamlit run dashboard\app.py

Then open:

http://localhost:8501

7. Example Result

The current dashboard successfully analyzes 9 jobs and produces a personalized ranking. The best current result is the Software Engineer, Machine Learning Platform, New Grad role at Quora with an original AI score of 97/100 and a personalized candidate match of 64/100.

8. Technologies

Python

Pandas

Streamlit

Async web/data collection

AI/LLM-assisted processing

CSV-based data pipeline

9. Project Goal

The goal is to reduce the time a candidate spends searching through large numbers of job listings by automatically identifying relevant opportunities and explaining why each job is recommended.

10. Submission Note

This project is intended as an AI Engineer internship demonstration showing an end-to-end pipeline from job data collection to intelligent ranking and personalized candidate recommendations.
