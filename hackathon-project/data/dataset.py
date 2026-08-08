"""
dataset.py
----------
Generates a synthetic but realistic labeled dataset of civic complaints.

Each example is a tuple: (complaint_text, category, priority)

Why synthetic data?
    For a hackathon we need a defensible, reproducible dataset that ships with
    the repo and trains in seconds. We build sentences by combining:
        category phrase  +  location  +  priority modifier  +  filler
    so that BOTH the category label and the priority label are grounded in the
    words that appear in the text. This makes the trained model explainable:
    it learns real keyword -> label associations, not random noise.

The same generator is imported by train_model.py.
"""

import random

# ---------------------------------------------------------------------------
# 1. Category phrases  (the "what is broken")
# ---------------------------------------------------------------------------
CATEGORY_PHRASES = {
    "Road": [
        "there is a large pothole on the road",
        "the road surface is badly damaged and cracked",
        "a section of the road has caved in",
        "the speed breaker is broken and dangerous",
        "the road has deep cracks after the rain",
        "an open manhole is left uncovered on the road",
        "the main road is full of potholes",
        "the newly built road already has broken patches",
    ],
    "Water": [
        "there is a water pipe leaking",
        "we have had no water supply for days",
        "a water main has burst",
        "the tap water is dirty and contaminated",
        "water pressure in our area is extremely low",
        "clean drinking water is not reaching our homes",
        "a large water leak is wasting water near the road",
        "the water tank overflow keeps running all day",
    ],
    "Waste": [
        "the garbage has not been collected",
        "the garbage bin is overflowing",
        "a huge pile of trash is lying on the street",
        "people are illegally dumping waste here",
        "the garbage is spreading a terrible smell",
        "a dead animal is rotting on the roadside",
        "rubbish is scattered all around the market",
        "the waste container has not been emptied for a week",
    ],
    "Electricity": [
        "the streetlight is not working",
        "we have had a power outage",
        "an electric wire is hanging dangerously low",
        "the transformer is sparking",
        "the electricity pole is leaning and about to fall",
        "there is constant voltage fluctuation damaging appliances",
        "the street has no lighting at night",
        "a live wire has fallen on the ground",
    ],
    "Drainage": [
        "the drain is completely blocked",
        "sewage is overflowing onto the street",
        "the gutter is clogged and overflowing",
        "an open sewer manhole is a hazard",
        "dirty drain water is entering our homes",
        "the sewage line is broken and leaking",
        "the drainage system is backing up",
        "foul sewage water is standing in the street",
    ],
    "Safety": [
        "this public area feels very unsafe",
        "the park railing is broken and dangerous",
        "an abandoned building is being misused",
        "there is no lighting making the street unsafe",
        "stray dogs are attacking people here",
        "the footbridge structure looks unsafe",
        "an unfenced construction pit is a danger",
        "the pedestrian crossing has no safety signals",
    ],
    "Other": [
        "the public park bench is broken",
        "the public toilet is extremely dirty",
        "loud noise pollution continues late at night",
        "a large tree has fallen and is blocking the path",
        "the bus stop shelter is damaged",
        "graffiti has been sprayed all over the wall",
        "the community playground equipment is broken",
        "the public notice board is falling apart",
    ],
}

# ---------------------------------------------------------------------------
# 2. Locations  (adds realism, no effect on label)
# ---------------------------------------------------------------------------
LOCATIONS = [
    "near the main road", "in Gulshan block 5", "at North Nazimabad",
    "near the government school", "in Saddar market", "close to the hospital",
    "in our street", "at the bus stop", "near the children's park",
    "outside the community center", "in sector F", "near the mosque",
    "behind the shopping plaza", "on University Road", "in our neighbourhood",
]

# ---------------------------------------------------------------------------
# 3. Priority modifiers  (the "how urgent")
#    Each modifier list is tagged with the priority it implies.
# ---------------------------------------------------------------------------
PRIORITY_MODIFIERS = {
    "Critical": [
        "this is an emergency and someone could get seriously hurt",
        "it is extremely dangerous and life threatening",
        "children were almost injured, please respond urgently",
        "there is a risk of a fatal accident right now",
        "the situation is critical and needs immediate action",
        "people could be electrocuted, this is urgent",
    ],
    "High": [
        "it is causing major traffic problems for everyone",
        "the problem is spreading fast and affecting many families",
        "it has been getting worse for several days now",
        "this is a serious hazard that needs quick attention",
        "many residents are affected and it is a big risk",
    ],
    "Medium": [
        "please look into it soon",
        "it is causing inconvenience to the residents",
        "kindly arrange for it to be fixed",
        "this has been a problem for a while",
        "we request the concerned department to check it",
    ],
    "Low": [
        "it is a minor issue but should be fixed when possible",
        "there is no rush but please note it",
        "it is a small cosmetic problem",
        "please fix it whenever convenient",
        "this is a low priority matter",
    ],
}


def generate_dataset(samples_per_combo: int = 3, seed: int = 42):
    """
    Build the full list of (text, category, priority) examples.

    For every (category, priority) pair we create `samples_per_combo`
    randomised sentences, giving a balanced dataset across both labels.
    """
    random.seed(seed)
    rows = []

    for category, phrases in CATEGORY_PHRASES.items():
        for priority, modifiers in PRIORITY_MODIFIERS.items():
            for _ in range(samples_per_combo):
                phrase = random.choice(phrases)
                location = random.choice(LOCATIONS)
                modifier = random.choice(modifiers)

                # A few sentence templates for natural variation.
                template = random.choice([
                    f"{phrase} {location}. {modifier}.",
                    f"Please help, {phrase} {location} and {modifier}.",
                    f"{phrase.capitalize()} {location}; {modifier}.",
                    f"Reporting that {phrase} {location}. {modifier}.",
                ])
                rows.append((template, category, priority))

    random.shuffle(rows)
    return rows


if __name__ == "__main__":
    data = generate_dataset()
    print(f"Generated {len(data)} labeled complaints\n")
    for text, cat, pri in data[:5]:
        print(f"[{cat:12} | {pri:8}]  {text}")
