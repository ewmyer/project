# NYC restaurant health grades

This project shows users restaurants in their area (if they live in NYC) and rates them based on cleanliness/healthiness. It pulls New York City restaurant inspection results from NYC Open Data (https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j), cleans them up, and shows them in a Streamlit app. The raw data has one row per violation, so the pipeline turns it into one row per restaurant with its latest inspection score, its most recent letter grade, and how many critical violations it has had since January 2025. The app lets you filter down to a ZIP code to see restaurants on a map colored by grade. For this project I used Claude to help me find the right code to get my project idea across, and Copilot to properly embed my code into VS Code.

# How to install and run

```
pip install -r requirements.txt
python extract.py     # downloads inspections to data/raw_inspections.csv
python transform.py   # cleans and builds data/restaurants.csv
python -m streamlit run app.py
```