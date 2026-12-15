
import json
import os

profile_file = "profile.json"

messages = {
    "فارسی": {
        "welcome": "سلام! خوش برگشتی. آماده‌ای درس بخونیم؟",
        "mood": "امروز حالت چطوره؟ ",
        "good": "چه عالی! امروز قراره کلی پیشرفت کنیم!",
        "tired": "اشکالی نداره، آروم شروع می‌کنیم.",
        "sad": "من کنارتم، بیا با یک قدم کوچیک شروع کنیم.",
        "other": "ممنون که حالم رو گفتی! بریم امروز رو بسازیم."
    },
    "English": {
        "welcome": "Hello! Welcome back. Ready to study?",
        "mood": "How are you feeling today? ",
        "good": "Great! Let's make progress today!",
        "tired": "No problem. We can start slowly.",
        "sad": "I'm here for you. Let's take one small step.",
        "other": "Thanks for sharing! Let's make today great."
    },
    "العربية": {
        "welcome": "مرحباً! أهلاً بعودتك. هل أنت مستعد للدراسة؟",
        "mood": "كيف تشعر اليوم؟ ",
        "good": "رائع! لنحقق تقدماً اليوم!",
        "tired": "لا بأس، يمكننا أن نبدأ بهدوء.",
        "sad": "أنا هنا معك. لنبدأ بخطوة صغيرة.",
        "other": "شكراً لمشاركة شعورك! لنبدأ يومنا."
    },
    "Français": {
        "welcome": "Bonjour ! Ravi de vous revoir. Prêt à étudier ?",
        "mood": "Comment vous sentez-vous aujourd'hui ? ",
        "good": "Super ! Faisons des progrès aujourd'hui !",
        "tired": "Pas de problème. Commençons doucement.",
        "sad": "Je suis là. Commençons par une petite étape.",
        "other": "Merci de partager ! Faisons de notre mieux."
    },
    "Deutsch": {
        "welcome": "Hallo! Schön, dass du zurück bist. Lernbereit?",
        "mood": "Wie fühlst du dich heute? ",
        "good": "Toll! Lass uns heute Fortschritte machen!",
        "tired": "Kein Problem. Wir fangen langsam an.",
        "sad": "Ich bin für dich da. Wir machen einen kleinen Schritt.",
        "other": "Danke fürs Teilen! Lass uns anfangen."
    },
    "Español": {
        "welcome": "¡Hola! Qué bueno verte de nuevo. ¿Listo para estudiar?",
        "mood": "¿Cómo te sientes hoy? ",
        "good": "¡Genial! ¡Hoy vamos a progresar!",
        "tired": "No pasa nada. Podemos empezar despacio.",
        "sad": "Estoy aquí contigo. Empecemos con un pequeño paso.",
        "other": "¡Gracias por compartirlo! Vamos a empezar."
    }
}

# Check if a profile already exists
if os.path.exists(profile_file):

    with open(profile_file, "r", encoding="utf-8") as file:
        profile = json.load(file)

    print("===== StudyMind =====")
  
    print("Welcome back,", profile["name"], "!")

    friend_name = profile.get("friend_name", "StudyMind")

    language = profile["language"]
    msg = messages.get(language, messages["فارسی"])

    print(friend_name, ":", msg["welcome"])

    answer = input(friend_name + ": " + msg["mood"])
    if language == "فارسی":
        if "خوب" in answer:
            response = msg["good"]
        elif "خسته" in answer:
            response = msg["tired"]
        elif "متوسط" in answer or "بد نیستم" in answer:
            response = "خوبه! پس با انرژی متعادل شروع می‌کنیم."
        elif "ناراحت" in answer:
            response = msg["sad"]
        else:
            response = msg["other"]
    else:
        response = msg["other"]

    print(friend_name + ": " + response)
    print("Language:", profile["language"])
    print("Education:", profile["education"])

   
else: 

    languages = {
        "1": "فارسی",
        "2": "English",
        "3": "العربية",
        "4": "Français",
        "5": "Deutsch",
        "6": "Español"
    }

    print("===== StudyMind =====")
    print("Choose your language:")

    for number, language in languages.items():
        print(number + ". " + language)

    choice = input("Enter number: ")

    if choice in languages:

        language = languages[choice]

        name = input("Enter your name: ")
        friend_name = input("Enter your AI friend's name: ")
        print("Your study friend is", friend_name)
        print("\nChoose your education level:")
        levels = [
            "Elementary School",
            "Middle School",
            "High School",
            "University",
            "Self-learning"
        ]

        for i, level in enumerate(levels, 1):
            print(f"{i}. {level}")

        level_choice = input("Enter number: ")

        if level_choice in ["1", "2", "3", "4", "5"]:

            education = levels[int(level_choice) - 1]

            profile = {
          "name": name,
          "friend_name": friend_name,
          "language": language,
          "education": education
}

            with open(profile_file, "w", encoding="utf-8") as file:
                json.dump(profile, file, ensure_ascii=False, indent=4)

            print("\nProfile saved successfully!")
            print("Welcome to StudyMind,", name)

        else:
            print("Invalid education choice!")

    else:
        print("Invalid language choice!")
