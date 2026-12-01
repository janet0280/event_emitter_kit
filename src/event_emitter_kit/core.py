"""Core implementation of the event emitter.

Events are identified by string names.  Listeners are plain callables that
receive whatever positional and keyword arguments the emitter was called with.

Design decisions:

* ``once`` listeners are removed *before* they are invoked.  This makes the
  emitter safe against a listener that re-enters the emitter and re-registers
  the same callback: the once listener cannot be invoked twice.
* ``off`` removes a specific ``(event, listener)`` pair.  If the same callable
  was registered more than once, only the first matching registration is
  removed.  This keeps ``off`` symmetric with ``on``/``once`` which always add
  a new registration; there is no implicit de-duplication.
* Exceptions raised by a listener propagate to the caller of ``emit``.  The
  emitter does not swallow them because silently dropping errors makes
  debugging event-driven code unnecessarily hard.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Tuple

Listener = Callable[..., Any]


class EventEmitter:
    """A small synchronous event emitter.

    The emitter stores listeners in insertion order so that ``emit`` invokes
    them in the order they were registered.  This is the behaviour most
    callers expect from an emitter and it makes tests deterministic.
    """

    def __init__(self) -> None:
        # Each entry is a list of (listener, once) tuples.  Using a tuple
        # rather than a small class keeps the hot path allocation-light and
        # makes the data trivially inspectable in tests.
        self._listeners: Dict[str, List[Tuple[Listener, bool]]] = {}

    def on(self, event: str, listener: Listener) -> "EventEmitter":
        """Register ``listener`` to be called every time ``event`` is emitted.

        Returns the emitter so calls can be chained.
        """
        self._listeners.setdefault(event, []).append((listener, False))
        return self

    def once(self, event: str, listener: Listener) -> "EventEmitter":
        """Register ``listener`` to be called at most once for ``event``.

        The listener is removed before it runs, so a listener that emits the
        same event again will not cause itself to be invoked a second time.
        """
        self._listeners.setdefault(event, []).append((listener, True))
        return self

    def off(self, event: str, listener: Listener) -> bool:
        """Remove the first registration of ``listener`` for ``event``.

        Returns ``True`` if a registration was removed and ``False`` if the
        listener was not registered for that event.  Removing a listener that
        was never added is not an error; it simply reports ``False``.
        """
        entries = self._listeners.get(event)
        if not entries:
            return False
        for index, (registered, _once) in enumerate(entries):
            if registered is listener:
                del entries[index]
                if not entries:
                    del self._listeners[event]
                return True
        return False

    def emit(self, event: str, *args: Any, **kwargs: Any) -> int:
        """Invoke every listener registered for ``event``.

        Returns the number of listeners that were invoked.  Listeners added
        during this call are not invoked for the current emission; listeners
        removed during this call are still invoked if they were present when
        the emission started.  This snapshot semantics avoids surprising
        interactions between a listener and its own emitter.
        """
        entries = self._listeners.get(event)
        if not entries:
            return 0

        # Work on a copy so that mutation during iteration is safe.  The copy
        # is deliberately shallow: the listener callables themselves are not
        # copied, only the registration pairs.
        snapshot = list(entries)
        invoked = 0
        for listener, once in snapshot:
            if once:
                # Remove the registration before calling so re-entrant emits
                # cannot invoke a once listener twice.
                self.off(event, listener)
            listener(*args, **kwargs)
            invoked += 1
        return invoked

    def listener_count(self, event: str) -> int:
        """Return the number of listeners currently registered for ``event``."""
        return len(self._listeners.get(event, ()))

    def remove_all_listeners(self, event: str | None = None) -> None:
        """Remove all listeners for ``event``, or for every event if omitted."""
        if event is None:
            self._listeners.clear()
        else:
            self._listeners.pop(event, None)
