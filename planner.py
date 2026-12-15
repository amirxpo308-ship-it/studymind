
from datetime import datetime
import jdatetime




def convert_date(date_text):
    parts = date_text.replace("/", "-").split("-")

    if len(parts) != 3:
        raise ValueError("Invalid date")

    parts = [int(part) for part in parts]

    # Detect year position
    if parts[0] > 1000:
        year, month, day = parts
    else:
        day, month, year = parts

    if year >= 1700:
        return datetime(year, month, day).date()

    jalali_date = jdatetime.date(year, month, day)
    return jalali_date.togregorian()

def get_subjects():
    subjects = []

    print("\n===== Study Planner =====")
    print("Enter your study subjects.")

    count = int(input("How many subjects do you have? "))

    for i in range(count):
        print(f"\nSubject {i + 1}")

      
name = input("Subject name: ")

while True:
    exam_date = input(
        "Exam date (YYYY-MM-DD): "
    )

    try:
        exam = convert_date(exam_date)
        today = jdatetime.date.today().togregorian()

        if exam < today:
            print("This date is in the past! Try again.")
            continue

        break

    except ValueError:
        print("Invalid date! Please try again.")

        print("Your mastery level:")

        print("1. Weak")
        print("2. Medium")
        print("3. Strong")

        level = int(input("Choose (1-3): "))

        subjects.append({
            "name": name,
            "level": level,
            "exam_date": exam_date
        })

    return subjects


def calculate_priority(subjects):
    today = datetime.today().date()
    print("Today's date:", today)

    for subject in subjects:
        exam = convert_date(subject["exam_date"])

        days_left = (exam - today).days

        subject["days_left"] = days_left

        urgency = max(0, 10 - days_left)
        mastery_priority = 4 - subject["level"]

        subject["priority"] = (
            mastery_priority + urgency
        )

    subjects.sort(
        key=lambda subject: subject["priority"],
        reverse=True
    )

    return subjects


my_subjects = get_subjects()
my_subjects = calculate_priority(my_subjects)

print("\n===== Your Study Priorities =====")

for subject in my_subjects:
    print(
        subject["name"],
        "- Days left:", subject["days_left"],
        "- Priority:", subject["priority"]
    )
