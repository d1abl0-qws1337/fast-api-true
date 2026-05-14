import json
from datetime import datetime, timezone
from loguru import logger
from aiokafka import AIOKafkaProducer


class KafkaLogProducer:
    def __init__(self, bootstrap_servers: str, topic: str = "system-logs"):
        self._bootstrap_servers = bootstrap_servers
        self._topic = topic
        self._producer: AIOKafkaProducer | None = None

    async def start(self) -> None:
        self._producer = AIOKafkaProducer(
            bootstrap_servers=self._bootstrap_servers,
            value_serializer=lambda v: json.dumps(v, ensure_ascii=False).encode("utf-8"),
        )
        await self._producer.start()
        logger.info(f"Kafka producer started: {self._bootstrap_servers}")

    async def stop(self) -> None:
        if self._producer:
            await self._producer.stop()
            logger.info("Kafka producer stopped")

    async def send_log(self, event_type: str, payload: dict) -> None:
        if not self._producer:
            return

        message = {
            "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "payload": payload,
        }

        await self._producer.send_and_wait(self._topic, message)
