# NYC Restaurant Health Grades

This project pulls New York City restaurant inspection results from NYC Open Data, cleans them up, and shows them in a Streamlit app. The raw data has one row per violation, so the pipeline turns it into one row per restaurant with its latest inspection score, its most recent letter grade, and how many critical violations it has had since January 2025. The app answers questions like which cuisines and boroughs tend to score best or worst on inspections, and lets you filter down to a ZIP code to see restaurants on a map colored by grade.
