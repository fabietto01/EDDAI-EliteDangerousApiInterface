import json
import zlib
from unittest.mock import Mock, patch

import zmq
from django.test import SimpleTestCase

from ed_dbsync.connectors.eddn import EDDNClient
from ed_dbsync.dataclass import IncomingData


class EDDNClientTests(SimpleTestCase):
    def setUp(self):
        self.client = EDDNClient(
            relay="tcp://example.test:9500",
            timeout=10,
            authorized_software=["allowed"],
        )
        self.payload = {"header": {"softwareName": "allowed"}, "message": {"event": "Docked"}}

    def compressed(self, payload):
        return zlib.compress(json.dumps(payload).encode())

    def test_receive_dispatches_only_authorized_messages_to_celery(self):
        subscriber = Mock()
        subscriber.recv.side_effect = [
            self.compressed(self.payload),
            self.compressed({"header": {"softwareName": "other"}}),
            zmq.Again(),
        ]
        agent = Mock()
        self.client._agent = agent

        with patch("ed_dbsync.connectors.eddn.client.AnalystTasck") as task:
            self.client.receive(subscriber)

        kwargs = task.return_value.apply_async.call_args.kwargs
        self.assertEqual(kwargs["queue"], "ed_dbsync")
        instance = kwargs["kwargs"]["istance"]
        self.assertIsInstance(instance, IncomingData)
        self.assertEqual(instance.source, "eddn")
        self.assertEqual(instance.data, self.payload)
        self.assertIs(kwargs["kwargs"]["agent"], agent)
        task.return_value.apply_async.assert_called_once()
        subscriber.close.assert_not_called()

    def test_handler_receives_all_valid_messages_without_celery(self):
        subscriber = Mock()
        other = {"header": {"softwareName": "other"}}
        subscriber.recv.side_effect = [
            self.compressed(self.payload), self.compressed(other), zmq.Again()
        ]
        handler = Mock()

        with patch("ed_dbsync.connectors.eddn.client.AnalystTasck") as task:
            self.client.receive(subscriber, handler)

        self.assertEqual([call.args[0].data for call in handler.call_args_list], [self.payload, other])
        task.assert_not_called()

    def test_invalid_messages_are_logged_and_skipped(self):
        subscriber = Mock()
        subscriber.recv.side_effect = [
            b"not compressed",
            zlib.compress(b"not json"),
            self.compressed(["not", "an", "object"]),
            self.compressed(self.payload),
            zmq.Again(),
        ]
        with self.assertLogs("eddn", level="WARNING") as logs:
            messages = list(self.client.iter_messages(subscriber))

        self.assertEqual(len(logs.records), 3)
        self.assertEqual([message.data for message in messages], [self.payload])
        subscriber.close.assert_not_called()

    def test_iterator_closes_owned_resources_on_close_and_setup_failure(self):
        with patch("ed_dbsync.connectors.eddn.client.zmq.Context") as context_class:
            context = context_class.return_value
            subscriber = context.socket.return_value
            subscriber.recv.return_value = self.compressed(self.payload)
            messages = self.client.iter_messages()
            next(messages)
            messages.close()
            subscriber.close.assert_called_once_with(0)
            context.term.assert_called_once()

        with patch("ed_dbsync.connectors.eddn.client.zmq.Context") as context_class:
            context = context_class.return_value
            context.socket.return_value.connect.side_effect = zmq.ZMQError()
            with self.assertRaises(zmq.ZMQError):
                next(self.client.iter_messages())
            context.socket.return_value.close.assert_called_once_with(0)
            context.term.assert_called_once()

    def test_connect_reconnects_after_timeout_and_transport_error(self):
        with patch("ed_dbsync.connectors.eddn.client.zmq.Context") as context_class, \
             patch("ed_dbsync.connectors.eddn.client.time.sleep") as sleep:
            context = context_class.return_value
            sockets = [Mock(), Mock(), Mock()]
            context.socket.side_effect = sockets
            sockets[0].recv.side_effect = zmq.Again()
            sockets[1].recv.side_effect = zmq.ZMQError()
            sockets[2].recv.return_value = self.compressed(self.payload)
            handler = Mock(side_effect=KeyboardInterrupt)
            with self.assertLogs("eddn", level="WARNING"):
                with self.assertRaises(KeyboardInterrupt):
                    self.client.connect(handler)

        self.assertEqual(handler.call_args.args[0].data, self.payload)
        self.assertEqual(sleep.call_count, 2)
        for socket in sockets:
            socket.close.assert_called_once_with(0)
        context.term.assert_called_once()

    def test_handler_zmq_error_propagates_without_reconnecting(self):
        with patch("ed_dbsync.connectors.eddn.client.zmq.Context") as context_class:
            context = context_class.return_value
            subscriber = context.socket.return_value
            subscriber.recv.return_value = self.compressed(self.payload)
            with self.assertRaises(zmq.ZMQError):
                self.client.connect(Mock(side_effect=zmq.ZMQError()))

        context.socket.assert_called_once()
        subscriber.close.assert_called_once_with(0)
        context.term.assert_called_once()

    def test_connect_default_dispatches_to_celery(self):
        self.client._agent = Mock()
        with patch("ed_dbsync.connectors.eddn.client.zmq.Context") as context_class, \
             patch("ed_dbsync.connectors.eddn.client.AnalystTasck") as task:
            context = context_class.return_value
            subscriber = context.socket.return_value
            subscriber.recv.side_effect = [self.compressed(self.payload), KeyboardInterrupt()]
            with self.assertRaises(KeyboardInterrupt):
                self.client.connect()

        instance = task.return_value.apply_async.call_args.kwargs["kwargs"]["istance"]
        self.assertEqual(instance.data, self.payload)
        task.return_value.apply_async.assert_called_once()
        subscriber.close.assert_called_once_with(0)
        context.term.assert_called_once()

    def test_authentication_failure_does_not_enqueue(self):
        instance = IncomingData(source="eddn", data=self.payload)
        with patch("ed_dbsync.connectors.eddn.client.authenticate", return_value=None), \
             patch("ed_dbsync.connectors.eddn.client.AnalystTasck") as task:
            with self.assertRaisesRegex(RuntimeError, "authenticate"):
                self.client.process_message(instance)
        task.return_value.apply_async.assert_not_called()
