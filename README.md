# event_emitter_kit

A tiny synchronous event emitter with typed listener registration, one-shot listeners, and explicit removal.

```python
from event_emitter_kit import EventEmitter

emitter = EventEmitter()

def on_ready(name):
    print("ready:", name)

emitter.on("ready", on_ready)
emitter.once("ready", lambda name: print("first only:", name))

emitter.emit("ready", "alpha")
emitter.emit("ready", "beta")

emitter.off("ready", on_ready)
emitter.emit("ready", "gamma")  # no output
```

`EventEmitter` exposes four methods and two inspection helpers:

- `on(event, listener)` registers a listener that runs on every emission. Returns the emitter.
- `once(event, listener)` registers a listener that runs at most once. Returns the emitter.
- `off(event, listener)` removes the first matching registration and returns `True`; returns `False` when nothing matched.
- `emit(event, *args, **kwargs)` invokes the current listeners and returns how many were called.
- `listener_count(event)` returns the number of listeners currently registered for an event.
- `remove_all_listeners(event=None)` clears one event, or every event when called with no argument.

## Why this exists

Most event emitters in the wild either swallow listener exceptions or mutate their listener list while iterating it, which produces surprising behaviour when a listener registers or removes another listener. This library takes an explicit snapshot at the start of `emit`, so a listener added during an emission is not called until the next emission, and a listener removed during an emission is still called for the current one. It also removes `once` listeners *before* invoking them, which makes re-entrant emissions safe.

The trade-off is that `emit` allocates a small list on every call. That cost buys predictable ordering and mutation semantics, which matter more for correctness than the allocation matters for throughput in typical event-driven code.

## The awkward edge

`off` removes only the first registration that matches the given callable. If you register the same function twice with `on`, you must call `off` twice to remove both registrations. The emitter does not de-duplicate listeners because doing so would silently change the number of times a listener runs, and callers often rely on registering the same handler for multiple independent reasons.

## Performance

The window keeps a bounded buffer, so `push` is constant time and memory does not
grow with the length of the stream. `peak` and `trough` are linear in the window
size, which is the trade that keeps `push` cheap.

