# Sonar Architecture

Sonar is designed as a modern, decoupled CLI application using clean architecture principles.

## Module Layout

1. **`bootstrap.py`**: The entry point. Wires the DI, imports commands, and catches top-level exceptions.
2. **`console/`**: The presentation layer (Click). Responsible only for reading CLI arguments and delegating to services.
3. **`settings/`**: Configuration management using `pydantic-settings`. Merges TOML, ENV, and Flags.
4. **`schema/`**: Pure data models (`Pydantic v2`). No behavior, just validation and API contract representation.
5. **`gateway/`**: The HTTP transport layer (`httpx`). Handles serialization, sending, receiving, and deserialization. Contains all retry logic.
6. **`rendering/`**: Output formatting (`Rich`). Strategy pattern based on requested output format.
7. **`faults/`**: Centralized exception hierarchy.
8. **`journal/`**: Structured logging.

## Design Decisions

- **Pydantic**: Used for both schema validation and settings management, providing strong typing and autocompletion.
- **httpx**: Used for synchronous connections. Connection pooling and timeouts are configured explicitly.
- **Rich**: Used exclusively for UI, including error messages, to ensure a consistent look and feel.
