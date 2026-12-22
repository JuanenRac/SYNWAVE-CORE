# SYNWAVE-CORE architecture

The shared model of SYNWAVE: the contracts and definitions the other repositories build on.

It depends on no other repository. The server, the services and the clients take their message shapes and state names from here, so they agree on one model.

Flow: Schemas (JSON Schema) -> SYNWAVE-CORE (model and checks) -> Server and services (consumers).

## Today

A Python package without dependencies with the shared model: telemetry quality, error codes, message envelope, configuration transaction, transmitter states and transmit permission, profile validation, alarms and events. It comes with JSON schemas, conformance documents for any language, the OpenAPI contract of every route of the server and the AsyncAPI contract of its WebSocket and MQTT messages, and tests that read both contracts. The contracts are a draft, described in `docs/CONTRACTS.md`. They tell a request to mute RF (requested, confirmed or not confirmed) from a confirmed mute, which needs three readings that agree.

![Architecture](../images/architecture.svg)
