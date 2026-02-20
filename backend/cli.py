"""Simple command‑line interface for exercising the chat logic.

This script lets you run the conversational flow in a terminal prior to
wiring it up to a web front‑end.  It calls :func:`services.orchestrator.run_chat`
and displays the bot reply plus any diagnostic information.

Usage:

    python cli.py [--age AGE] [--sex SEX] [--lang LANG]

Commands are entered interactively; type ``exit`` or ``quit`` to end the
session.
"""

import argparse
import sys

from services.orchestrator import run_chat


def prompt_args():
    parser = argparse.ArgumentParser(description="CLI for MediGuide chat")
    parser.add_argument("--age", type=int, default=30, help="user age")
    parser.add_argument("--sex", choices=("male", "female"), default="male")
    parser.add_argument("--lang", default="en", help="preferred language")
    return parser.parse_args()


def main():
    args = prompt_args()
    interview_state: dict = {}
    print("MediGuide CLI chat. Type 'exit' or 'quit' to stop.\n")
    print(f"Age={args.age}, sex={args.sex}, lang={args.lang}")

    while True:
        try:
            message = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if message.strip().lower() in ("exit", "quit"):
            break

        result = run_chat(
            message=message,
            interview_state=interview_state,
            age=args.age,
            sex=args.sex,
            language=args.lang,
        )

        # update state for next turn
        interview_state = result.get("updated_interview_state", interview_state)

        print("Bot:", result.get("reply", ""))
        if result.get("interview_complete"):
            print("[interview complete]")
            break

    print("Goodbye!")


if __name__ == "__main__":
    main()
