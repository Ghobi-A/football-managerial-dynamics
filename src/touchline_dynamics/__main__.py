import argparse

from touchline_dynamics.models.expected_points import expected_points, outcome_probabilities


def main():
    parser = argparse.ArgumentParser(description="Touchline Dynamics research scaffold")
    parser.add_argument("command", choices=["demo"])
    parser.parse_args()
    probs = outcome_probabilities(1.7, 1.2)
    print("Synthetic example only (not real match data)")
    print(f"W/D/L: {probs}; expected points: {expected_points(probs):.3f}")


if __name__ == "__main__":
    main()
