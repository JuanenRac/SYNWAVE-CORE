# SYNWAVE-CORE architecture

The shared model of SYNWAVE: the contracts and definitions the other repositories build on.

It depends on no other repository. The server, the services and the clients take their message shapes and state names from here, so they agree on one model.

Flow: Schemas (JSON Schema) -> SYNWAVE-CORE (model and checks) -> Server and services (consumers).

## Today

A small Python package with the telemetry quality states and the configuration transaction states, a JSON schema and a first OpenAPI file, with tests.

![Architecture](../images/architecture.svg)
