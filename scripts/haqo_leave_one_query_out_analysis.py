"""Retrospective Leave-One-Query-Out analysis of historical HAQO records.

This is a query-level retrospective analysis, not an original
independent train/test experiment. Unseen states use a PostgreSQL
Baseline fallback for this analysis only.
"""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

SOURCE = (
    ROOT / "results" / "legacy_10gb"
    / "haqo_hybrid_training_history_10gb_corrected.csv"
)

OUTPUT = (
    ROOT / "results" / "legacy_10gb"
    / "haqo_leave_one_query_out_results.csv"
)


def main():
    df = pd.read_csv(SOURCE)
    results = []

    for query in sorted(df["query_id"].unique()):
        train = df[df["query_id"] != query]
        test = df[df["query_id"] == query]

        held_out_state = test["state"].iloc[0]
        state_train = train[train["state"] == held_out_state]

        test_actions = test["action"].tolist()

        estimates = (
            state_train.groupby("action")["reward"]
            .mean()
            .to_dict()
        )

        eligible = {
            action: estimates[action]
            for action in test_actions
            if action in estimates
        }

        fallback = not bool(eligible)

        if fallback:
            selected_action = "PostgreSQL Baseline"
            selected_reward = 0.0
        else:
            selected_action = max(
                eligible, key=eligible.get
            )
            selected_reward = float(
                test.loc[
                    test["action"] == selected_action,
                    "reward"
                ].iloc[0]
            )

        best_observed_reward = max(
            0.0, float(test["reward"].max())
        )

        results.append({
            "held_out_query": query,
            "state_seen_in_training": not state_train.empty,
            "selected_action": selected_action,
            "fallback_to_baseline": fallback,
            "test_reward": selected_reward,
            "best_observed_candidate_reward": best_observed_reward,
            "regret_vs_best_observed_candidate": (
                best_observed_reward - selected_reward
            ),
        })

    result = pd.DataFrame(results)
    result.to_csv(OUTPUT, index=False)

    print(result.to_string(index=False))
    print("\nHeld-out queries:", len(result))
    print(
        "Unseen states:",
        int((~result["state_seen_in_training"]).sum())
    )
    print(
        "Baseline fallbacks:",
        int(result["fallback_to_baseline"].sum())
    )
    print("Mean test reward:", result["test_reward"].mean())
    print(
        "Mean regret:",
        result["regret_vs_best_observed_candidate"].mean()
    )
    print("\nSaved:", OUTPUT)


if __name__ == "__main__":
    main()
