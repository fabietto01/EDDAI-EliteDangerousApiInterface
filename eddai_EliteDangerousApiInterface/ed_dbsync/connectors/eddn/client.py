import json
import logging
import time
import zlib
from typing import Callable, Iterator, Optional

import zmq

from django.conf import settings
from django.contrib.auth import authenticate

from ed_dbsync.tasks import AnalystTasck
from ed_dbsync.dataclass import IncomingData
from users.models import User


class EDDNClient:
    """Receive EDDN messages for Celery or a caller-provided handler."""
    log = logging.getLogger('eddn')
    timeout = settings.EDDN_TIMEOUT
    rely = settings.EDDN_RELY
    authori_softwers = settings.AUTHORI_SED_SOFTWARS

    _agent: Optional[User] = None

    def __init__(
        self,
        relay: Optional[str] = None,
        timeout: Optional[int] = None,
        authorized_software: Optional[list[str]] = None,
    ) -> None:
        if relay is not None:
            self.rely = relay
        if timeout is not None:
            self.timeout = timeout
        if authorized_software is not None:
            self.authori_softwers = authorized_software

    @property
    def agent(self) -> User:
        """
        restituisce l'utente utilizzato per inviare il datto
        """
        if self._agent is None:
            self._agent = authenticate(
                username=settings.EDDN_USER_NAME_AGENT,
                password=settings.EDDN_USER_PASSWORD_AGENT
            )
            if self._agent is None:
                raise RuntimeError("Unable to authenticate the EDDN agent")
        return self._agent

    def create_subscriber(self, context: Optional[zmq.Context] = None) -> zmq.Socket:
        """Create a connected subscriber; callers own the socket and context."""
        owns_context = context is None
        if context is None:
            context = zmq.Context()
        try:
            subscriber = context.socket(zmq.SUB)
        except zmq.ZMQError:
            if owns_context:
                context.term()
            raise
        try:
            subscriber.setsockopt(zmq.SUBSCRIBE, b"")
            subscriber.setsockopt(zmq.RCVTIMEO, self.timeout)
            subscriber.connect(self.rely)
        except zmq.ZMQError:
            subscriber.close(0)
            if owns_context:
                context.term()
            raise
        return subscriber

    def decode_message(self, compressed: bytes) -> dict:
        """Decompress and decode a JSON object from the relay."""
        decompressed = zlib.decompress(compressed)
        data = json.loads(decompressed)
        if not isinstance(data, dict):
            raise ValueError("EDDN message must be a JSON object")
        return data

    def receive_message(self, subscriber: zmq.Socket) -> IncomingData:
        """Receive and wrap one EDDN message."""
        compressed = subscriber.recv()
        data = self.decode_message(compressed)
        return IncomingData(data=data, source="eddn")

    def iter_messages(self, subscriber: Optional[zmq.Socket] = None) -> Iterator[IncomingData]:
        """Yield messages until timeout; close only resources created here."""
        context = None
        try:
            if subscriber is None:
                context = zmq.Context()
                subscriber = self.create_subscriber(context)
            while True:
                try:
                    instance = self.receive_message(subscriber)
                except zmq.Again:
                    return
                except (zlib.error, ValueError):
                    self.log.warning("Invalid EDDN message from %s", self.rely, exc_info=True)
                    continue
                self.log.debug(
                    "Received and decompressed message",
                    extra={
                        "istance_id": instance.guid,
                        "istance_source": instance.source,
                        "istance": instance,
                    },
                )
                yield instance
        finally:
            if context is not None:
                if subscriber is not None:
                    subscriber.close(0)
                context.term()

    def is_authorized_software(self, instance: IncomingData) -> bool:
        header = instance.data.get("header", {})
        if not isinstance(header, dict):
            self.log.warning("Invalid EDDN header", extra={"istance_id": instance.guid})
            return False
        return header.get("softwareName") in self.authori_softwers

    def process_message(self, instance: IncomingData) -> bool:
        if not self.is_authorized_software(instance):
            return False

        self.log.info(
            "Send message to worker",
            extra={"istance_id": instance.guid, "istance_source": instance.source},
        )
        AnalystTasck().apply_async(
            kwargs={"istance": instance, "agent": self.agent},
            queue="ed_dbsync",
        )
        return True

    def connect(self, handler: Optional[Callable[[IncomingData], object]] = None) -> None:
        """Continuously reconnect and dispatch messages until interrupted.

        By default, authorized messages go to Celery. A handler receives every
        decoded message instead, and its exceptions propagate to the caller.
        """
        self.log.info("Create a Socket associated with this Context")
        context = zmq.Context()
        try:
            while True:
                try:
                    subscriber = self.create_subscriber(context)
                except zmq.ZMQError:
                    self.log.exception("Failed to connect to EDDN relay %s", self.rely)
                    time.sleep(1)
                    continue
                try:
                    messages = self.iter_messages(subscriber)
                    while True:
                        try:
                            instance = next(messages)
                        except StopIteration:
                            self.log.warning("EDDN relay %s timed out", self.rely)
                            break
                        except zmq.ZMQError:
                            self.log.exception("Failed to receive from EDDN relay %s", self.rely)
                            break
                        if handler is None:
                            self.process_message(instance)
                        else:
                            handler(instance)
                finally:
                    subscriber.close(0)
                time.sleep(1)
        finally:
            context.term()

    def receive(
        self, subscriber: zmq.Socket, handler: Optional[Callable[[IncomingData], object]] = None
    ) -> None:
        """Dispatch messages from a caller-owned subscriber until timeout."""
        for instance in self.iter_messages(subscriber):
            if handler is None:
                self.process_message(instance)
            else:
                handler(instance)
