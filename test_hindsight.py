
from backend.services.hindsight_service import (
    store_memory,
    search_memory,
    reflect_memory,
    close_hindsight_client,
)

try:
    print("\n1. Testing RETAIN...")

    store_memory(
        content=(
            "MarketIntel AI test observation: Amazon India "
            "listed Apple iPhone 15 at INR 59999 "
            "in simulated data."
        ),
        context="Competitive pricing test",
    )

    print("Amazon memory stored successfully!")

    store_memory(
        content=(
            "DEMO DATA: MarketIntel AI observed Flipkart "
            "listing Apple iPhone 15 at INR 53549 "
            "on December 8, 2026."
        ),
        context="MarketIntel AI competitive pricing history",
    )

    print("Flipkart memory stored successfully!")

    print("\n2. Testing RECALL...")

    memories = search_memory(
        "Flipkart iPhone 15 price December 8"
    )

    for memory in memories:
        print(memory["text"])

    print("\n3. Testing REFLECT...")

    answer = reflect_memory(
        "Compare the historical Amazon and Flipkart iPhone 15 prices."
    )

    print(answer)

    print("\nALL TESTS COMPLETED!")

finally:
    close_hindsight_client()
    print("\nHindsight client closed.")
