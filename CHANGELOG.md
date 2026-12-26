# Changelog

All notable changes to this project are documented here.

## [Unreleased]

## [0.0.8] - Contracts for the clock of the screens, audio processing, listening and paired phones

- Project manifest: maturity `functional` and evidence `simulator`, shown by the README files and the banner. Tried with automated tests and simulation, not on real hardware.
- Server contract: the clock of the screens has a selectable source: internet time or the time of the computer, which is given also when the system has not synchronised it (`computer_utc_ms`, `computer_synced`).
- Contract of the clock of the screens: `GET` and `POST /api/v1/time` and `GET /api/v1/time/zones`.
- Contract of `/api/audio`: meters and listening at chosen points of the audio path.
- Audio processor: catalog of the stages and settings that exist (the FM processor of SYNWAVE-BROADCAST and the DAB loudness leveller of SYNWAVE-MUX, `schemas/catalog/processor.json`, names in eight languages), the routes `/api/processor` and the `meters` messages of `/ws`. Off as shipped; it works over a simulated signal.
- Contract of the phones paired with the screen (`docs/PHONE_LINK.md`, with fixed test values): the encrypted channel between a phone and the computer of the equipment, carried by the screen over its Wi-Fi and USB cable. Off as shipped. Tests on a computer only.
- Contract of the routes outside `/api/v1`: the single programme grid (`/api/grid`), continuity, the recorder, the black box and the roles (`/api/admin/roles`).
- `GET /api/v1/clock` says `time_quality`: `SYNCED`, `HOLDOVER` or `UNSYNCED`.
- Contract of the audio sources of the DAB chain: a backup input, `test:` signals, a stereo alarm and packet data sources, each only with a chain service that lists it in `source_fields`, and all off unless named.

## [0.0.7] - Contracts for the equipment profile, emergency warning, broadcast status and RDS2

- Server contract: the preference `rds_profile` also takes `rds2`, which shows everything `complete` shows and the plan of the RDS2 carriers. Only a view. Consumers that copy the contracts need to sync.
- Catalog of faults: 606 `NODE_ALARM_UNKNOWN`, the warning for an alarm of a node whose number is not in the catalog of the bus; `synwave_core.can.fault_of_alarm` says which fault each number raises. Consumers need to sync the contracts.
- Server contract: `GET /api/v1/clock`, the time reference and the used tuning range of the OCXO with the date it is expected to run out. Simulation. Consumers that copy the contracts need to sync.
- Contract of the routes outside `/api/v1`: `GET /api/broadcast` also carries `supervision`, which the server already answers.
- Fixed: the contract of the emergency warning no longer says that it always ends with a restart of the server; with `ews.resume` on, a warning with time left comes back.
- The administrator has the permission `programme` from the factory, so that it can launch and end the emergency warning. A list of roles set by an installation is not changed. Consumers that copy the contracts need to sync.
- Contract of the equipment profile: what a unit is for (FM, DAB or both), its DAC module and its power model, with the functions, outputs and setting groups each gives (`synwave_core.equipment`, `schemas/catalog/equipment.json` and shared cases). Until the factory fixes one, every function is available.
- Server contract: `GET` and `POST /api/v1/equipment` (action `equipment.set`) and the permission `factory`, which no role holds as shipped. Consumers that copy the shared lists need to sync.
- Contract of SYNWAVE-SERVER: `rds2` of the RDS settings (the plan of the additional carriers of RDS2) and of the RDS answer. Off as shipped, simulation only.
- Contract of `GET /api/broadcast`, the status of SYNWAVE-BROADCAST as the server shows it.
- Contract of the emergency warning (EWS): `GET` and `POST /api/v1/ews`, with the actions `ews.start` and `ews.stop`, a confirmation and the permission to change the programme.
- The language of the day and month names of RDS takes ten more European languages (`station_language`).

- Contract of the routes of the server outside `/api/v1` (`openapi/synwave-screens.yaml`): level meters and their event stream, multiplex status, EDI reception and its switches, level calibration of the RF analyzer and pairing by QR, with permissions, statuses and bodies, and contract tests. It describes what the server already answers; `synwave-server.yaml` does not change, so nothing has to be synced.
- Fixed: a time that is not a number no longer lets a unit resume, take over or go back by itself; no clock leaves no time without a reference; a reading that is not a number never clears nor raises an alarm; a whole number of hundreds of digits is refused as a setting or limit; a number too large for the frame header or for a field of the bus, and a missing field of the bus, are refused with the usual error.
- README files and architecture page (eight languages) brought up to date with what is merged.

## [0.0.6] - Contracts for several outputs, RDS, DAB network and RF analyzer alarms

- Several outputs at once: `schemas/catalog/outputs.json` (8 FM and 4 DAB outputs; names and ports of the DAB chain service of each multiplex, the first one unchanged), `synwave_core.outputs` with the choice of cores for the programs of a chain (the fast ones on a machine with two kinds, off or a list), and the cases every implementation reproduces.
- Server contract: `GET /api/v1/outputs` (every FM and DAB output), `channel` in `GET /api/v1/dab/multiplex` and in the parameters of `multiplex.apply` and `multiplex.revert`, and `chains` in the DAB telemetry. All optional; a client of one multiplex works as before. Consumers that copy the contracts need to sync.
- Catalog of faults: 806 to 812, the alarms of the limits of the RF analyzer (FM mask, modulation error ratio, echo beyond the guard interval, deviation, pilot, frequency and transmitter identification); warnings that change nothing. Consumers need to sync the contracts.
- README (eight languages) and architecture page: what the repository does today and the current number of automated tests.
- CI: a push starts the workflow only on `main`, so a pull request is checked once.
- Server contract: `multiplex.apply` also takes `network` (`ChainNetworkSettings`: ZeroMQ encoder inputs, live changes, further EDI destinations), alone or with `multiplex`; `DabMultiplexView` carries `takes_network` and the DAB chain of the telemetry carries `network`. Consumers that copy the contracts need to sync.
- Server contract: the DAB chain of `GET /api/v1/telemetry/dab` may carry `destinations` (further EDI destinations), `multiplex_updates`, `multiplex_refused`, the audio levels of a ZeroMQ encoder in each sub-channel, and the input state `disabled`. All optional to read; consumers that copy the contracts need to sync.
- Settings catalogue: the factory value of `system.history_days` is 1 (24 hours) instead of 30.
- Server contract: the RDS settings describe the ways of showing the station name, messages in turns, timed messages, group sequence, injection level and presets; `Rds` names what cannot be sent yet, and the preferences gain `rds_profile`. All optional.
- Server contract: `GET /api/v1/analyzer/waterfall` takes the optional query parameters `rows` (1 to 600) and `cols` (1 to 16384) for a smaller answer that keeps the peaks, and answers `INVALID_SCHEMA` (400) outside them. Consumers that copy the contracts need to sync.
- Server contract: `Me` may carry `equipment_settings`: a PIN session of the screen has no `configure` and writes only the settings of the equipment.
- Server contract: `GET` and `POST /api/v1/dab/multiplex` (action `multiplex.apply`, permission `configure`) and `POST /api/v1/dab/multiplex/revert` (`multiplex.revert`): a multiplex configuration is applied to the DAB chain service of the same computer and can be taken back. Simulation; off unless set up. Consumers that copy the contracts need to sync.
- Definitions of the link to the FPGA in one file (`schemas/catalog/frame.json`): frame of 40 bytes of header with CRC-32C, message types, result codes, block descriptor, channel states and causes. From it come a C++ header, a SystemVerilog package and `docs/FRAME.md`. `synwave_core.frame` reads and writes frames, with 29 shared cases in `frame-cases.json` (also as text in `schemas/generated/frame-vectors.txt`). A design checked on a host; nothing has run on hardware. Consumers need to copy the generated files.
- Contract of the output level ceiling: lowering it now needs the permission `level_ceiling` too, and arming is refused with `no_level_ceiling` while none is set, unless the server is told not to require one.
- Server contract: `transmitter/arm-request` and `activate-request` may answer `CLOCK_NOT_READY` or `REFERENCE_REQUIRED` (423), and the settings routes `RF_PLAN_CONFLICT` (422). The codes no route answers yet are listed with their reason (`x-synwave-reserved-codes`), and a test fails when a code is in neither place. The events of a boot are numbered from 1, so `sequence=0` asks for all of them. No list of codes changes.
- Permission `level_ceiling` (administrator) and the routes `GET` and `POST /api/v1/transmitter/level-ceiling` (action `ceiling.set`): the stored ceiling of the output level. Lowering it needs only `inhibit`; raising it needs `level_ceiling` and a confirmation; both only with the RF off. Consumers that copy the shared lists need to sync.
- Server contract: `GET /api/v1/telemetry` may also carry `supervisor` (`SupervisorService`): service USB, front LEDs, fan test, whether the fan record is saved and the notices of the simulated supervisor, each null when unknown. No new route. Consumers that copy the contracts need to sync.
- API: `POST /api/v1/clock/holdover/renew` (action `holdover.renew`, permission `arm`). A person renews the time without a time reference, for FM only and with a confirmation; it arms and starts nothing.

## [0.0.5] - Analyzer, notification, transmit and plant contracts

- Server contract: `GET /api/v1/telemetry/dab` may also carry `chain`, the state of the DAB chain service of the same computer (`DabChain`; simulation). No new route. Consumers that copy the contracts need to sync.
- Catalog of quantities 1.2: temperature of the heatsink base, running hours of each fan, loads switched off to save power and the stored ceiling of the output level; catalog of faults: 205 `PWR_LOAD_SHED` and 304 `FAN_CHANGE_DUE` (warnings that change nothing). Nothing measures or applies them yet. Consumers need to sync the contracts.
- Permissions `arm` and `transmit` (operator), and the routes `transmitter/arm-request`, `transmitter/activate-request` and `transmitter/stop` of the server contract, with what was asked and what a reading confirmed. Arming is towards the simulated supervisor only and off by default; nothing is transmitted.
- Protocol of the bus 1.1: operations, states and results of the update of a node (names in eight languages), signed image header, record of the fault log, pages of `INFO` and host flag 2 (equipment in service). Consumers need to sync the contracts.
- README (eight languages): the number of automated tests.
- Server contract: the check before putting the unit to work (`GET /api/v1/preflight`), the report of a month (`GET /api/v1/reports/monthly`) and the preferences of each user (`GET` and `POST /api/v1/preferences`). Consumers that copy the contracts need to sync.
- Protocol of the bus of the module controllers (`schemas/catalog/can.json` 1.0): identifiers, messages, addresses, orders, alarms, node and address states with names in eight languages, with shared frames in `can-cases.json` and `synwave_core.can`. A draft tried with no bus. Consumers need to sync the contracts.
- Server contract: the channels that tell of alarms (`GET /api/v1/notifications`) and a test notice (`POST /api/v1/notifications/test`). Consumers that copy the contracts need to sync.
- Server contract: the RF analyzer, read only (`GET /api/v1/analyzer`, `/spectrum`, `/waterfall`, `/fm`, `/dab`), and the fault 805 `DAB_MASK_EXCEEDED` (a warning; it changes nothing). Consumers that copy the contracts need to sync.
- DAB multiplex: `multiplex-config` and `synwave_core.multiplex` now take `protection` (`eep-a`, the value when absent, `eep-b` or `uep`, with level 5 only for `uep`), compute the capacity units of the three after ETSI EN 300 401, and refuse DAB+ audio with `uep` and DAB audio with equal protection at the bit rates of unequal protection, as SYNWAVE-MUX does. A multiplex that gave DAB (not DAB+) audio equal protection at one of those bit rates is no longer accepted. The bit rate reaches 1824 kbit/s (set B), also in `dab-telemetry`. Shared cases in `schemas/catalog/multiplex-cases.json`. Consumers need to sync the contracts.
- Server contract: read and write of the settings (`/api/v1/settings`, its catalog and the way back). Consumers that copy the contracts need to sync.
- Server contract: history of the readings (`GET /api/v1/history`) and its CSV export (`/api/v1/history/export`). Consumers that copy the contracts need to sync.
- State machine and numbered catalog of faults (`schemas/catalog/states.json` and `faults.json` 1.0, names in eight languages): the thirteen canonical states with their transitions and reasons, and each fault with its number, code, severity, effect and related quantity. `synwave_core.machine` and `synwave_core.faults` read them, with shared cases in `state-cases.json`. No event of a fault arms or starts emission. A design, not validated on hardware. Consumers need to sync the contracts.
- The project manifest and the texts of the README files (eight languages) describe what the repository does today in place of calling it a skeleton.
- Server contract: live readings. `GET /api/v1/telemetry/fm`, `/dab` and `/catalog` give the FM and DAB snapshots and the catalog of quantities; the `telemetry` message of the WebSocket also carries `fm` and `dab`; the simulator has four more faults (`over_temperature`, `fan_failure`, `psu_failure`, `high_vswr`). Consumers that copy the contracts need to sync.
- Model of what can be changed (`schemas/catalog/settings.json` 1.0, names in eight languages): every setting with type, range, factory value, permission and whether it may change while emitting or only with RF off. `synwave_core.settings` checks a change as a whole and goes back to the values before, with shared cases in `settings-cases.json`. No setting turns RF on. The DAB multiplex has its own schema (`multiplex-config`), with the capacity and the rules in `synwave_core.multiplex`. Consumers need to sync the contracts.
- FM and DAB telemetry snapshots (`fm-telemetry` and `dab-telemetry` schemas 1.0): audio levels, pre-emphasis, multiplex signal, pilot, RDS, ensemble, sub-channels, services, FIC, MSC, ETI, EDI, TIST and error counters, each with its `origin`. `synwave_core.broadcast_telemetry` checks what a schema cannot say. The catalog of quantities is now 1.1 with the FM and DAB numbers. Consumers need to sync the contracts.
- Catalog of the quantities of the equipment (`schemas/catalog/quantities.json`, version 1.0, names in eight languages): power, standing wave ratio, voltages, currents, consumption, temperatures, fans, frequency and reference, with unit, range, provisional limits, hysteresis and delays. `synwave_core.quantities` builds readings and watches the limits, with shared cases in `schemas/catalog/alarm-cases.json`. Consumers need to sync the contracts.
- Telemetry reading: new optional fields `origin` (`HARDWARE` or `SIMULATED`; anything that does not say `HARDWARE` is not a real reading) and `instance`. The schema checker now also knows `items` and `maximum`.
- README (eight languages): the quick facts give the number of automated tests. The list of repositories includes SYNWAVE-IOS.

## [0.0.4] - Single lists of states, codes and permissions

### Added

- Single list of permissions and their default roles (`synwave_core.permissions`, `permissions` in `model.json`) and the canonical states in the shared model.
- The lists of states, codes and permissions written as TypeScript, Python and C++ in `schemas/generated/`, for the other repositories to copy instead of keeping their own. Consumers that copy the contracts need to sync.
- API code `LICENSE_DENIED` (403), and the server contract now lists every code of the single list of answers.

### Changed

- README (eight languages) brought up to date from the shared sources: what is here today and the features row of the status table now say what is in the repository.

### Added

- Server contract: programs (`/api/v1/programs`, their source and emergency file), content streams (`/api/v1/streams`) and network input modules (`/api/v1/input-modules`), with the permission `administer`. A simulated model; no route of it touches the transmitter. Consumers that copy the contracts need to sync.
- Server contract: `GET /api/v1/audit/export`, the capabilities of the unit (`arm`, modes, DAC module, carrier maxima, PA, analyzer, pair, input modules and services) and `canonical_state` and `reason` in the transmitter view.

### Added

- Single list of the answers of the API (`synwave_core.responses`, `responses` in `model.json`): outcome, progress of an operation, error codes with their HTTP status and retry rule, the reading of each hardware and software code as an API code and the order in which refusals are named. Host model only.
- Role `auditor`, and in the server contract the check of the audit hash chain (`/api/v1/audit/verify`) with `prev_hash` and `hash` in each entry; `/api/v1/me` answers every role. Consumers that copy the contracts need to sync.
- Transmit condition `SIGNAL_READY`, asked for to arm and to start and not while emitting. Consumers that copy the contracts need to sync.
- Version of the MQTT contract (`contract`, now `1.0`) in the retained status and in the last will of the server, with its rule: a reader accepts any minor version of the major it knows. Consumers that copy the contracts need to sync.
- OpenAPI contract of the RDS data of the server (`/api/v1/rds`, its settings and its traffic announcement). No route of it touches the transmitter.
- Rules of a single frequency network site (`synwave_core.sfn`): frequency reference, time reference and frames in time are asked for separately to arm, and the holdover limits stop an armed site. New figure `sfn_resync_frames` in the private timing file; without it nothing is synchronised. Host model only; no contract changes.

## [0.0.3] - Time reference, local lock and programme contracts, variant rules and fuzz tests

### Added

- OpenAPI contract of the programme timetable of the server (`/api/v1/programme`, its timetable, preview, override and release) and the permission `programme`. No route of it touches the transmitter.

### Added

- The transmitter of the API (OpenAPI and AsyncAPI) may carry the time reference with its holdover (`reference`) and the "local only" lock (`local_only`), and the simulator the faults `reference_lost` and `local_only`. Consumers that copy the contracts need to sync.
- Reference and holdover rules (`synwave_core.reference`): DAB and single frequency networks need an external reference to arm, emission without one is limited in time and frequency error, the count outlives a restart and only a person renews it, for FM. New transmit condition `REFERENCE_OK` and causes `REFERENCE_REQUIRED` and `HOLDOVER_LIMIT`. Host model only.
- Refusals of the two emissions that could start without a person (`synwave_core.autonomy`): resuming after a power cut and the takeover and return of a standby unit, with the "local only" lock and the list of what a standby unit never copies. Host model only; nothing arms.
- Times and limits of those rules read from a private file (`SYNWAVE_TIMING_FILE`, `synwave_core.timing`); a missing figure permits nothing.
- Tests of damaged message envelopes from a fixed seed, and documentation of the tests (`docs/TESTING.md`).
- Canonical transmitter states and how the operating states read in them (`synwave_core.canonical`, `canonical-states.json`), added without changing any value sent on the wire; host tests only.
- Variant rules (`synwave_core.variants`, `variants.json`): the DAC module that was read, whether its profile allows FM and DAB at once, channel maxima and an exact-row power table of the PA; a missing figure refuses. The figures of a unit are not in the repository: they are read from a private file (`SYNWAVE_VARIANTS_FILE`), and those of the tests and conformance cases are invented. Host model only; the server does not call it yet.

### Changed

- README (eight languages) and architecture page brought up to date from the shared sources: the contracts tell a request to mute RF from a confirmed mute.
- The server contracts tell a mute request from a confirmed mute: `POST /api/v1/rf/inhibit` answers 202, and the transmitter view carries `mute_request` with `REQUESTED`, `CONFIRMED` (only from a mute reading) or `UNCONFIRMED` (deadline passed or the reading lost).
- A mute is confirmed only when three readings agree (FPGA command, inhibit circuit permit feedback, RF detector): `mute_confirmation` in the model, its full table in `model.json`, `mute_feedback` in the transmitter view and the simulator faults `mute_command_lost` and `rf_permit_stuck`.

## [0.0.2] - First release

### Added

- Manual package build (`package-build.yml`, started by hand): the Python wheel and source archive, with `SHA256SUMS` and a build-provenance attestation. The files are not signed and no release is published by it.
- Error codes, message envelope check and subsystem health states.
- Configuration transactions: idempotency, discard on interruption, commit guard and readback.
- Transmitter states, RF condition from the mute feedback and the software transmit permission with freshness.
- Profile life cycle and validation results; alarms, event severities and detection of missed events.
- JSON schemas for the envelope, configuration transaction, event, alarm, command and command answer, with a checker without dependencies.
- Conformance documents and the exported model (`schemas/conformance/`), and the contracts document (`docs/CONTRACTS.md`).
- The OpenAPI contract of the server (`openapi/synwave-server.yaml`) now describes every route of `/api/v1` with its method, permission, command action and target, request and answer schemas, the answer envelope, the error catalogue (`code`, `retryable`, `details`), bearer authentication and the safety rules: nothing arms or transmits, a commit needs every interlock guard and a mute request is never refused for the state of the server.
- Tests that read the OpenAPI contract (with a reader for the small YAML subset it uses): every reference resolves, every route names its permission and failures, the enums equal the exported model, the error catalogue is consistent and no route arms or transmits.
- The AsyncAPI contract of the server messages (`openapi/synwave-server-async.yaml`): the WebSocket `/ws` (status, token, snapshot, event and telemetry messages) and the four MQTT topics with their quality of service and retention. The server receives nothing but the token; nothing arms or transmits.
- Tests of the AsyncAPI contract: references resolve, the topics, the message types and the enums are those of the model, the server receives only the token and no name suggests arming or transmitting.
- Tests of the limits of the contracts (`tests/test_limits.py`): which routes may answer too large (413) or malformed (400) and which cannot, that only the mute request is never rate limited, the single success status and the 423 and 503 statuses where the cause can pass, that every status of the error catalogue is answered by some route, the 1 to 64 bounds of the settings and the length of the transaction identifier agree with their text, counters cannot be negative, no text of a schema may be empty, only the envelope accepts extra properties, and the error codes are unique, named after their value and refuse an unknown one.
- A second round of gap tests (`tests/test_gaps.py`): exact bounds of the schema checker, booleans that are not numbers, values that are not objects, the order of the envelope answers, freshness at its limits, the commit guards and the transaction log, alarm edges, and the final line break of every text file.

### Changed

- READMEs regenerated from the shared source.
- The OpenAPI description now points to the AsyncAPI file for the WebSocket and the MQTT topics.
- The name and e-mail of the author are now in the file headers and in an author section of the README in the eight languages.
- Alarm and event severities are INFO, WARNING, ERROR and CRITICAL; ERROR replaces MAJOR.
- README (eight languages): what the repository holds today.
- The contracts document states the severities and roles, and what is defined together with the server.
- Configuration transaction states are now CREATED, STAGED, VALIDATED, PREPARED, COMMITTED and COMPLETE, with REJECTED, ABORTED, EXPIRED and ROLLBACK_REQUIRED. COMMIT_REQUESTED is gone.
- The telemetry schema identifies a reading by `schema_version`, `metric_id` and `source_id`, replacing `source` and `name`; `age_ms` is optional and a VALID reading must carry a value.
- README (eight languages): SYNWAVE-UPDATER added to the related repositories.
- The workflows use the newer pinned versions of the actions they call.

### Fixed

- The schema checker took NaN and infinity for numbers, so a telemetry reading of quality VALID could carry one; they are refused now.
- An envelope whose protocol major version is a boolean is answered with BAD_SCHEMA, not BAD_VERSION.
- A transmit condition whose age or freshness limit is infinite, NaN or a boolean never counts as fresh (an infinite limit used to accept an infinite age).

## [0.0.1]

- Repository skeleton: Python package with telemetry quality states, configuration transaction states and roles; telemetry JSON schema; first OpenAPI file; tests.
