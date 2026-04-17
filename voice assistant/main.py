import os
import subprocess
import screen_brightness_control as sbc
import pyautogui
import threading
import time
import re
import json
import webbrowser
import pywhatkit
import datetime
import pyttsx3
import speech_recognition as sr
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume


# -------------------- INIT --------------------
try:
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    volume = cast(interface, POINTER(IAudioEndpointVolume))
    
except Exception as e:
    print("Volume control error:", e)
    volume = None

recognizer = sr.Recognizer()
recognizer.dynamic_energy_threshold = True
recognizer.energy_threshold = 250
recognizer.pause_threshold = 0.8
recognizer.non_speaking_duration = 0.5

LISTEN_TIMEOUT_SECONDS = 5
PHRASE_TIME_LIMIT_SECONDS = 6
# -------------------- APP DATABASE --------------------
apps = {
    "whatsapp": {
        "paths": [
            "C:\\Users\\alina\\AppData\\Local\\WhatsApp\\WhatsApp.exe"
        ]
    },
    "copilot": {
        "paths": [
            "C:\\Users\\alina\\AppData\\Local\\Microsoft\\WindowsApps\\Microsoft.Copilot.exe"
        ]
    }
}
# -------------------- MEMORY --------------------
MEMORY_FILE = "memory.json"

def load_memory():
    try:
        with open(MEMORY_FILE, "r") as f:
            return json.load(f)
    except:
        return {"notes": [], "reminders": []}

def save_memory():
    with open(MEMORY_FILE, "w") as f:
        json.dump(memory, f, indent=4)

memory = load_memory()
# -------------------- SPEAK --------------------
def speak(text):
    print("Assistant:", text)
    try:
        engine = pyttsx3.init("sapi5")
        voices = engine.getProperty("voices")
        if voices:
            engine.setProperty("voice", voices[0].id)
        engine.setProperty("rate", 180)
        engine.say(text)
        engine.runAndWait()
        engine.stop()
    except Exception as error:
        print(f"TTS error: {error}")


# -------------------- LISTEN --------------------
def calibrate_microphone():
    try:
        with sr.Microphone() as source:
            print("Calibrating microphone... Please stay quiet for a moment.")
            recognizer.adjust_for_ambient_noise(source, duration=2)
            print(f"Calibration complete. Energy threshold: {recognizer.energy_threshold:.0f}")
    except OSError as error:
        print(f"Microphone calibration error: {error}")


def listen():
    try:
        with sr.Microphone() as source:
            print("Listening...")
            audio = recognizer.listen(
                source,
                timeout=LISTEN_TIMEOUT_SECONDS,
                phrase_time_limit=PHRASE_TIME_LIMIT_SECONDS,
            )

        command = recognizer.recognize_google(audio, language="en-US")
        command = command.lower().strip()

        print("You said:", command)
        return command

    except sr.WaitTimeoutError:
        print("No speech detected.")
    except sr.UnknownValueError:
        print("Could not understand audio.")
    except sr.RequestError as error:
        print(f"Speech service error: {error}")
    except OSError as error:
        print(f"Microphone error: {error}")

    return ""

# -------------------- APP CONTROL FUNCTION --------------------
def open_application(app_name):
    app_name = app_name.lower()

    # 1. Try direct Windows command
    try:
        os.system(f"start {app_name}")
        speak(f"Opening {app_name}")
        return True
    except:
        pass

    # 2. Try subprocess
    try:
        subprocess.Popen(app_name)
        speak(f"Opening {app_name}")
        return True
    except:
        pass

    # 3. Try manual paths
    for key in apps:
        if key in app_name:
            for path in apps[key]["paths"]:
                if os.path.exists(path):
                    os.startfile(path)
                    speak(f"Opening {key}")
                    return True

    return False
 # -------------------- REMINDER FUNCTIONS --------------------
def parse_time(text):
    hours = minutes = seconds = 0

    h = re.search(r"(\d+)\s*hour", text)
    m = re.search(r"(\d+)\s*min", text)
    s = re.search(r"(\d+)\s*sec", text)

    if h:
        hours = int(h.group(1))
    if m:
        minutes = int(m.group(1))
    if s:
        seconds = int(s.group(1))

    return hours*3600 + minutes*60 + seconds

def reminder_task(task, delay):
    time.sleep(delay)
    speak(f"Reminder: {task}")

def set_reminder():
    speak("What should I remind you?")
    task = listen()

    speak("In how much time?")
    time_text = listen()

    delay = parse_time(time_text)

    if delay == 0:
        speak("Invalid time format")
        return

    memory["reminders"].append({
        "task": task,
        "time": time_text
    })
    save_memory()

    threading.Thread(target=reminder_task, args=(task, delay)).start()

    speak(f"Reminder set for {task}")

def show_reminders():
    if not memory["reminders"]:
        speak("No reminders set")
        return

    for r in memory["reminders"]:
        speak(f"{r['task']} in {r['time']}")
# -------------------- COMMAND HANDLER --------------------

def handle_command(command):
    print("DEBUG:", command)

    # ---------------- GREETING ----------------
    if any(word in command for word in ["hello", "hey", "hi"]):
        speak("Hello! How can I assist you today?")

    

    # ---------------- TIME / DATE ----------------
    elif "time" in command:
        current_time = datetime.datetime.now().strftime("%H:%M")
        speak(f"The time is {current_time}")

    elif "date" in command:
        current_date = datetime.datetime.now().strftime("%B %d, %Y")
        speak(f"Today's date is {current_date}")

    # ---------------- IDENTITY ----------------
    elif "what are you " in command:
        speak("I am your smart Python assistant.")

    
    # SCREENSHOT
    elif "screenshot" in command:
        filename = f"screenshot_{int(time.time())}.png"
        pyautogui.screenshot().save(filename)
        speak("Screenshot taken")

   # BRIGHTNESS

    elif any(x in command for x in ["brightness up", "increase brightness", "brightness increase"]):
     current = sbc.get_brightness()[0]
     sbc.set_brightness(min(100, current + 10))
     speak("Increasing brightness")

    elif any(x in command for x in ["brightness down", "decrease brightness", "brightness decrease"]):
     current = sbc.get_brightness()[0]
     sbc.set_brightness(max(0, current - 10))
     speak("Decreasing brightness")

    # ---------------- GOOGLE SMART SEARCH ----------------
    elif "search" in command:
        query = command.replace("search", "").strip()

        if not query:
            speak("What should I search?")
            query = listen()

        if query:
            speak(f"Searching Google for {query}")
            webbrowser.open(f"https://www.google.com/search?q={query}")

    # ---------------- YOUTUBE SMART ----------------
    elif "youtube" in command or "play" in command:

        video = (
            command.replace("play", "")
            .replace("on youtube", "")
            .replace("youtube", "")
            .strip()
        )

        if not video:
            speak("Opening YouTube")
            webbrowser.open("https://www.youtube.com")
            return True

        if len(video.split()) <= 3:
            speak(f"Showing results for {video} on YouTube")
            webbrowser.open(
                f"https://www.youtube.com/results?search_query={video}"
            )
        else:
            speak(f"Playing {video} on YouTube")
            pywhatkit.playonyt(video)

    # ---------------- OPEN WEBSITES ----------------
       # ---------------- OPEN APPS / WEBSITES ----------------
    elif "open" in command:
      app_name = command.replace("open", "").strip()

      if "google" in app_name:
        webbrowser.open("https://www.google.com")
        speak("Opening Google")

      elif "youtube" in app_name:
        webbrowser.open("https://www.youtube.com")
        speak("Opening YouTube")

      elif "gmail" in app_name:
        webbrowser.open("https://mail.google.com")
        speak("Opening Gmail")

      else:
        if not open_application(app_name):
            speak("I could not find that application") 

    
 # ---------------- MEMORY ----------------
    elif "remember" in command:
        speak("What should I remember?")
        data = listen()
        if data:
            memory["notes"].append(data)
            save_memory()
            speak("Saved in memory")

    elif "show memory" in command:
        if not memory["notes"]:
            speak("I don't remember anything")
        else:
            for note in memory["notes"]:
                speak(note)

    # ---------------- REMINDER ----------------
    elif "remind me" in command:
        set_reminder()

    elif "show reminders" in command:
        show_reminders()

            
    # ---------------- EXIT ----------------
    elif any(word in command for word in ["exit", "quit", "stop"]):
        speak("Goodbye.")
        return False

    # ---------------- FALLBACK ----------------
    else:
        speak("Let me try searching that for you")
        webbrowser.open(f"https://www.google.com/search?q={command}")

    return True


# -------------------- MAIN LOOP --------------------
calibrate_microphone()
speak("Hello, I am your voice assistant. How can I help you?")

try:
    while True:
        command = listen()

        if not command:
            continue

        if not handle_command(command):
            break

except KeyboardInterrupt:
    speak("Goodbye.")