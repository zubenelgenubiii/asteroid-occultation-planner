# asteroid occultation planner
Currently working on an asteroid ephemeris occultation planner! This is my progress so far! Currently am able to predict the visibility of specific asteroids above Auckland, and save them to a CSV file. The next step is using code to predict whether the asteroid will occult a visible star, and where and when it will do so. This is an AI-assisted project, as I am using Gemini to help teach me how to access NASA datasets, and implement code for occultation insights.

## Setup

From the repository root:

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python "22.12.26 Ephemeris Progress.py"
```
