from __future__ import annotations

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd


PRODUCT_CATALOG = [
    {
        "product_id": "PHN-1001",
        "product_name": "Titan-X Phone",
        "product_category": "Smartphones",
        "positive": {
            "Camera": [
                "captures sharp photos even at night",
                "is excellent for portraits",
                "is the biggest reason I kept the phone",
            ],
            "Display": [
                "looks bright and premium",
                "is crisp while streaming",
                "feels flagship-grade indoors and outdoors",
            ],
            "Performance": [
                "stays smooth during gaming",
                "handles multitasking without lag",
                "feels fast every single day",
            ],
            "Price": [
                "feels fair for what it offers",
                "makes the value proposition strong",
                "is competitive for this segment",
            ],
        },
        "negative": {
            "Battery": [
                "drains before the day is over",
                "barely lasts through work hours",
                "drops too quickly during camera use",
            ],
            "Charging": [
                "takes too long to charge",
                "should refill much faster",
                "is slower than competing phones",
            ],
            "Software UI": [
                "has too many preinstalled apps",
                "still feels cluttered",
                "needs cleaner update support",
            ],
            "Heating": [
                "gets warm during longer sessions",
                "runs hot while charging",
                "heats up under moderate use",
            ],
        },
        "requirements": [
            "faster charging",
            "better thermal control",
            "cleaner software updates",
            "longer battery backup",
        ],
    },
    {
        "product_id": "AUD-2201",
        "product_name": "Nexus Buds",
        "product_category": "Audio",
        "positive": {
            "Sound Quality": [
                "sounds rich and balanced",
                "is punchy without sounding muddy",
                "has impressive clarity for the price",
            ],
            "Comfort": [
                "stays comfortable for long sessions",
                "fits better than expected",
                "is light enough for all-day use",
            ],
            "Noise Cancellation": [
                "handles office noise well",
                "blocks commute distractions nicely",
                "makes travel easier",
            ],
            "Price": [
                "is excellent for budget buyers",
                "hits a sweet spot on value",
                "makes this an easy recommendation",
            ],
        },
        "negative": {
            "Connectivity": [
                "keeps disconnecting mid-call",
                "drops connection on crowded streets",
                "is less stable than it should be",
            ],
            "Battery": [
                "does not last through a full workday",
                "runs low faster than advertised",
                "needs more backup for travel",
            ],
            "Microphone": [
                "sounds weak during calls",
                "struggles in outdoor noise",
                "makes voice calls less reliable",
            ],
            "Build Quality": [
                "feels a little fragile",
                "makes the case hinge feel cheap",
                "does not inspire long-term confidence",
            ],
        },
        "requirements": [
            "more stable bluetooth",
            "longer battery backup",
            "clearer call microphone",
            "stronger charging case hinge",
        ],
    },
    {
        "product_id": "APP-3301",
        "product_name": "Orbit Home Blender",
        "product_category": "Appliances",
        "positive": {
            "Power": [
                "crushes ice without hesitation",
                "blends thick shakes very well",
                "has enough torque for daily use",
            ],
            "Build Quality": [
                "feels sturdy on the counter",
                "looks durable for the kitchen",
                "feels better built than my old unit",
            ],
            "Ease of Use": [
                "is simple to operate",
                "has intuitive controls",
                "works well for quick recipes",
            ],
            "Price": [
                "lands at a practical price point",
                "feels worth the spend",
                "is fair for the feature set",
            ],
        },
        "negative": {
            "Noise": [
                "is louder than expected",
                "sounds harsh in a small kitchen",
                "gets noisy on higher settings",
            ],
            "Motor": [
                "smells hot after repeated use",
                "feels strained with hard ingredients",
                "needs better heat tolerance",
            ],
            "Cleaning": [
                "takes too much effort to clean",
                "traps residue around the blade",
                "should be easier to rinse quickly",
            ],
            "Packaging Durability": [
                "arrived with weak internal packaging",
                "could be packed more securely",
                "needs better box protection",
            ],
        },
        "requirements": [
            "quieter operation",
            "easier blade cleaning",
            "stronger motor cooling",
            "better protective packaging",
        ],
    },
    {
        "product_id": "FSH-4401",
        "product_name": "Apex Runner Shoes",
        "product_category": "Fashion",
        "positive": {
            "Comfort": [
                "feels great on long walks",
                "keeps the foot well cushioned",
                "is one of the most comfortable pairs I own",
            ],
            "Design": [
                "looks stylish in person",
                "gets compliments often",
                "looks better than the product photos",
            ],
            "Build Quality": [
                "feels nicely stitched",
                "looks premium for the segment",
                "feels solid right out of the box",
            ],
            "Price": [
                "is good value for everyday wear",
                "makes sense at this price",
                "feels affordable for the design",
            ],
        },
        "negative": {
            "Size Fit": [
                "runs smaller than expected",
                "feels inconsistent across sizes",
                "needs a clearer size chart",
            ],
            "Durability": [
                "shows wear too quickly",
                "started peeling earlier than expected",
                "does not feel ready for rough use",
            ],
            "Shipping": [
                "arrived later than promised",
                "was delayed without a clear update",
                "took too long to reach me",
            ],
            "Packaging Durability": [
                "came in a crushed box",
                "needed stronger packaging during transit",
                "arrived with poor box support",
            ],
        },
        "requirements": [
            "more accurate sizing",
            "longer sole durability",
            "faster shipping updates",
            "stronger delivery packaging",
        ],
    },
    {
        "product_id": "WCH-5501",
        "product_name": "Nova Smartwatch",
        "product_category": "Wearables",
        "positive": {
            "Display": [
                "looks sharp and easy to read",
                "remains visible outdoors",
                "makes notifications pleasant to check",
            ],
            "Fitness Tracking": [
                "tracks workouts reliably",
                "captures step counts consistently",
                "is useful for daily health monitoring",
            ],
            "Design": [
                "looks sleek on the wrist",
                "has a modern finish",
                "feels premium enough for work and gym",
            ],
            "Price": [
                "is strong value for a first smartwatch",
                "fits the budget well",
                "makes the overall package attractive",
            ],
        },
        "negative": {
            "Battery": [
                "needs charging too often",
                "drops fast when GPS is on",
                "does not match the advertised endurance",
            ],
            "Software UI": [
                "lags while switching screens",
                "still feels unfinished",
                "could be much more polished",
            ],
            "Charging": [
                "uses an awkward charger",
                "should dock more easily",
                "takes too long for a top-up",
            ],
            "Strap Quality": [
                "feels cheap after a few weeks",
                "starts showing wear too soon",
                "needs better long-term durability",
            ],
        },
        "requirements": [
            "longer battery life",
            "smoother interface updates",
            "better magnetic charging",
            "stronger strap material",
        ],
    },
]

SOURCES = ["Amazon", "Flipkart", "Myntra", "BestBuy", "Store App"]
EVENT_TAGS = ["Holiday Sale", "App Update", "New Launch", "Delivery Surge", "Weekend Promo", "Routine"]
CUSTOMERS = [f"CUST-{index:04d}" for index in range(1, 401)]
POSITIVE_OPENERS = [
    "I really liked that",
    "What stood out most is that",
    "The best part is that",
]
NEGATIVE_OPENERS = [
    "The most frustrating part is that",
    "The major issue for me is that",
    "What disappointed me is that",
]
BALANCE_PHRASES = [
    "Overall it still feels usable",
    "I can live with it, but it needs work",
    "It is not terrible, yet it is not polished either",
]


def choose_rating(rng: random.Random) -> int:
    roll = rng.random()
    if roll < 0.16:
        return rng.choice([1, 2])
    if roll < 0.38:
        return 3
    return rng.choice([4, 5])


def build_clause(aspect: str, phrase: str) -> str:
    return f"the {aspect.lower()} {phrase}"


def build_title(rating: int, product_name: str, rng: random.Random) -> str:
    if rating >= 4:
        titles = [
            f"Strong value from {product_name}",
            f"Happy with this {product_name}",
            "Good pick overall",
        ]
    elif rating == 3:
        titles = [
            f"Mixed experience with {product_name}",
            "Useful but needs improvement",
            "Average overall experience",
        ]
    else:
        titles = [
            "Needs serious improvement",
            f"Disappointed with {product_name}",
            "Not ready for the price",
        ]
    return rng.choice(titles)


def build_review_text(product: dict[str, object], rating: int, rng: random.Random) -> str:
    positive_bank = product["positive"]
    negative_bank = product["negative"]
    requirement = rng.choice(product["requirements"])

    positive_aspects = rng.sample(list(positive_bank.keys()), k=min(2, len(positive_bank)))
    negative_aspects = rng.sample(list(negative_bank.keys()), k=min(2, len(negative_bank)))

    positive_clauses = [
        build_clause(aspect, rng.choice(positive_bank[aspect])) for aspect in positive_aspects
    ]
    negative_clauses = [
        build_clause(aspect, rng.choice(negative_bank[aspect])) for aspect in negative_aspects
    ]

    if rating == 5:
        return (
            f"{rng.choice(POSITIVE_OPENERS)} {positive_clauses[0]}. "
            f"{positive_clauses[1].capitalize()}. "
            "I would easily recommend it to others."
        )

    if rating == 4:
        return (
            f"{positive_clauses[0].capitalize()}, but {negative_clauses[0]}. "
            f"{positive_clauses[1].capitalize()}. "
            "Overall the experience is positive."
        )

    if rating == 3:
        return (
            f"{positive_clauses[0].capitalize()}, but {negative_clauses[0]}. "
            f"{rng.choice(BALANCE_PHRASES)}. "
            f"It really needs {requirement}."
        )

    if rating == 2:
        return (
            f"{rng.choice(NEGATIVE_OPENERS)} {negative_clauses[0]}. "
            f"{negative_clauses[1].capitalize()}. "
            f"It needs {requirement}."
        )

    return (
        f"{rng.choice(NEGATIVE_OPENERS)} {negative_clauses[0]}. "
        f"{negative_clauses[1].capitalize()}. "
        f"It should have {requirement} because the current experience feels unreliable."
    )


def simulate_extraction(output_dir: Path, num_reviews: int = 1500, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    output_dir.mkdir(parents=True, exist_ok=True)

    today = date.today()
    rows: list[dict[str, object]] = []

    for index in range(num_reviews):
        product = rng.choice(PRODUCT_CATALOG)
        rating = choose_rating(rng)
        review_date = today - timedelta(days=rng.randint(0, 180))
        helpfulness = max(0, int(rng.gauss(mu=6 if rating <= 2 else 3, sigma=4)))
        verified = rng.random() < 0.78

        rows.append(
            {
                "review_id": 100000 + index,
                "customer_id": rng.choice(CUSTOMERS),
                "product_id": product["product_id"],
                "product_name": product["product_name"],
                "product_category": product["product_category"],
                "source_site": rng.choice(SOURCES),
                "event_tag": rng.choice(EVENT_TAGS),
                "title": build_title(rating, str(product["product_name"]), rng),
                "review_text": build_review_text(product, rating, rng),
                "rating": rating,
                "review_date": review_date.isoformat(),
                "verified_purchase": verified,
                "helpfulness_votes": helpfulness,
            }
        )

    dataframe = pd.DataFrame(rows).sort_values(["review_date", "review_id"]).reset_index(drop=True)

    csv_path = output_dir / "reviews_raw.csv"
    jsonl_path = output_dir / "reviews_raw.jsonl"

    dataframe.to_csv(csv_path, index=False)
    with jsonl_path.open("w", encoding="utf-8") as handle:
        for row in dataframe.to_dict(orient="records"):
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")

    print(f"Raw review data written to {csv_path}")
    print(f"JSONL review feed written to {jsonl_path}")
    return dataframe


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic e-commerce review data.")
    parser.add_argument("--num-reviews", type=int, default=1500, help="Number of reviews to generate.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible review generation.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "raw",
        help="Directory where raw review files will be stored.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    simulate_extraction(arguments.output_dir, num_reviews=arguments.num_reviews, seed=arguments.seed)

