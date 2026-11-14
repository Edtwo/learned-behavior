"""The short end-of-run survey. One definition, used by the browser (via webgame.session) and by the analysis.

Answers are 1-5 (Likert) or a fixed choice. There is NO free-text box: free text invites names and other
personal details, and the data must stay anonymous.
"""
SURVEY = [
    {"id": "fun", "text": "How fun was this run?", "type": "scale", "low": "Not fun", "high": "Very fun"},
    {"id": "felt_read", "text": "Did the Wolf seem to learn how you play?", "type": "scale",
     "low": "Not at all", "high": "Very much"},
    {"id": "fair", "text": "Did losing (or winning) feel fair?", "type": "scale", "low": "Unfair", "high": "Fair"},
    {"id": "changed_style", "text": "Did you change how you played to trick the Wolf?", "type": "choice",
     "options": ["No", "A little", "A lot"]},
    {"id": "clear", "text": "Did you understand what the Wolf was about to do?", "type": "scale",
     "low": "Confusing", "high": "Clear"},
    {"id": "again", "text": "Would you play again?", "type": "choice", "options": ["No", "Maybe", "Yes"]},
]
SURVEY_IDS = {q["id"] for q in SURVEY}


def valid_answer(q: dict, a) -> bool:
    if q["type"] == "scale":
        return isinstance(a, int) and 1 <= a <= 5
    return a in q["options"]
