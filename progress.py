
import json
import os
import game
from datetime import datetime
progress_file = "progress.json"
goals_file = "goals.json"


def normalize_subject(name):
    name = name.strip().lower().replace(" ", "")

    if name in ["math", "ریاضی", "رساضی"]:
        return "ریاضی"
    if name in ["science", "sience", "علوم"]:
        return "علوم"
    if name in ["persian", "فارسی"]:
        return "فارسی"

    return name


def load_goals():
    if os.path.exists(goals_file):
        with open(goals_file, "r", encoding="utf-8") as file:
            return json.load(file)

    return {
        "ریاضی": 180,
        "فارسی": 120,
        "علوم": 150
    }


def save_goals(goals):
    with open(goals_file, "w", encoding="utf-8") as file:
        json.dump(goals, file, ensure_ascii=False, indent=4)


def set_goal():
    goals = load_goals()

    subject = normalize_subject(
        input("Which subject do you want to set a goal for? ")
    )

    goal = int(input("How many minutes is your goal? "))

    if goal <= 0:
        print("Goal must be greater than zero!")
        return

    goals[subject] = goal
    save_goals(goals)

    print("Study goal saved successfully!")


def save_progress(subject, minutes):
    subject = normalize_subject(subject)

    if os.path.exists(progress_file):
        with open(progress_file, "r", encoding="utf-8") as file:
            progress = json.load(file)
    else:
        progress = []

    progress.append({
        "subject": subject,
        "minutes": minutes,
        "date": datetime.now().strftime("%Y-%m-%d")
    })

    with open(progress_file, "w", encoding="utf-8") as file:
        json.dump(progress, file, ensure_ascii=False, indent=4)

    print("Study progress saved successfully!")
    game.add_study_points(minutes)


def show_progress():
    if not os.path.exists(progress_file):
        print("No study records found!")
        return

    with open(progress_file, "r", encoding="utf-8") as file:
        progress = json.load(file)

    total_minutes = 0
    totals = {}

    for record in progress:
        name = normalize_subject(record["subject"])
        minutes = record["minutes"]

        totals[name] = totals.get(name, 0) + minutes
        total_minutes += minutes

    if not totals:
        print("No study records found!")
        return

    print("\n===== Study Report =====")

    for name, minutes in totals.items():
        print(name, ":", minutes, "minutes")

    print("Total study time:", total_minutes, "minutes")

    best_subject = max(totals, key=totals.get)

    print("Most Studied Subject:", best_subject)
    print("Study Time:", totals[best_subject], "minutes")

    subjects = list(totals.keys())
    times = list(totals.values())

    print("\n===== Study Goals =====")

    goals = load_goals()

    for name, minutes in totals.items():
        goal = goals.get(name, 180)
        percentage = (minutes / goal) * 100

        display_percentage = min(percentage, 100)
        extra_minutes = max(0, minutes - goal)

        print(name, "Progress:", round(display_percentage, 1), "%")

        if extra_minutes > 0:
            print("Extra study:", extra_minutes, "minutes")

        if percentage >= 100:
            print("Status: Goal completed!")
        elif percentage >= 50:
            print("Status: Good progress!")
        else:
            print("Status: Needs more study!")

    import matplotlib.pyplot as plt

    fig, (ax_chart, ax_table) = plt.subplots(
        2, 1,
        figsize=(9, 7),
        gridspec_kw={"height_ratios": [3, 1]}
    )

    ax_chart.bar(subjects, times)
    ax_chart.set_title("StudyMind Study Progress")
    ax_chart.set_ylabel("Minutes")

    ax_table.axis("off")

    table_data = [
        [name, minutes]
        for name, minutes in totals.items()
    ]

    ax_table.table(
        cellText=table_data,
        colLabels=["Subject", "Minutes"],
        loc="center",
        cellLoc="center"
    )

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":

    print("===== StudyMind Progress =====")
    print("1. Record study time")
    print("2. Set a study goal")
    print("3. Show study report")

    choice = input("Choose an option (1-3): ")

    if choice == "1":
        subject = input("Which subject did you study? ")
        minutes = int(input("How many minutes did you study? "))

        if minutes > 0:
            save_progress(subject, minutes)
            show_progress()
        else:
            print("Minutes must be greater than zero!")

    elif choice == "2":
        set_goal()

    elif choice == "3":
        show_progress()

    else:
        print("Invalid choice!")