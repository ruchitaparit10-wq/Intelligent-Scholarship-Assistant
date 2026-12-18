
def get_response_language(question):
    text = question.lower().strip()
    return "en"


def understand_question(question):
    return "unknown"


def get_bot_response(question):
    return "Please ask a scholarship-related question."