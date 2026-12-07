"""Client repository implementations across storage backends."""

from src.domain.client import Client
from src.repository.base import (
    BinaryFileRepository,
    MemoryRepository,
    TextFileRepository,
)


def _client_id(client: Client) -> int:
    return client.client_id


def _client_matches(client: Client, needle: str) -> bool:
    return needle in str(client.client_id).lower() or needle in client.name.lower()


def _serialize_client_line(client: Client) -> str:
    return f"{client.client_id};{client.name}"


def _deserialize_client_line(line: str) -> Client:
    client_id, name = line.split(";", 1)
    return Client(int(client_id), name)


class ClientMemoryRepository(MemoryRepository[Client]):
    def __init__(self) -> None:
        super().__init__(id_getter=_client_id, matcher=_client_matches, entity_name="Client")


class ClientTextFileRepository(TextFileRepository[Client]):
    def __init__(self, file_path: str) -> None:
        super().__init__(
            file_path=file_path,
            id_getter=_client_id,
            matcher=_client_matches,
            serializer=_serialize_client_line,
            deserializer=_deserialize_client_line,
            entity_name="Client",
        )


class ClientBinaryFileRepository(BinaryFileRepository[Client]):
    def __init__(self, file_path: str) -> None:
        super().__init__(
            file_path=file_path,
            id_getter=_client_id,
            matcher=_client_matches,
            entity_name="Client",
        )
