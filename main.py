# main.py
# Start the program here:  python main.py
# A simple chat in the terminal. Type "exit" to quit.

from agent import run_agent, new_conversation


def main():
    print("Smart To-Do Agent")
    print('Talk to me in normal English, e.g. "add buy groceries for tomorrow".')
    print('Type "exit" to quit.\n')

    # The conversation so far. It starts with only the AI's instructions,
    # and grows with every message, so the AI remembers what you said.
    messages = new_conversation()

    while True:
        # Read what the user types. Ctrl+C also quits nicely.
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nGoodbye!")
            break

        # Skip empty lines.
        if not user_input:
            continue

        # Quit when the user types exit (or quit).
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        # Add the user's message to the conversation and let the agent handle it.
        messages.append({"role": "user", "content": user_input})
        reply = run_agent(messages)
        print("Agent:", reply)
        print()


# Only start the chat when this file is run directly.
if __name__ == "__main__":
    main()
