import unittest

from event_emitter_kit import EventEmitter


class RecordingListener:
    """Callable that records the arguments it was invoked with."""

    def __init__(self):
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))


class EventEmitterTests(unittest.TestCase):
    def test_on_invokes_listener_for_each_emit(self):
        emitter = EventEmitter()
        listener = RecordingListener()
        emitter.on("ping", listener)

        self.assertEqual(emitter.emit("ping", 1, key="a"), 1)
        self.assertEqual(emitter.emit("ping", 2, key="b"), 1)

        self.assertEqual(
            listener.calls,
            [((1,), {"key": "a"}), ((2,), {"key": "b"})],
        )

    def test_emit_returns_zero_when_no_listeners(self):
        emitter = EventEmitter()
        self.assertEqual(emitter.emit("missing"), 0)

    def test_listeners_run_in_registration_order(self):
        emitter = EventEmitter()
        order = []
        emitter.on("go", lambda: order.append("first"))
        emitter.on("go", lambda: order.append("second"))
        emitter.on("go", lambda: order.append("third"))

        emitter.emit("go")

        self.assertEqual(order, ["first", "second", "third"])

    def test_once_listener_runs_at_most_once(self):
        emitter = EventEmitter()
        listener = RecordingListener()
        emitter.once("ready", listener)

        self.assertEqual(emitter.emit("ready"), 1)
        self.assertEqual(emitter.emit("ready"), 0)
        self.assertEqual(len(listener.calls), 1)
        self.assertEqual(emitter.listener_count("ready"), 0)

    def test_once_listener_is_removed_before_invocation(self):
        emitter = EventEmitter()
        seen = []

        def re_emit():
            seen.append("called")
            emitter.emit("loop")

        emitter.once("loop", re_emit)
        emitter.emit("loop")

        self.assertEqual(seen, ["called"])
        self.assertEqual(emitter.listener_count("loop"), 0)

    def test_off_removes_only_first_matching_registration(self):
        emitter = EventEmitter()
        listener = RecordingListener()
        emitter.on("tick", listener)
        emitter.on("tick", listener)

        self.assertTrue(emitter.off("tick", listener))
        self.assertEqual(emitter.listener_count("tick"), 1)

        emitter.emit("tick")
        self.assertEqual(len(listener.calls), 1)

        self.assertTrue(emitter.off("tick", listener))
        self.assertEqual(emitter.listener_count("tick"), 0)

    def test_off_returns_false_for_unknown_listener(self):
        emitter = EventEmitter()
        listener = RecordingListener()

        self.assertFalse(emitter.off("tick", listener))

    def test_off_returns_false_for_unknown_event(self):
        emitter = EventEmitter()
        listener = RecordingListener()
        emitter.on("tick", listener)

        self.assertFalse(emitter.off("tock", listener))
        self.assertEqual(emitter.listener_count("tick"), 1)

    def test_emit_snapshot_ignores_listeners_added_during_emit(self):
        emitter = EventEmitter()
        order = []

        def add_late():
            order.append("original")
            emitter.on("go", lambda: order.append("late"))

        emitter.on("go", add_late)
        emitter.emit("go")

        self.assertEqual(order, ["original"])

        emitter.emit("go")

        self.assertEqual(order, ["original", "original", "late"])

    def test_emit_snapshot_still_invokes_listener_removed_during_emit(self):
        emitter = EventEmitter()
        order = []
        second = lambda: order.append("second")  # noqa: E731

        def first():
            order.append("first")
            emitter.off("go", second)

        emitter.on("go", first)
        emitter.on("go", second)
        emitter.emit("go")

        self.assertEqual(order, ["first", "second"])
        self.assertEqual(emitter.listener_count("go"), 1)

    def test_listener_exception_propagates(self):
        emitter = EventEmitter()

        def boom():
            raise ValueError("kaboom")

        emitter.on("bad", boom)

        with self.assertRaises(ValueError):
            emitter.emit("bad")

    def test_remove_all_listeners_for_event(self):
        emitter = EventEmitter()
        emitter.on("a", lambda: None)
        emitter.on("a", lambda: None)
        emitter.on("b", lambda: None)

        emitter.remove_all_listeners("a")

        self.assertEqual(emitter.listener_count("a"), 0)
        self.assertEqual(emitter.listener_count("b"), 1)

    def test_remove_all_listeners_for_every_event(self):
        emitter = EventEmitter()
        emitter.on("a", lambda: None)
        emitter.on("b", lambda: None)

        emitter.remove_all_listeners()

        self.assertEqual(emitter.listener_count("a"), 0)
        self.assertEqual(emitter.listener_count("b"), 0)

    def test_on_and_once_return_emitter_for_chaining(self):
        emitter = EventEmitter()
        listener = RecordingListener()

        result = emitter.on("x", listener).once("y", listener)

        self.assertIs(result, emitter)

    def test_emit_counts_only_invoked_listeners(self):
        emitter = EventEmitter()
        emitter.once("go", lambda: None)
        emitter.on("go", lambda: None)

        self.assertEqual(emitter.emit("go"), 2)
        self.assertEqual(emitter.emit("go"), 1)


if __name__ == "__main__":
    unittest.main()
