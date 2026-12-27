#!/usr/bin/env python3
"""A stand-in for the companion program: it says what a test wrote and keeps what it hears.

The folder that it is started in holds ``says.jsonl`` with the lines to say at the start,
and ``answers.json`` with the lines to say after a wish of a kind.
"""

import json
import os
import sys
from pathlib import Path


def sign_in() -> None:
    print("Open this address:\n\nhttps://identity.example/sign?state=1\n", flush=True)
    Path.home().joinpath("client").write_text(os.environ["AGENT_SIGN_IN_CLIENT"])


def main() -> None:
    if "--sign-in" in sys.argv:
        sign_in()
        return
    folder = Path(sys.argv[2])
    heard = folder / "heard.jsonl"
    with heard.open("a", encoding="utf-8") as log:
        log.write(json.dumps({"started": sys.argv[1:]}) + "\n")
        log.flush()
        print((folder / "says.jsonl").read_text(encoding="utf-8"), flush=True)
        answers = json.loads((folder / "answers.json").read_text(encoding="utf-8"))
        for line in sys.stdin:
            wish = json.loads(line)
            log.write(line)
            log.flush()
            if wish["do"] == "quit":
                return
            if wish["do"] == "credential":
                answer = {"kind": "credential", "number": wish["number"]}
                print(json.dumps({**answer, "answer": "token-2"}), flush=True)
            for value in answers.get(wish["do"], []):
                print(json.dumps(value), flush=True)


main()
