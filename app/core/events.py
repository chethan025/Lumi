"""Lets the desktop app (app/ui) follow along. Does nothing when Lumi runs in a terminal.

The app starts the assistant with LUMI_APP=1. Events go out on stdout and commands come in on stdin,
as one line of JSON each. Everything normally printed goes to stderr, which the app saves as a log.
"""
import json
import os
import queue
import signal
import threading

commands = queue.Queue()
out = None

def read_commands(pipe):
    for line in pipe:
        commands.put(json.loads(line))
    # The app is gone. Without this, Lumi would keep listening with no way to stop it.
    os.kill(os.getpid(), signal.SIGTERM)

# Taken out, or a Lumi started in a terminal that Lumi opened would think it belongs to the app
if os.environ.pop("LUMI_APP", None):
    out = os.fdopen(os.dup(1), "w", buffering=1)
    commands_in = os.fdopen(os.dup(0))
    os.dup2(2, 1)
    # So programs that Lumi starts don't hold on to the app's pipes
    os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
    threading.Thread(target=read_commands, args=(commands_in,), daemon=True).start()

def tell(event, **details):
    if out:
        try:
            print(json.dumps({"event": event, **details}), file=out)
        except OSError:
            pass
