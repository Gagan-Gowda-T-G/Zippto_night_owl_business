# Zippto Night Owl
Late-night orders lose Rs 21.52 each today; free delivery lifts orders but lowers margin, and the lift fades.

Live dashboard: https://zipptonightowlbusiness-brqr7lmcmokaqxqv32bs9v.streamlit.app/ | Report: [PDF](Zippto_Night_Owl_Report.pdf) | Answers: [ANSWERS.md](ANSWERS.md)

## Reproduce
    pip install -r requirements.txt -r requirements-analysis.txt
    python run.py && python experiment.py && python report.py
    streamlit run app.py
