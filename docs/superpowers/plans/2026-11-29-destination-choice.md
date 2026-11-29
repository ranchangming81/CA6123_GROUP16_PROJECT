# Destination Choice Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans for the local pairing exercise.

**Goal:** Follow a user's explicit selection all the way to the route tool and displayed report.

**Architecture:** Reuse the saved resolver results; interrupt after plan edits and before research. Save a physical endpoint without caching the ambiguous name. Streamlit and CLI submit identifiers from the saved list.

**Tech stack:** Python, LangGraph checkpoints, Pydantic, SQLite, Streamlit and pytest.

## Global constraints

No default selection. Invalid or cancelled choices never run research. Preserve existing behaviour for unique and offline-unknown destinations. No user credentials or real network services in tests or demo.

---

- [x] Verify the old graph ran past the two-candidate case. Cover an ambiguous original brief and an ambiguous edit at the plan gate.
- [x] Implement the optional `choose_destination` checkpoint and `select_destination` function. Check the selected physical coordinates at the transit API boundary, report address, and absence of a shared query alias.
- [x] Add `destination_picker` to the app and choice handling to the terminal. Verify no default, cancellation, invalid IDs, and safe CLI auto mode.
- [x] Exercise the full Streamlit entry point with AppTest and a temporary SQLite database. Add a standalone two-address offline walkthrough using the same widget and graph.
- [x] Document the fifth gate and run the destination tests and full local suite. The checkout lacks the original transactions and destination cache used by three pre-existing tests; these failures reproduce on the previous commit.
