# agent.py
# The "brain" of the project: it connects to the AI (through Groq)
# and tells the AI which tools it is allowed to use.

import json
import os
import sys
from datetime import date

import groq
from dotenv import load_dotenv
from groq import Groq

# Our own task functions from Step 2.
from tasks import add_task, list_tasks, complete_task, delete_task

# ---------- 1. Connect to Groq ----------

# Read the .env file, so GROQ_API_KEY becomes available through os.getenv().
load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")

# Stop with a clear message if the key is missing.
if not API_KEY or API_KEY == "your-groq-api-key-here":
    print("Error: GROQ_API_KEY is missing.")
    print("Create a file called .env in the project folder with this line:")
    print("GROQ_API_KEY=your_real_key")
    sys.exit(1)

client = Groq(api_key=API_KEY)

# The AI model we use. It is an open model that Groq runs, and it supports tool use.
MODEL = "openai/gpt-oss-120b"


# ---------- 2. Instructions for the AI ----------

def get_system_prompt():
    """Instructions the AI reads before every conversation.
    We add today's date so the AI can turn "tomorrow" into a real date."""
    today = date.today()
    return (
        "You are a friendly to-do list assistant. "
        "Use the tools to add, list, complete and delete tasks. "
        f"Today is {today.strftime('%A')}, {today.isoformat()}. "
        "Always write due dates as YYYY-MM-DD. "
        "If the user names a task instead of giving its id, call list_tasks first "
        "to find the right id. "
        "If a request is unclear, ask a short question instead of guessing. "
        "Keep your replies short. Do not use tables or markdown, "
        "because the reply is shown in a plain terminal."
    )


# ---------- 3. Describe the tools ----------
# The AI can't see our Python code. It only sees these descriptions:
# the name of each tool, what it does, and which inputs it needs.
# The AI uses them to decide which tool fits the user's message.

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": "Add a new task to the to-do list.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "What the task is, e.g. 'Buy groceries'.",
                    },
                    "due_date": {
                        "type": "string",
                        "description": "Optional due date in YYYY-MM-DD format.",
                    },
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "Show the tasks. Can show all tasks, only pending ones, or only done ones.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["pending", "done"],
                        "description": "Leave this out to show all tasks.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_task",
            "description": "Mark a task as done, using its id number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "integer",
                        "description": "The id number of the task.",
                    },
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_task",
            "description": "Delete a task from the list, using its id number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {
                        "type": "integer",
                        "description": "The id number of the task.",
                    },
                },
                "required": ["task_id"],
            },
        },
    },
]


# ---------- 4. Run a tool ----------

def run_tool(name, arguments_text):
    """Run the Python function the AI asked for, and return its result as text.
    arguments_text is the AI's inputs as a JSON string, e.g. '{"task_id": 2}'."""

    # Turn the JSON text into a Python dictionary.
    try:
        arguments = json.loads(arguments_text or "{}")
    except json.JSONDecodeError:
        return "Error: the tool inputs were not valid JSON."

    # Call the matching function. If something is wrong with the inputs
    # (missing title, id is not a number...), we send the error back to the AI
    # instead of crashing, so the AI can fix it or explain it to the user.
    try:
        if name == "add_task":
            return add_task(arguments["title"], arguments.get("due_date"))
        elif name == "list_tasks":
            return list_tasks(arguments.get("status"))
        elif name == "complete_task":
            return complete_task(int(arguments["task_id"]))
        elif name == "delete_task":
            return delete_task(int(arguments["task_id"]))
        else:
            return f"Error: there is no tool called {name}."
    except (KeyError, ValueError, TypeError) as error:
        return f"Error: wrong inputs for {name}: {error}"


# ---------- 5. The agent loop ----------

# Set this to False if you don't want to see the tool calls in the terminal.
SHOW_TOOL_CALLS = True

# Safety limit, so a confused AI can't loop forever.
MAX_ROUNDS = 10


def run_agent(messages, tool_log=None):
    """Let the AI handle the latest user message in `messages`.

    The loop:
      1. Send the whole conversation to the AI.
      2. If the AI asks for tools -> run them, add the results, go back to 1.
      3. If the AI answers with plain text -> that's the final reply. Done.

    `messages` is updated in place, so the AI remembers the conversation.
    If you pass a list as `tool_log`, a short line about every tool call
    is added to it (the web app uses this to show the tool calls).
    Returns the AI's final reply as text."""

    # "_" is a normal variable name that means "I don't need this number".
    for _ in range(MAX_ROUNDS):

        # Step 1: send the conversation and the tool descriptions to the AI.
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                tools=TOOLS,
            )
        except groq.AuthenticationError:
            return "Error: your Groq API key is not valid. Check the .env file."
        except groq.RateLimitError:
            return "Error: too many requests to Groq. Wait a minute and try again."
        except groq.APIConnectionError:
            return "Error: could not reach Groq. Check your internet connection."
        except groq.BadRequestError:
            # Usually means the AI wrote a broken tool call. Asking again often helps.
            return "Sorry, I got confused by that request. Could you try saying it another way?"
        except groq.APIStatusError as error:
            return f"Error from Groq (status {error.status_code}). Please try again."

        reply = response.choices[0].message

        # This model "thinks" before it answers. We keep that thinking in the
        # conversation too - without it, the model gets confused on later turns.
        reasoning = getattr(reply, "reasoning", None) or ""

        # Step 3: no tool calls means the AI is done -> return its text.
        if not reply.tool_calls:
            messages.append({
                "role": "assistant",
                "content": reply.content,
                "reasoning": reasoning,
            })
            return reply.content

        # Step 2: the AI wants tools. First save its request in the conversation...
        messages.append({
            "role": "assistant",
            "content": reply.content or "",
            "reasoning": reasoning,
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in reply.tool_calls
            ],
        })

        # ...then run each tool and add its result to the conversation.
        # The tool_call_id tells the AI which request this result belongs to.
        for tool_call in reply.tool_calls:
            name = tool_call.function.name
            result = run_tool(name, tool_call.function.arguments)

            if SHOW_TOOL_CALLS:
                print(f"  [tool] {name}({tool_call.function.arguments}) -> {result}")
            if tool_log is not None:
                tool_log.append(f"{name}({tool_call.function.arguments}) -> {result}")

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })
        # Now the loop goes back to Step 1, so the AI can read the results.

    return "Sorry, that took too many steps. Please try a simpler request."


def new_conversation():
    """Start a fresh conversation that only contains the AI's instructions."""
    return [{"role": "system", "content": get_system_prompt()}]


# ---------- Quick test ----------
# Run:  python agent.py
# A short pretend conversation. It uses a separate test file,
# so your real tasks.json is not touched.

if __name__ == "__main__":
    import tasks
    tasks.TASKS_FILE = "test_tasks.json"

    messages = new_conversation()
    test_messages = [
        "add buy groceries for tomorrow",
        "also add call mom",
        "show my pending tasks",
        "mark the groceries one as done",
        "delete task 99",
    ]

    for text in test_messages:
        print("You:  ", text)
        messages.append({"role": "user", "content": text})
        print("Agent:", run_agent(messages))
        print()

    os.remove(tasks.TASKS_FILE)
    print("Test finished, test file removed.")
