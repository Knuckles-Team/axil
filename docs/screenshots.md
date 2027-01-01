# Pictures of the window

These are photographs of the real window at 1280 by 800. **Every name and number in them
is made up.** A stand-in of arbora on the same machine gives the answers. No account,
server or stored sign-in is used.

## Conversation

You choose a folder and write. Each step of the agent is one line that you can open.

![A conversation with its steps, an answer and a piece of code](assets/screenshots/talk.png)

## Agents

Every agent that arbora offers you takes a task here. Its steps are shown on the right.

![Agents with a field for the task](assets/screenshots/deck.png)

## Fleet

Your connectors, what your agents work on, and what waits for your decision.

![Connectors, tasks and approvals in three tables](assets/screenshots/fleet.png)

## Services

One card for each connected service, with its most important numbers.

![Cards of services in groups](assets/screenshots/dashboard.png)

## Usage and cost

![Cost by model and the skills of the last thirty days](assets/screenshots/usage.png)

## Embeddings

What you know, laid out by meaning. Things near each other are alike.

![Tiles of notes, grouped by what they are about](assets/screenshots/gallery.png)

## Earth

Places, tracks and events around a point, in an area or in a time.

![Things known near a place](assets/screenshots/world.png)

## Take them again

```bash
python scripts/capture_gallery.py
python scripts/capture_gallery.py --check
```

The made-up data stands in `scripts/gallery_data.json`. The manifest beside the pictures
keeps the digest of each one. The check fails when a picture was changed by hand or is missing.
