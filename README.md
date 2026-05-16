# InspireWorks IVR Demo — Plivo Voice API

A Forward-Deployed Engineer assignment demonstrating outbound calling,
OTP authentication, and a multi-level IVR using **Plivo + Flask**.

---

## Flow

```
Outbound call initiated
        │
        ▼
OTP prompt (DDMM birthdate, 4 digits)
        │
   ┌────┴────┐
 Wrong     Correct
   │           │
re-prompt   Level 1: Language
                │
          ┌─────┴─────┐
        Eng (1)     Esp (2)
          │             │
     Level 2        Level 2
    ┌──┴──┐        ┌──┴──┐
  Audio  Connect  Audio  Connect
  (1)    (2)      (1)    (2)
```

---

## Prerequisites

| Tool | Install |
|------|---------|
| Python 3.9+ | [python.org](https://python.org) |
| ngrok | [ngrok.com](https://ngrok.com) — exposes localhost to Plivo |
| Plivo account | Provided credentials below |

---

## Credentials

| Key | Value |
|-----|-------|
| Auth ID | `MAYMYZMWEYNMM1YTA2MW` |
| Auth Token | `ZjMwYTI5NmEtMWY2Zi00ZGZkLWEyZGUtZjM5MzZh` |
| Plivo Number | `+91 80 3573 6861` (use as `918035736861`) |

> ⚠️ These are **live credentials**. Do not commit them to a public repo.
> Use environment variables in production (see below).

---

## Setup & Run

### 1. Clone / unzip the project

```bash
cd inspireworks-ivr
```

### 2. Create a virtual environment & install dependencies

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure your target phone number

Edit **`app.py`** and set `TO_NUMBER` to your phone number in E.164 format  
(e.g. `"919876543210"` for +91 98765 43210):

```python
TO_NUMBER = "917977781068"   # ← your number here
```

Or pass it as an environment variable:

```bash
export PLIVO_TO=919876543210
```

### 4. (Optional) Override OTP

The default OTP is `"2603"` (March 15). To change it:

```python
OTP_SECRET = "DDMM"   # e.g. "2507" for July 25
```

### 5. Start the Flask server

```bash
python app.py
```

Server runs at `http://localhost:5000`.

### 6. Expose localhost via ngrok

In a **new terminal**:

```bash
ngrok http 5000
```

Copy the HTTPS forwarding URL, e.g. `https://abc123.ngrok-free.app`.

> Plivo **must** reach your server over the public internet, so ngrok is required locally.

### 7. Trigger the outbound call

**Option A — Browser UI:**  
Open `https://abc123.ngrok-free.app/` in your browser and click **Make Call**.

**Option B — Direct URL:**  
Open `https://abc123.ngrok-free.app/call` in your browser.

**Option C — curl:**
```bash
curl https://abc123.ngrok-free.app/call
```

---

## Environment Variables (production)

```bash
export PLIVO_AUTH_ID=MAYMYZMWEYNMM1YTA2MW
export PLIVO_AUTH_TOKEN=ZjMwYTI5NmEtMWY2Zi00ZGZkLWEyZGUtZjM5MzZh
export PLIVO_FROM=918035736861
export PLIVO_TO=91XXXXXXXXXX
export PORT=5000
```

---

## IVR Routes Reference

| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Simple HTML trigger UI |
| `/trigger` | POST | UI form submission → makes call |
| `/call` | GET | Direct API call trigger |
| `/otp` | GET/POST | OTP prompt (answer URL) |
| `/otp/verify` | POST | OTP validation |
| `/ivr` | GET/POST | Level 1 — language selection |
| `/ivr/level2` | POST | Level 2 — action menu |
| `/ivr/action/<lang>` | POST | Execute action (play audio / forward) |

---

## Testing the Flow

1. Call is placed to your phone.
2. Answer → hear "Please enter your 4-digit OTP…"
3. Enter **wrong** digits (e.g. `1234`) → hear "Incorrect OTP. Please try again."
4. Enter **correct** OTP (`2603` by default) → hear "OTP verified. Welcome!"
5. Press **1** for English or **2** for Spanish.
6. Press **1** to hear audio, or **2** to be forwarded to the associate number.

---

## Key Implementation Notes

- **OTP re-prompt**: handled by redirecting back to `/otp` on mismatch — no session state needed.
- **DTMF capture**: uses Plivo `GetInput` XML element with `numDigits=4` for OTP, `numDigits=1` for menu choices.
- **Language branching**: the lang context is passed as a URL path parameter (`/ivr/action/en` vs `/ivr/action/es`).
- **Audio playback**: uses a publicly accessible MP3 via Plivo's `Play` XML element.
- **Call forwarding**: uses Plivo's `Dial > Number` XML element.
- **Invalid input**: all menus redirect back to themselves on unrecognised digit.
