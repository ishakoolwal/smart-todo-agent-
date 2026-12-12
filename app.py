# app.py
# The web version of the Smart To-Do Agent, built with Streamlit.
# Start it with:  streamlit run app.py
# It opens in your browser. The chat is on the right, your tasks are on the left.
#
# How Streamlit works: every time you click or send a message, Streamlit runs
# this whole file again from top to bottom and redraws the page.
# Anything we want to keep between runs is stored in st.session_state.

import os

import streamlit as st
from dotenv import load_dotenv

# ---------- Page setup ----------
st.set_page_config(page_title="Smart To-Do Agent", page_icon="✅", layout="wide")

# Check the API key BEFORE loading agent.py, so we can show a nice error on the page.
load_dotenv()
if not os.getenv("GROQ_API_KEY"):
    st.error("GROQ_API_KEY is missing. Put it in the .env file and restart the app.")
    st.stop()

from agent import run_agent, new_conversation  # noqa: E402
import agent  # noqa: E402
from tasks import load_tasks, complete_task  # noqa: E402

# In the web app we show tool calls on the page, not in the terminal.
agent.SHOW_TOOL_CALLS = False


# ---------- Remember things between runs ----------
# "messages" = the full conversation the AI sees (same as in main.py).
# "chat"     = what we show on the page: who said what, plus the tool calls.
if "messages" not in st.session_state:
    st.session_state.messages = new_conversation()
    st.session_state.chat = []


def clear_chat():
    """Start a new conversation (your tasks are NOT deleted)."""
    st.session_state.messages = new_conversation()
    st.session_state.chat = []


def mark_done(task_id):
    """Called when you tick a task's checkbox in the sidebar."""
    complete_task(task_id)


# ---------- Chat area ----------
st.title("✅ Smart To-Do Agent")
st.caption('Talk to me in normal English, e.g. "add buy groceries for tomorrow".')

# Show the conversation so far.
for item in st.session_state.chat:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])
        # Under the agent's replies, show which tools it used (click to open).
        if item.get("tools"):
            with st.expander(f"🛠️ Tools used ({len(item['tools'])})"):
                for line in item["tools"]:
                    st.code(line, language=None)

# The message box at the bottom of the page.
user_input = st.chat_input("Type a message...")

if user_input:
    # Show the user's message right away.
    st.session_state.chat.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Let the agent handle it (same agent loop as in the terminal version).
    st.session_state.messages.append({"role": "user", "content": user_input})
    tool_log = []
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            reply = run_agent(st.session_state.messages, tool_log)
        st.markdown(reply)
        if tool_log:
            with st.expander(f"🛠️ Tools used ({len(tool_log)})"):
                for line in tool_log:
                    st.code(line, language=None)

    st.session_state.chat.append({"role": "assistant", "content": reply, "tools": tool_log})


# ---------- Sidebar: the task list ----------
# This part is at the END of the file on purpose: the agent may have just
# changed the tasks above, so we read tasks.json only now, to show the latest list.
with st.sidebar:
    st.header("📋 Your tasks")

    tasks = load_tasks()
    pending = [task for task in tasks if task["status"] == "pending"]
    done = [task for task in tasks if task["status"] == "done"]

    st.subheader(f"Pending ({len(pending)})")
    if not pending:
        st.write("Nothing to do. 🎉")
    for task in pending:
        label = f"**{task['id']}.** {task['title']}"
        if task["due_date"]:
            label += f"  \n📅 due {task['due_date']}"
        # Ticking the box marks the task as done.
        st.checkbox(label, key=f"task_{task['id']}", on_change=mark_done, args=(task["id"],))

    st.subheader(f"Done ({len(done)})")
    if not done:
        st.write("No finished tasks yet.")
    for task in done:
        st.markdown(f"✔️ ~~{task['id']}. {task['title']}~~")

    st.divider()
    st.button("🗑️ Clear chat", on_click=clear_chat, help="Starts a new conversation. Your tasks are kept.")
