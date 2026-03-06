"""
CMS Chatbot API (Dev Version)
Run with: uvicorn chatbot_api:app --reload --port 8000
"""

import logging
import re
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import google.generativeai as genai

# --------------------------------
# Logging
# --------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --------------------------------
# Gemini API (HARDCODED DEV KEY)
# --------------------------------
API_KEY = "AIzaSyAdVleth99KH65NAoN8YaQA11wwHVvj51k"

genai.configure(api_key=API_KEY)

model = genai.GenerativeModel("gemini-2.5-flash")

# --------------------------------
# FastAPI App
# --------------------------------
app = FastAPI(title="CMS Chatbot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------
# Request Schema
# --------------------------------
class ChatRequest(BaseModel):
    user_id: str
    message: str


# --------------------------------
# Detect Response Type
# --------------------------------
def detect_response_type(message: str):

    message = message.strip()

    if message.endswith("?"):
        return "negative"

    elif message.endswith(".") or message.endswith("!"):
        return "positive"

    else:
        return "neutral"


# --------------------------------
# Generate Logical CMS Response
# --------------------------------
def generate_cms_response(message: str):

    msg = message.strip().lower()

    response_type = detect_response_type(msg)

    # NEGATIVE (Questions)
    if response_type == "negative":

        match = re.search(r"is there (a|an|any)?\s*(.*)\?", msg)

        if match:
            subject = match.group(2).strip()
            return f"No, there is no {subject}."

        # fallback
        words = re.findall(r'\b\w+\b', msg)
        if words:
            subject = words[-1]
            return f"No, there is no {subject}."

        return "No emergency detected."

    # POSITIVE (Statements / Alerts)
    elif response_type == "positive":

        words = re.findall(r'\b\w+\b', msg)

        if words:
            subject = words[-1]
            return f"Yes, there is {subject}."

        return "Yes, an alert condition has been detected."

    # NEUTRAL
    else:
        return "Please ask a clear question about the system status."


# --------------------------------
# Chat Endpoint
# --------------------------------
@app.post("/chat")
async def chat(req: ChatRequest):

    msg = req.message.strip()

    if not msg:
        return {"response": "Please type a message."}

    # Generate CMS logical response
    cms_message = generate_cms_response(msg)

    # Gemini handles language detection + translation
    prompt = f"""
The user wrote the following message:

"{msg}"

1. Detect the language of the message (even if written in Roman script like Hinglish or Tanglish).
2. Translate the following CMS response into that language.
3. Use the correct native script (Devanagari, Tamil, Telugu, Bengali etc.)

CMS response:
"{cms_message}"

Return ONLY the translated response.
"""

    try:
        response = model.generate_content(prompt)

        text = None
        if response:
            try:
                text = response.text
            except:
                pass

        if text and text.strip():
            return {"response": text.strip()}

    except Exception as e:
        logger.exception("Gemini API error: %s", e)

    return {"response": "Sorry, I couldn't process that."}


# --------------------------------
# Health Check
# --------------------------------
@app.get("/health")
async def health():
    return {"status": "ok", "service": "cms-chatbot"}


# --------------------------------
# Run Server
# --------------------------------
if __name__ == "__main__":

    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)