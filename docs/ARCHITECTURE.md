# SYNWAVE-CORE architecture

The shared model of SYNWAVE: the contracts and definitions the other repositories build on.

It depends on no other repository. The server, the services and the clients take their message shapes and state names from here, so they agree on one model.

Flow: Schemas (JSON Schema) -> SYNWAVE-CORE (model and checks) -> Server and services (consumers).

## Today

A Python package without dependencies with the shared model: telemetry quality, error codes, message envelope, configuration transaction, transmitter states and transmit permission, profile validation, alarms and events. It comes with JSON schemas, conformance documents for any language, the OpenAPI contract of every route of the server and the AsyncAPI contract of its WebSocket and MQTT messages, and tests that read both contracts. The contracts are a draft, described in `docs/CONTRACTS.md`. They tell a request to mute RF (requested, confirmed or not confirmed) from a confirmed mute, which needs three readings that agree. It also describes the programme timetable of the server (none of its routes touches the transmitter), the variant and power table rules, the rules of the external time reference and its holdover, and the refusals of an automatic resume after a power cut or of a standby takeover. All of it is tried on a host only. It also has the rules of a single frequency network site, as a host model.

The contracts also cover the RDS editor and its timetable, applying a multiplex with its network inputs and outputs to the DAB chain, and the definitions of the link to the FPGA (a frame format with CRC, in C++, SystemVerilog and Python). Checked on a host only.

The contracts also cover the equipment profile fixed by the factory, the emergency warning and the plan of the RDS2 carriers.

![Architecture](../images/architecture.svg)
