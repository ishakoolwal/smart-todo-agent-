# ✅ Smart To-Do Agent

An AI agent that manages your to-do list. You talk to it in plain English, like *"add buy groceries for tomorrow"* or *"delete the groceries task"*. It works out which action to take and does it.

I built this project to learn how AI agents work: how a language model can **decide which tool to call**, how the program **runs that tool**, and how the result is **sent back** so the model can reply. The agent loop is written by hand in plain Python, with no agent framework, so every step can be read and understood.

It has two interfaces: a **web app** (Streamlit) and a **terminal chat**.

<!-- Screenshot: run the web app, take a screenshot, save it as screenshot.png
     in this folder, then replace this comment with:  ![Screenshot](screenshot.png) -->

## Features

- 💬 **Natural language**: no commands to memorize. Say what you want in normal English.
- 🛠️ **Tool use**: the AI chooses between 4 tools: `add_task`, `list_tasks`, `complete_task` and `delete_task`.
- 🧠 **Multi-step reasoning**: *"delete the groceries task"* makes the agent look up the task's id first, then delete it.
- 📅 **Understands dates**: "tomorrow", "on monday" and "by friday" become real dates (`YYYY-MM-DD`).
- 🗣️ **Remembers the conversation**: follow-ups like *"mark that one as done"* work.
- 💾 **Saves your tasks** in `tasks.json`, so they're still there next time.
- 🌐 **Web UI**: a chat on one side and a live task list on the other. Tick a checkbox to complete a task, and expand **"Tools used"** to see exactly what the agent did.
- 🛡️ **Friendly error handling**: unknown task ids, a missing API key, network problems and rate limits all show a clear message instead of a crash.

## How it works: the agent loop

A normal chatbot only replies with text. An **agent** can also **take actions**, by asking the program to run functions called *tools*.

The AI never runs code itself. It receives a **description** of each tool (its name, what it does and its inputs). When it wants to use one, it replies with a request like *"call `add_task` with title = 'Buy groceries'"*. The program runs the real Python function and sends the result back.

```
           ┌───────────────────────────────────────────────┐
 You  ───► │ 1. Send the conversation + tool list to the AI │
           └───────────────────────┬───────────────────────┘
                                   ▼
                      Does the AI want to use a tool?
                      │                            │
                     YES                           NO
                      ▼                            ▼
        ┌────────────────────────────┐   ┌──────────────────┐
        │ 2. Run the Python function │   │ 3. Show the AI's │ ──► You
        │    (e.g. add_task)         │   │    text reply    │
        │    and add the result to   │   └──────────────────┘
        │    the conversation        │
        └─────────────┬──────────────┘
                      └──────► back to step 1
```

The loop repeats because one message can need several tools. For *"delete the groceries task"* it goes:

1. The AI calls `list_tasks()` → the program returns `1. [pending] Buy groceries`
2. The AI calls `delete_task(task_id=1)` → the program returns `Deleted task 1`
3. The AI replies: *"Task 1 (Buy groceries) deleted."*

The AI has no memory of its own. It "remembers" because the program sends it the whole conversation (a list of messages) every time.

## Tech used

- **Python 3**
- **[Groq API](https://console.groq.com/)** with the `openai/gpt-oss-120b` model, which supports tool use (also called *function calling*)
- **[Streamlit](https://streamlit.io/)** for the web interface
- **python-dotenv** to load the API key from a `.env` file
- **JSON** file storage (`tasks.json`)

## Project structure

```
to_do_agent/
├── app.py            # Web interface (Streamlit)
├── main.py           # Terminal chat interface
├── agent.py          # AI connection, tool descriptions and the agent loop
├── tasks.py          # Task functions that read/write tasks.json (no AI)
├── requirements.txt  # Python packages
├── .env.example      # Template for your API key
└── .gitignore        # Keeps .env, .venv and tasks.json out of Git
```

## Setup

**1. Clone the project**

```bash
git clone https://github.com/<your-username>/smart-todo-agent.git
cd smart-todo-agent
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv
```

- Windows (PowerShell): `.venv\Scripts\activate`
- macOS / Linux: `source .venv/bin/activate`

On Windows, if PowerShell says *"running scripts is disabled"*, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.

**3. Install the packages**

```bash
pip install -r requirements.txt
```

**4. Add your API key**

Get a free API key at [console.groq.com/keys](https://console.groq.com/keys). Copy `.env.example` to a new file called `.env`, and put your key in it:

```
GROQ_API_KEY=gsk_your_key_here
```

> ⚠️ Never put your real key in `.env.example` or commit `.env`. The `.gitignore` already keeps `.env` out of Git.

## Usage

**Web app** (opens in your browser at http://localhost:8501):

```bash
streamlit run app.py
```

**Terminal chat:**

```bash
python main.py
```

Type `exit` to quit the terminal chat. Press `Ctrl+C` to stop either version.

**Test the task functions on their own** (no AI, uses a temporary test file):

```bash
python tasks.py
```

## Example conversation

From the terminal version. The `[tool]` lines show what the agent did behind the scenes.

```
You: add buy groceries for tomorrow
  [tool] add_task({"due_date":"2026-12-13","title":"Buy groceries"}) -> Added task 1: 'Buy groceries' (due 2026-12-13).
Agent: Task added: 1 – Buy groceries (due 2026-12-13)

You: add finish homework by friday
  [tool] add_task({"due_date":"2026-12-18","title":"Finish homework"}) -> Added task 2: 'Finish homework' (due 2026-12-18).
Agent: Task added: 2 – Finish homework (due 2026-12-18)

You: show my pending tasks
  [tool] list_tasks({"status":"pending"}) -> 1. [pending] Buy groceries (due 2026-12-13)
                                             2. [pending] Finish homework (due 2026-12-18)
Agent: 1. [pending] Buy groceries (due 2026-12-13)
       2. [pending] Finish homework (due 2026-12-18)

You: delete the groceries task
  [tool] delete_task({"task_id":1}) -> Deleted task 1 ('Buy groceries').
Agent: Task 1 (Buy groceries) deleted.

You: mark task 99 as done
  [tool] complete_task({"task_id":99}) -> Error: there is no task with id 99.
Agent: There is no task with ID 99. Which task would you like to mark as done?

You: exit
Goodbye!
```

## Future improvements

- ✏️ An `edit_task` tool, to rename a task or change its due date
- 🏷️ Priorities (high / medium / low) and categories or tags
- 🔍 Search and filters, like *"what's due this week?"*
- ⏰ Reminders for tasks that are due soon or overdue
- 🗄️ A SQLite database instead of a JSON file
- 🧪 Automated tests with `pytest`
- 🔄 Support for other AI providers (for example Claude or Gemini)
- ☁️ Deploy the web app online (for example on Streamlit Community Cloud)
