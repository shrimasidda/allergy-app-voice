"""
Smart Allergy Detection App
===========================

Features:
- Voice input to identify the user (multiple user profiles)
- Voice input to specify food name
- OCR label scanning
- Allergy check and safe/not-safe output
- Single Python file, easy to run with Streamlit
"""

import streamlit as st
import json
import csv
from pathlib import Path
import easyocr
import numpy as np
from PIL import Image
import speech_recognition as sr

# ---------- Database ----------
DB_CSV = "ingredients_db.csv"
USER_JSON = "user_profiles.json"

# Sample foods
SAMPLE_DB = [
    {"food": "Peanut Butter Sandwich", "ingredients": "peanut, wheat flour, salt, sugar, vegetable oil"},
    {"food": "Caesar Salad", "ingredients": "lettuce, parmesan, anchovy, egg, olive oil, lemon"},
    {"food": "Strawberry Yogurt", "ingredients": "milk, strawberry, sugar, pectin"},
    {"food": "Paneer Butter Masala", "ingredients": "milk, paneer, tomato, butter, cashew"},
    {"food": "Sushi (California Roll)", "ingredients": "rice, avocado, crab (surimi), seaweed, sesame"},
]

reader = easyocr.Reader(['en'])

# ---------- Helper Functions ----------
def ensure_db():
    if not Path(DB_CSV).exists():
        with open(DB_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=["food", "ingredients"])
            writer.writeheader()
            for row in SAMPLE_DB:
                writer.writerow(row)

def load_db():
    ensure_db()
    with open(DB_CSV, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

def ensure_users():
    if not Path(USER_JSON).exists():
        # Default 2 sample users
        default_users = {
            "Shrima": {"allergies": ["peanut", "milk"]},
            "John": {"allergies": ["egg", "fish"]}
        }
        with open(USER_JSON, "w", encoding="utf-8") as f:
            json.dump(default_users, f, indent=2)

def load_users():
    ensure_users()
    with open(USER_JSON, encoding="utf-8") as f:
        return json.load(f)

def save_users(users):
    with open(USER_JSON, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)

def normalize(s):
    return s.strip().lower()

def parse_ingredients(text):
    return {normalize(x) for x in text.replace(';', ',').split(',') if x.strip()}

def check_allergy(profile, ingredients_text):
    user_allergies = {normalize(a) for a in profile.get("allergies", [])}
    food_ings = parse_ingredients(ingredients_text)
    direct = user_allergies.intersection(food_ings)
    partial = set()
    for ua in user_allergies:
        for fi in food_ings:
            if ua in fi and ua != fi:
                partial.add(fi)
    severity = "High" if direct else "Medium" if partial else "Low"
    safe = "❌ Not Safe" if direct else "⚠️ Caution" if partial else "✅ Safe"
    return {
        "ingredients": sorted(food_ings),
        "direct": sorted(direct),
        "partial": sorted(partial),
        "severity": severity,
        "safe": safe
    }

def extract_text_from_image(image: Image.Image):
    img = np.array(image.convert("RGB"))
    results = reader.readtext(img, detail=0)
    return ", ".join(results)

def recognize_voice(prompt_text="Speak now"):
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.info(prompt_text)
        audio = recognizer.listen(source)
    try:
        text = recognizer.recognize_google(audio)
        return text.lower()
    except:
        return None

# ---------- Streamlit UI ----------
st.set_page_config(page_title="Smart Allergy Detection", page_icon="🥗", layout="centered")
st.title("🥗 Smart Allergy Detection App")

menu = st.sidebar.radio("Menu", ["Home", "Scan Label", "Add Food", "Manage Allergies", "Voice Checker"])
users = load_users()
db = load_db()

if menu == "Home":
    st.subheader("Welcome!")
    st.write("Check your food safely using voice or OCR scanning.")
    st.write("Steps:")
    st.write("1️⃣ Select your profile using voice input.")
    st.write("2️⃣ Say the food name or scan a food label.")
    st.write("3️⃣ Check ingredients vs your allergies.")

elif menu == "Scan Label":
    st.subheader("📷 Scan Food Label")
    uploaded_image = st.camera_input("Take a photo") or st.file_uploader("Or upload an image", type=["jpg", "jpeg", "png"])
    if uploaded_image:
        image = Image.open(uploaded_image)
        st.image(image, caption="Uploaded Image", use_container_width=True)
        with st.spinner("Extracting ingredients..."):
            text = extract_text_from_image(image)
        st.text_area("Detected Ingredients:", text, height=150)
        if st.button("Check Allergies from Label"):
            st.write("Select User Profile:")
            user_name = st.selectbox("User", list(users.keys()))
            profile = users[user_name]
            res = check_allergy(profile, text)
            st.write(f"**User Allergies:** {', '.join(profile['allergies'])}")
            st.write(f"**Direct Matches:** {', '.join(res['direct']) or 'None'}")
            st.write(f"**Partial Matches:** {', '.join(res['partial']) or 'None'}")
            st.warning(f"**Severity:** {res['severity']}")
            st.success(f"**Safe Status:** {res['safe']}")

elif menu == "Add Food":
    st.subheader("Add New Food")
    name = st.text_input("Food Name")
    ingredients = st.text_area("Ingredients (comma-separated)")
    if st.button("Add Food"):
        if name and ingredients:
            with open(DB_CSV, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["food", "ingredients"])
                writer.writerow({"food": name, "ingredients": ingredients})
            st.success(f"{name} added!")
        else:
            st.error("Enter both food name and ingredients.")

elif menu == "Manage Allergies":
    st.subheader("Manage User Profiles & Allergies")
    user_name = st.selectbox("Select User", list(users.keys()))
    profile = users[user_name]
    st.write("### Current Allergies:", ", ".join(profile.get("allergies", [])) or "None")
    new_allergy = st.text_input("Add Allergy")
    if st.button("Add Allergy"):
        if new_allergy:
            profile["allergies"].append(normalize(new_allergy))
            profile["allergies"] = sorted(list(set(profile["allergies"])))
            users[user_name] = profile
            save_users(users)
            st.success(f"Added {new_allergy}!")
    remove = st.selectbox("Remove Allergy", ["None"] + profile.get("allergies", []))
    if st.button("Remove Allergy") and remove != "None":
        profile["allergies"] = [a for a in profile["allergies"] if a != remove]
        users[user_name] = profile
        save_users(users)
        st.warning(f"Removed {remove}!")

elif menu == "Voice Checker":
    st.subheader("🎤 Voice-Based Food Check")
    # Step 1: Recognize User
    if st.button("Speak User Name"):
        user_name = recognize_voice("Say your name")
        if not user_name or user_name not in users:
            st.error("User not recognized. Try again.")
        else:
            profile = users[user_name]
            st.success(f"Hello, {user_name}!")
            # Step 2: Recognize Food Name
            food_name = recognize_voice("Say the food name")
            if not food_name:
                st.error("Could not recognize food name. Try again.")
            else:
                st.success(f"You said: {food_name}")
                # Search in DB
                found = None
                for item in db:
                    if normalize(item["food"]) == food_name:
                        found = item
                        break
                if not found:
                    st.warning("Food not found in database.")
                else:
                    ingredients_text = found["ingredients"]
                    res = check_allergy(profile, ingredients_text)
                    st.write(f"**Ingredients:** {ingredients_text}")
                    st.write(f"**User Allergies:** {', '.join(profile['allergies'])}")
                    st.write(f"**Direct Matches:** {', '.join(res['direct']) or 'None'}")
                    st.write(f"**Partial Matches:** {', '.join(res['partial']) or 'None'}")
                    st.warning(f"**Severity:** {res['severity']}")
                    st.success(f"**Safe Status:** {res['safe']}")
