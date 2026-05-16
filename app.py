
"""
InspireWorks IVR Demo — Plivo Voice API
Outbound call → OTP auth (DDMM birthdate) → Level-1 language → Level-2 action
"""

import os
from flask import Flask, Response, request, url_for
from plivo import plivoxml
import plivo

# ──────────────────────────────────────────────
# CONFIG  (override via env vars or edit here)
# ──────────────────────────────────────────────
AUTH_ID    = os.getenv("PLIVO_AUTH_ID",    <Auth_id_provided>)
AUTH_TOKEN = os.getenv("PLIVO_AUTH_TOKEN", <Auth_token_provided>)
FROM_NUMBER = os.getenv("PLIVO_FROM",      <Number_provided_by_plivo>)   # Plivo DID (E.164 without +)
TO_NUMBER   = os.getenv("PLIVO_TO",        "91XXXXXXXXXX")   # <-- replace with your number

# ── OTP: your birthdate in DDMM format ──
OTP_SECRET  = "2603"   # e.g. 26 March →2650-its my birthday

# ── Placeholder "live associate" number ──
ASSOCIATE_NUMBER = <Associate_number> # provided by executive

# ── Publicly accessible MP3 for audio playback ──
AUDIO_URL = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"

# ── Public base URL (ngrok) ──
BASE_URL = os.getenv("BASE_URL", "https://armchair-jalapeno-unmarked.ngrok-free.dev")

# ──────────────────────────────────────────────
app = Flask(__name__)

# ─────────────────────────────────────────────────────────────
#  ROUTE 1 — trigger outbound call  GET /call
# ─────────────────────────────────────────────────────────────
@app.route("/call", methods=["GET"])
def make_call():
    """Simple endpoint to kick off the outbound call."""
    client = plivo.RestClient(AUTH_ID, AUTH_TOKEN)
    answer_url = BASE_URL + "/otp"
    response = client.calls.create(
        from_=FROM_NUMBER,
        to_=TO_NUMBER,
        answer_url=answer_url,
        answer_method="POST",
    )
    return f"<h2>✅ Call initiated!</h2><pre>{response}</pre>"


# ─────────────────────────────────────────────────────────────
#  ROUTE 2 — OTP prompt  (answer URL Plivo hits when call connects)
# ─────────────────────────────────────────────────────────────
@app.route("/otp", methods=["GET", "POST"])
def otp_prompt():
    """Prompt caller to enter 4-digit OTP (birthdate DDMM)."""
    resp = plivoxml.ResponseElement()
    resp.add(
        plivoxml.GetInputElement()
        .set_action(url_for("otp_verify", _external=True))
        .set_method("POST")
        .set_input_type("dtmf")
        .set_num_digits(4)
        .set_digit_end_timeout(5)
        .set_redirect(True)
        .add(plivoxml.SpeakElement(
            "Welcome to InspireWorks. "
            "Please enter your 4-digit O T P, "
            "which is your birthdate in D D M M format.",
            loop=1
        ))
    )
    # Fallback if caller doesn't press anything
    resp.add(plivoxml.SpeakElement("We did not receive any input. Please call again."))
    resp.add(plivoxml.HangupElement())
    return Response(resp.to_string(), mimetype="text/xml")


# ─────────────────────────────────────────────────────────────
#  ROUTE 3 — OTP verification
# ─────────────────────────────────────────────────────────────
@app.route("/otp/verify", methods=["POST"])
def otp_verify():
    """Check DTMF input against OTP; re-prompt on failure."""
    digits = request.values.get("Digits", "")
    resp = plivoxml.ResponseElement()

    if digits == OTP_SECRET:
        # Authenticated → go to IVR Level 1
        resp.add(plivoxml.SpeakElement("O T P verified. Welcome!"))
        resp.add(plivoxml.RedirectElement(
            url_for("ivr_level1", _external=True), method="POST"
        ))
    else:
        # Wrong OTP — re-prompt
        resp.add(plivoxml.SpeakElement(
            "Incorrect O T P. Please try again."
        ))
        resp.add(plivoxml.RedirectElement(
            url_for("otp_prompt", _external=True), method="POST"
        ))

    return Response(resp.to_string(), mimetype="text/xml")


# ─────────────────────────────────────────────────────────────
#  ROUTE 4 — IVR Level 1: Language selection
# ─────────────────────────────────────────────────────────────
@app.route("/ivr", methods=["GET", "POST"])
def ivr_level1():
    """Level 1: choose language."""
    resp = plivoxml.ResponseElement()
    resp.add(
        plivoxml.GetInputElement()
        .set_action(url_for("ivr_level2", _external=True))
        .set_method("POST")
        .set_input_type("dtmf")
        .set_num_digits(1)
        .set_digit_end_timeout(5)
        .set_redirect(True)
        .add(plivoxml.SpeakElement(
            "Please select your language. "
            "Press 1 for English. "
            "Presione 2 para Español."
        ))
    )
    resp.add(plivoxml.SpeakElement("No input received. Please call again."))
    resp.add(plivoxml.HangupElement())
    return Response(resp.to_string(), mimetype="text/xml")


# ─────────────────────────────────────────────────────────────
#  ROUTE 5 — IVR Level 2: Action menu (per language)
# ─────────────────────────────────────────────────────────────
@app.route("/ivr/level2", methods=["POST"])
def ivr_level2():
    """Level 2: action based on language choice."""
    lang_digit = request.values.get("Digits", "")
    resp = plivoxml.ResponseElement()

    if lang_digit == "1":
        prompt = (
            "You selected English. "
            "Press 1 to hear an audio message. "
            "Press 2 to connect to a live associate."
        )
        action_url = url_for("ivr_action", lang="en", _external=True)
    elif lang_digit == "2":
        prompt = (
            "Seleccionó Español. "
            "Presione 1 para escuchar un mensaje de audio. "
            "Presione 2 para conectarse con un asociado."
        )
        action_url = url_for("ivr_action", lang="es", _external=True)
    else:
        # Invalid — go back to Level 1
        resp.add(plivoxml.SpeakElement("Invalid selection. Let's try again."))
        resp.add(plivoxml.RedirectElement(
            url_for("ivr_level1", _external=True), method="POST"
        ))
        return Response(resp.to_string(), mimetype="text/xml")

    resp.add(
        plivoxml.GetInputElement()
        .set_action(action_url)
        .set_method("POST")
        .set_input_type("dtmf")
        .set_num_digits(1)
        .set_digit_end_timeout(5)
        .set_redirect(True)
        .add(plivoxml.SpeakElement(prompt))
    )
    resp.add(plivoxml.SpeakElement("No input received. Goodbye."))
    resp.add(plivoxml.HangupElement())
    return Response(resp.to_string(), mimetype="text/xml")


# ─────────────────────────────────────────────────────────────
#  ROUTE 6 — IVR action: play audio OR connect associate
# ─────────────────────────────────────────────────────────────
@app.route("/ivr/action/<lang>", methods=["POST"])
def ivr_action(lang):
    """Execute the chosen action."""
    digit = request.values.get("Digits", "")
    resp = plivoxml.ResponseElement()

    if digit == "1":
        # Play audio message
        if lang == "es":
            resp.add(plivoxml.SpeakElement("Reproduciendo su mensaje de audio."))
        else:
            resp.add(plivoxml.SpeakElement("Playing your audio message now."))
        resp.add(plivoxml.PlayElement(AUDIO_URL))
        resp.add(plivoxml.SpeakElement("Thank you for calling InspireWorks. Goodbye!"))
        resp.add(plivoxml.HangupElement())

    elif digit == "2":
        # Connect to live associate
        if lang == "es":
            resp.add(plivoxml.SpeakElement("Conectándole con un asociado. Por favor espere."))
        else:
            resp.add(plivoxml.SpeakElement("Connecting you to a live associate. Please hold."))
        resp.add(
            plivoxml.DialElement()
            .add(plivoxml.NumberElement(ASSOCIATE_NUMBER))
        )
        resp.add(plivoxml.SpeakElement("Sorry, no associate is available. Goodbye."))
        resp.add(plivoxml.HangupElement())

    else:
        # Invalid input → back to Level 2
        resp.add(plivoxml.SpeakElement("Invalid selection."))
        resp.add(plivoxml.RedirectElement(
            url_for("ivr_level2", _external=True), method="POST"
        ))

    return Response(resp.to_string(), mimetype="text/xml")


# ─────────────────────────────────────────────────────────────
#  OPTIONAL FRONTEND — simple HTML trigger page
# ─────────────────────────────────────────────────────────────
@app.route("/", methods=["GET"])
def index():
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <title>InspireWorks IVR Demo</title>
      <style>
        body {{ font-family: sans-serif; max-width: 480px; margin: 60px auto; }}
        input {{ width: 100%; padding: 8px; margin: 8px 0; box-sizing: border-box; }}
        button {{ padding: 10px 24px; background: #4f46e5; color: #fff; border: none;
                  border-radius: 6px; cursor: pointer; font-size: 16px; }}
        button:hover {{ background: #4338ca; }}
        pre {{ background: #f3f4f6; padding: 12px; border-radius: 6px; }}
      </style>
    </head>
    <body>
      <h2>InspireWorks IVR — Outbound Call Trigger</h2>
      <p>Configured FROM: <code>{FROM_NUMBER}</code></p>
      <form action="/trigger" method="POST">
        <label>Target phone number (E.164, e.g. 919876543210):</label>
        <input name="to" value="{TO_NUMBER}" />
        <button type="submit">📞 Make Call</button>
      </form>
    </body>
    </html>
    """
    return html


@app.route("/trigger", methods=["POST"])
def trigger():
    """UI form handler — makes call to the submitted number."""
    to_number = request.form.get("to", TO_NUMBER).strip()
    client = plivo.RestClient(AUTH_ID, AUTH_TOKEN)
    answer_url = BASE_URL + "/otp"
    response = client.calls.create(
        from_=FROM_NUMBER,
        to_=to_number,
        answer_url=answer_url,
        answer_method="POST",
    )
    return f"<h2>✅ Call initiated to {to_number}</h2><pre>{response}</pre><a href='/'>← Back</a>"


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
