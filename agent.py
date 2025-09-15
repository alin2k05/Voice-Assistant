"""
Simple Jarvis-like AI Personal Assistant (Python)
Features:
 - Speech -> text (SpeechRecognition)
 - Text -> speech (pyttsx3)
 - Wikipedia search
 - Open websites (Google, YouTube)
 - Play song on YouTube (pywhatkit)
 - Tell time
 - Create quick notes (saved locally)
 - Open local applications (customize paths)
 - Optional: send email (you must supply credentials)
 - Optional: OpenAI GPT reply (requires API key and openai package)
"""

import speech_recognition as sr
import pyttsx3
import datetime
import wikipedia
import webbrowser
import os
import pywhatkit
import smtplib
import json
import sys

# Optional: OpenAI (uncomment if you installed openai)
# import openai
# import os as _os

# ---------- Configuration ----------
ASSISTANT_NAME = "Jarvis"   # wake word (optional)
VOICE_RATE = 165

# customize apps you want to open quickly (path examples)
APPS = {
    "vscode": r"C:\Users\<YourUser>\AppData\Local\Programs\Microsoft VS Code\Code.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    # Add more: "notepad": r"C:\Windows\notepad.exe"
}

# Email config (optional) — fill if you want send_mail to work
EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587,
    "email": "your.email@example.com",
    "password": "your-email-password-or-app-password"
}
# -----------------------------------

engine = pyttsx3.init()
engine.setProperty('rate', VOICE_RATE)
voices = engine.getProperty('voices')
# choose a voice if you like (0 or 1 on many systems)
if voices:
    engine.setProperty('voice', voices[0].id)


def speak(text: str):
    """Speak out loud and print."""
    print("Jarvis:", text)
    engine.say(text)
    engine.runAndWait()


def wish_me():
    hour = datetime.datetime.now().hour
    if 5 <= hour < 12:
        greet = "Good morning"
    elif 12 <= hour < 17:
        greet = "Good afternoon"
    elif 17 <= hour < 22:
        greet = "Good evening"
    else:
        greet = "Hello"
    speak(f"{greet}. I am {ASSISTANT_NAME}. How can I help you?")


def take_command(timeout=6, phrase_time_limit=8):
    """Listen from microphone and return recognized text. Returns None on failure."""
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.adjust_for_ambient_noise(source, duration=0.6)
        try:
            audio = r.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
            print("Recognizing...")
            query = r.recognize_google(audio, language='en-IN')  # use en-IN (India) accent default
            query = query.lower()
            print("You:", query)
            return query
        except sr.WaitTimeoutError:
            print("Listening timed out.")
            return None
        except sr.UnknownValueError:
            print("Could not understand audio.")
            return None
        except sr.RequestError as e:
            print("Could not request results; check your internet connection.", e)
            return None


def send_email(to_addr, subject, body):
    """Send email using EMAIL_CONFIG — only use with app password or secure settings."""
    try:
        server = smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port'])
        server.ehlo()
        server.starttls()
        server.login(EMAIL_CONFIG['email'], EMAIL_CONFIG['password'])
        message = f"Subject: {subject}\n\n{body}"
        server.sendmail(EMAIL_CONFIG['email'], to_addr, message)
        server.quit()
        speak("Email has been sent.")
    except Exception as e:
        speak("I was unable to send the email.")
        print("Email error:", e)


def open_application(name):
    path = APPS.get(name)
    if not path:
        speak(f"I don't have the path for {name} configured.")
        return
    try:
        os.startfile(path)  # windows convenience
        speak(f"Opening {name}")
    except Exception as e:
        speak(f"Failed to open {name}.")
        print("Open app error:", e)


def handle_query(query):
    # Basic guard
    if not query:
        speak("I didn't catch that. Please say that again.")
        return

    # Remove wake word optionally
    if ASSISTANT_NAME and query.startswith(ASSISTANT_NAME):
        query = query.replace(ASSISTANT_NAME, '', 1).strip()

    # Commands: wikipedia
    if 'wikipedia' in query:
        speak("Searching Wikipedia...")
        try:
            topic = query.replace('wikipedia', '').strip()
            result = wikipedia.summary(topic, sentences=2)
            speak("According to Wikipedia")
            speak(result)
        except Exception as e:
            speak("Sorry, I couldn't fetch Wikipedia summary.")
            print("Wiki error:", e)
        return

    # Play on YouTube
    if 'play' in query and 'youtube' not in query:
        # example: "play shape of you"
        song = query.replace('play', '').strip()
        speak(f"Playing {song} on YouTube")
        try:
            pywhatkit.playonyt(song)
        except Exception as e:
            speak("Couldn't play the song.")
            print("pywhatkit error:", e)
        return

    # Open website
    if 'open' in query:
        if 'youtube' in query:
            webbrowser.open('https://www.youtube.com')
            speak("Opening YouTube")
            return
        elif 'google' in query:
            webbrowser.open('https://www.google.com')
            speak("Opening Google")
            return
        else:
            # try opening a site like 'open stack overflow'
            words = query.split()
            for w in words:
                if '.' in w or 'http' in w:
                    url = w if 'http' in w else f'https://{w}'
                    webbrowser.open(url)
                    speak(f"Opening {url}")
                    return
            speak("Which site should I open?")
            return

    # Time
    if 'time' in query:
        now = datetime.datetime.now().strftime("%I:%M %p")
        speak(f"The time is {now}")
        return

    # Take note
    if 'note' in query or 'remember' in query:
        speak("What should I write down?")
        note = take_command()
        if note:
            filename = "jarvis_notes.txt"
            with open(filename, 'a', encoding='utf-8') as f:
                f.write(f"{datetime.datetime.now().isoformat()} - {note}\n")
            speak("I've made a note of that.")
        else:
            speak("No note recorded.")
        return

    # Open application
    if 'open application' in query or 'open app' in query:
        # "open application vscode"
        parts = query.split()
        for app in APPS.keys():
            if app in query:
                open_application(app)
                return
        speak("Which application should I open? I can open: " + ", ".join(APPS.keys()))
        return

    # Send email
    if 'send email' in query or 'email' in query:
        speak("To whom should I send the email? Please give the recipient email address.")
        to_addr = take_command()
        if not to_addr:
            speak("Email canceled.")
            return
        speak("What is the subject?")
        subject = take_command() or "No subject"
        speak("What should I say in the email?")
        body = take_command() or ""
        # if to_addr recognized as words, user must type email instead
        # try sending
        send_email(to_addr.replace(' ', ''), subject, body)
        return

    # Optional: GPT-based answer (uncomment and configure openai)
    if query.startswith('ask') or query.startswith('explain') or query.startswith('what is') or query.startswith('how'):
        # Use built-in simple fallback first
        # If you want to use OpenAI, uncomment below (and install openai and set API key)
        """
        if 'openai' in globals():
            # Example minimal usage
            question = query
            try:
                openai.api_key = _os.getenv("OPENAI_API_KEY")
                completion = openai.ChatCompletion.create(
                    model="gpt-4o-mini",  # or whichever model you have access to
                    messages=[{"role": "user", "content": question}],
                    max_tokens=300
                )
                resp = completion['choices'][0]['message']['content'].strip()
                speak(resp)
                return
            except Exception as e:
                print("OpenAI error:", e)
                # fallthrough to simple reply
        """
        # Simple fallback: do a web search
        speak("I can search the web for that. Opening browser with search results.")
        webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
        return

    # Fallback
    speak("I am not sure how to help with that yet. I'll search the web for you.")
    webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")


def main():
    wish_me()
    while True:
        print("\nSay a command (or 'exit'/'quit' to stop)...")
        query = take_command()
        if not query:
            continue
        if 'exit' in query or 'quit' in query or 'stop' in query or 'goodbye' in query:
            speak("Goodbye. Have a nice day!")
            break
        handle_query(query)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nExiting...")
        sys.exit(0)
