"""
seed_data.py
------------
Populate the database with a handful of realistic complaints so the admin
dashboard looks alive during the demo. Safe to run multiple times (uses the
same pipeline as a real submission, so every entry gets a genuine AI result).

    python seed_data.py
"""

from src.complaint_manager import ComplaintManager

SAMPLES = [
    ("A live electric wire has fallen on the road near the school, this is an emergency and children could be electrocuted!", "University Road", "Ahmed"),
    ("There is a large water leak near the main road and traffic is becoming difficult.", "Main Road, Block 5", "Sana"),
    ("The garbage bin at the market has been overflowing for a week and smells terrible.", "Saddar Market", "Bilal"),
    ("The streetlight in our street is not working, it is a minor issue but please fix when possible.", "Gulshan Block 5", "Fatima"),
    ("Sewage is overflowing onto the street and dirty water is entering homes, urgent action needed.", "North Nazimabad", "Imran"),
    ("There is a small pothole on the road, no rush but please note it.", "Sector F", "Zara"),
    ("The transformer near the park is sparking dangerously, this is critical.", "Children's Park", "Usman"),
    ("Stray dogs are attacking people near the bus stop, it feels very unsafe.", "Bus Stop", "Ayesha"),
    ("The drain is completely blocked and water is standing, it has been getting worse for several days.", "our neighbourhood", "Kashif"),
    ("Loud noise pollution continues late at night from the plaza, please look into it.", "Shopping Plaza", "Nadia"),
    ("A large tree has fallen and is blocking the path, causing major problems for everyone.", "University Road", "Hassan"),
    ("The tap water is dirty and contaminated, many families are affected and it is a big risk.", "Block 5", "Mariam"),
]


def main():
    manager = ComplaintManager()
    print("Seeding demo complaints...\n")
    for description, location, name in SAMPLES:
        c = manager.submit_complaint(description=description, location=location,
                                    citizen_name=name)
        print(f"  {c.id} | {c.category:11} | {c.priority:8} -> {c.assigned_department}")
    print(f"\nDone. Total complaints in DB: {manager._db.count()}")


if __name__ == "__main__":
    main()
