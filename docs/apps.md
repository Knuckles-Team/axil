# Views

The window has one flat navigation in four groups. Each view loads when you open it first.

- Work: the conversation in a folder (`axil/qt/talk.py`), the assistant (`axil/qt/copilot_chat.py`), the agents (`axil/qt/specialist_deck.py`), the terminal (`axil/qt/terminal_widget.py`), the runs (`axil/qt/run_view.py`) and voice dictation (`axil/qt/voice_panel.py`).
- Knowledge: questions over the graph (`axil/qt/data_query_panel.py`), search over all sources (`axil/qt/federated_search_panel.py`), the graph and its history, extraction and embeddings.
- Operations: the services, the fleet with its approvals (`axil/qt/fleet_cockpit.py`), usage and cost.
- World: Arbora City and Earth.

A view shows only what Arbora served. The table is `axil/qt/views.py`.

## The conversation

Choose a folder on the start page, or start with `axil FOLDER`. The agent reads by itself and asks before each change, command and call. A question shows what would happen and how far your yes reaches.

| Key | Does |
| --- | --- |
| Enter, Shift+Enter | Sends the message, makes a new line |
| Esc | Stops the running turn, or closes a list |
| F2 | Earlier conversations |
| F3 | The models that Arbora offers you |
| F4 | The bypass of approvals: see it, use it here, end it. It is switched on only at the page of Arbora |
| F5 | Ask again before every edit |
| F7 | Another folder |
| F8 | Goes to the question |
| Ctrl+T, Ctrl+W | New conversation, close it |
| Ctrl+P or / | All actions |
| @ | Names a file |

The companion program `tuig` does the work and keeps the sign-in. The other views use the same sign-in. Tuig is there for Linux; without it the start page says so, and the assistant still answers questions without a folder.
