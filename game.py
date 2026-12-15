
import json
import os

game_file = "game_data.json"


def load_game():
    if os.path.exists(game_file):
        with open(game_file, "r", encoding="utf-8") as file:
            return json.load(file)

    return {
        "xp": 0,
        "coins": 0,
        "level": 1,
        "unlocked_levels": 1,
        "rewards": []
    }


def save_game(data):
    with open(game_file, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)
def add_study_points(minutes):
    data = load_game()

    points = (minutes // 10) * 10

    data["xp"] += points
    data["coins"] += points

    data["level"] = (data["xp"] // 100) + 1
    data["unlocked_levels"] = data["level"]

    save_game(data)

    print("You earned", points, "XP!")
    print("You earned", points, "coins!")

def show_game():
    data = load_game()

    print("\n===== StudyMind Game =====")
    print("XP:", data["xp"])
    print("Coins:", data["coins"])
    print("Purchased rewards:", data["rewards"])
    print("Level:", data["level"])
    print("Unlocked game stages:", data["unlocked_levels"])

def buy_reward(reward_name, price):
    data = load_game()

    if data["coins"] >= price:
        data["coins"] -= price
        data["rewards"].append(reward_name)

        save_game(data)

        print("Purchase successful!")
        print("You bought:", reward_name)
    else:
        print("Not enough coins!")
       
if __name__ == "__main__":
    show_game()