# SYNWAVE-CORE contracts

**Draft.** These contracts describe the intended behaviour of SYNWAVE. They are not a frozen interface and nothing has run on SYNWAVE hardware.

The schemas are in [schemas](../schemas), documents that every implementation must accept or refuse are in [schemas/conformance](../schemas/conformance), and
[model.json](../schemas/conformance/model.json) lists every value and transition for consumers in other languages.
The Python package reads the schemas from a checkout of this repository; an installed package alone does not carry them.

| Contract | Schema | Python module | Rule that matters |
|---|---|---|---|
| Telemetry reading | `telemetry` | `states` | A missing, old or faulty reading is never zero and never good. |
| Message envelope | `envelope` | `envelope` | An unknown major version or an older boot is refused. |
| Configuration transaction | `config-transaction` | `transactions` | Complete only after a matching readback; it never arms. |
| Transmitter state | none yet | `transmitter` | Only `READY_MUTED` reaches `TX_ACTIVE`; a restart never resumes. |
| Transmit permission | none yet | `transmitter` | Every condition fresh and true; unknown counts as false. |
| Profile and validation report | none yet | `profiles` | A block or a rule without evaluation does not pass. |
| State machine | `state-machine` | `machine` | An event that is not listed changes nothing. |
| Catalog of faults | `fault-catalog` | `faults` | No fault arms or starts emission. |
| Alarm and event | `alarm`, `event` | `alarms` | Acknowledging does not clear; a gap in the sequence asks for a snapshot. |
| Command and first answer | `command`, `command-result` | none | Each command has an identifier of its own. |

## Server API

[synwave-server.yaml](../openapi/synwave-server.yaml) is the contract of `/api/v1` and [synwave-server-async.yaml](../openapi/synwave-server-async.yaml) that of the WebSocket and MQTT.
[synwave-screens.yaml](../openapi/synwave-screens.yaml) is that of the routes of the server outside `/api/v1`: level meters, multiplex status, EDI reception,
level calibration, pairing, the single programme grid, continuity, the recorder, the black box, the roles, the audio processor and the points of the audio path (meters and listening). Their bodies are plain objects, not commands.

[processor.json](../schemas/catalog/processor.json) lists the stages and settings of the audio processor, names in eight languages: those of the FM processor of SYNWAVE-BROADCAST (`synwave-fm`) and the DAB loudness leveller of SYNWAVE-MUX, which has none. The FM processor of the multiplexer (`synwave-signal-fm`) is a different one and is not listed. Keys are those of the configuration file of `synwave-fm`.

## Quantities

[quantities.json](../schemas/catalog/quantities.json) is the single list of what the equipment measures: identifier, name in eight languages, unit,
type, range, instances (amplifier module, supply, fan, rail or channel), whether it is read by a sensor, computed or reported, limits, hysteresis,
delays, sample period and the age after which it is stale. `catalog_version` changes the minor number when something is added and the major one
when a reader could not follow. Its schema is `quantity-catalog`.

A reading is a `telemetry` document whose `metric_id` is the identifier of the catalog, with `instance` when there are several and `origin`.
**Only `origin: "HARDWARE"` is a real reading.** A simulated one, or one without origin, is always shown as simulated. A value that is not
valid is null, never zero; outside the range it is `OUT_OF_RANGE`.

The limits are provisional monitoring defaults, not validated on any hardware, and an installation may replace them. They are not protections.
A level is raised after it has held for `raise_delay_ms` and lowered after `clear_delay_ms`; leaving it needs the value to come back by the
hysteresis; a reading that is not valid changes nothing. Every implementation reproduces
[alarm-cases.json](../schemas/catalog/alarm-cases.json). `low_*` is crossed below the limit and `high_*` above it.

## FM and DAB snapshots

A snapshot is the whole state of one channel at a moment: [fm-telemetry](../schemas/fm-telemetry.schema.json) and
[dab-telemetry](../schemas/dab-telemetry.schema.json), version `1.0`. Every snapshot says its `origin` and `quality`; a figure that is not known
is null, never zero, and a snapshot that is not `HARDWARE` is shown as simulated. The valid documents under `schemas/conformance` are examples.

FM: frequency, audio input levels and silence, pre-emphasis (0, 50 or 75 microseconds), stereo, peak deviation, multiplex power, pilot and RDS
deviation, an optional spectrum (`start_hz`, `step_hz`, `level_db`) and the RDS data as sent.

DAB (transmission mode I): ensemble, capacity (864 CU), sub-channels and services, FIC and MSC counters, ETI (frames of 6144 bytes, FCT 0 to
249, FP 0 to 7), EDI, TIST (ticks of 1/16.384 MHz; the value 16777215 that means "no time stamp" is written as null) and error counters.
`synwave_core.broadcast_telemetry.dab_problems` also refuses overlapping sub-channels, a capacity that does not add up and a service that names
a sub-channel that does not exist.

## Several outputs at once

[outputs.json](../schemas/catalog/outputs.json) says how many outputs run at once (8 FM and 4 DAB) and where the DAB chain service of each multiplex
lives. Channel N of the settings (`dab.N.*`) and of the telemetry is the multiplex of chain N. Chain 1 keeps the names and ports a single multiplex
always had; chains 2 to 4 have their own settings file, unit, folders and ports. The programs of a chain may be kept on some cores: `auto` takes the fast
ones of a machine with two kinds of core, `off` and a list such as `4-7` are the other values. Every implementation reproduces
[outputs-cases.json](../schemas/catalog/outputs-cases.json). Software on a computer: no board has been tried.

## State machine and faults

[states.json](../schemas/catalog/states.json) gives the canonical states, the reasons shown next to them and the allowed transitions
(`from`, `event`, `to`); an event that is not listed for a state is refused. Emission takes two orders: `arm_requested` and `transmit`.

[faults.json](../schemas/catalog/faults.json) is the numbered catalog of faults. The `code` is the one an alarm carries and a number is never
reused: 1xx amplifier, 2xx power, 3xx cooling, 4xx clock and reference, 5xx RF safety, 6xx hardware, 7xx configuration, 8xx signal and outputs,
9xx system. `effect` is `trip` (to `FAULT_LATCHED`), `disarm`, `refuse_arm`, `reduce_power` or `alarm_only`; `by_state` changes it in some states.
An alarm of a node whose number is not in the catalog of the bus is not dropped: it raises
`NODE_ALARM_UNKNOWN`, a warning with the node and the number.
No fault arms or starts emission. Severities and effects are proposed and not validated on hardware. Every implementation reproduces
[state-cases.json](../schemas/catalog/state-cases.json).

## Settings

[settings.json](../schemas/catalog/settings.json) lists everything that can be changed, so that a client builds its forms from it: identifier
(`fm.{channel}.frequency_hz`), group, name in eight languages, type, unit, limits, step or values, factory value, permission and `apply`:
`live` while emitting, `live_gap` while emitting with a short gap, `rf_off` only with RF confirmed off (unknown is not off). Alarm limits are
the keys `alarm.<quantity>.<field>` over the catalog of quantities.

A change is checked as a whole: one wrong setting and nothing is applied, and every reason is given with the codes of the API
(`INVALID_SCHEMA`, `PERMISSION_DENIED`, `INVALID_STATE`, `RF_PLAN_CONFLICT`, `STALE_REVISION`). Every change, the way back included, makes a
new generation. It travels through the configuration transaction above; applying never arms and never starts emission, and the factory values
leave every channel unused. Every implementation reproduces [settings-cases.json](../schemas/catalog/settings-cases.json).

The DAB multiplex is a document of its own ([multiplex-config](../schemas/multiplex-config.schema.json)), with the fields of the configuration
of SYNWAVE-MUX. A sub-channel says its
`protection`: `eep-a` (the value when absent), `eep-b` or `uep`; levels are 1 to 4, and 1 to 5 with `uep`. `synwave_core.multiplex` gives the
capacity units (tables 8, 9 and 10 of ETSI EN 300 401, 864 CU) and refuses what does not fit, a profile the standard does not have, DAB+ audio
with `uep` and DAB audio with equal protection at a bit rate of table 8. Every implementation reproduces
[multiplex-cases.json](../schemas/catalog/multiplex-cases.json). SYNWAVE-MUX has the last word.

## Severities and roles

Alarms and events are `INFO`, `WARNING`, `ERROR` or `CRITICAL`. The roles are viewer, operator, engineer, service, administrator and auditor.

The error codes of `errors` are those of the hardware and software contract.

## Answers of the API

`responses` is the single list every component uses, exported under `responses` in `model.json`. Three things are not mixed: whether an order
gets in (`outcome`: `ACCEPTED`, `REJECTED`, `CONFLICT`), how an accepted one goes (`status`: `EXECUTING`, `SUCCEEDED`, `FAILED`, `UNKNOWN`)
and why not (the API code, with its HTTP status; only what can pass by waiting, 423, 429 and 503, may be retried). `SUCCEEDED` needs a
readback; `UNKNOWN` means the time ran out without an answer and the order is consulted, not repeated. Each code of the hardware and software
contract reads as one API code. When several conditions refuse an order all are reported, and the code of the answer is the first of: latched
fault, interlock, "local only" lock, clocks, reference, the rest. The server answers only part of this list today.

Every code is either named by a route of the server contract, in an answer or in its description, or listed with its reason under
`x-synwave-reserved-codes` as a code that no route answers yet; a test keeps the two lists complete. The events of a boot are numbered from 1,
so asking for what follows sequence 0 gives every event of that boot that is still kept.

## Configuration transaction

`CREATED` -> `STAGED` -> `VALIDATED` -> `PREPARED` -> `COMMITTED` -> `COMPLETE`

Before `COMMITTED` it may end as `REJECTED`, `ABORTED` or `EXPIRED`. A partial commit or a readback that differs ends as `ROLLBACK_REQUIRED`.
The commit needs, read at that moment: same boot, base generation equal to the active one, target equal to base plus one, same payload digest,
mute confirmed, disarmed, compatible hardware, no latched fault and a transaction that has not expired.

## Transmitter

`STOPPED` -> `VALIDATING` -> `PREPARING` -> `READY_MUTED` -> `TX_ACTIVE` -> `STOPPING` -> `STOPPED`

`SIGNAL_READY` is asked for to arm and to start, and does not stop an emission already on. A critical fault leads to `FAULT_MUTED` from any state, then to `RECOVERY_REQUIRED`, never directly back to transmission. The software
permission is a diagnosis: the independent hardware interlock has its own and has the last word.

## Bus of the module controllers

[can.json](../schemas/catalog/can.json) is the protocol between the compute module and the controllers of the amplifiers, the supplies and the
fan board: CAN 2.0A, 8 data bytes, little-endian, identifier `class << 8 | message << 5 | address`. The address comes from the position of the
slot; a node sends nothing else until it has won it with a `CLAIM`. A value that was not measured is marked invalid and is never read as zero.
The bus informs and asks: it protects nothing, and no message of it can undo a hardware cut. `synwave_core.can` reads and writes the frames;
every implementation reproduces [can-cases.json](../schemas/catalog/can-cases.json). Tried only with simulated nodes.

The same catalog fixes the update of a node over the bus (operations, states and results with names in eight languages, segments, blocks and the
signed header of an image), the record of the fault log and the pages of `INFO`. A node takes an image only while bias is not permitted and its
outputs are off, and a new image that is not confirmed is left for the previous one. Host flag 2 says that the equipment is in service.

## Permissions

The ceiling of the output level is read and set with `GET` and `POST /api/v1/transmitter/level-ceiling`, only with the RF off. Changing it needs
`level_ceiling` (administrator by default), and raising it or setting the first one also a confirmation. By default nothing is armed while no ceiling is set. It protects against a fault of the program, not
against a host that has been taken over, and it is simulation only here.

`permissions` is the single list of permissions and of the roles that hold each one by default, exported under `permissions` in
`model.json`. An installation may change the roles of a permission; it cannot add a permission of its own.

`arm` and `transmit` (operator) are the two orders to be on air. They exist only towards the simulated supervisor, are off unless
the server switches them on, and nothing sends either by itself. Stopping needs neither of them: whoever may inhibit may stop.

## One list, copied as code

`python tools/export_model.py` writes, besides `model.json`, the same lists of states, codes and permissions as TypeScript,
Python and C++ in `schemas/generated/`. The other repositories copy those files as they are, record their digest and fail a
test when a copy differs; none keeps a list of its own.

## Canonical states

`canonical` holds the thirteen canonical states and how each operating state of `transmitter` reads in them
([canonical-states.json](../schemas/conformance/canonical-states.json)). It is added next to the operating states: no value sent on the wire changes.
Only `TX_ACTIVE` may radiate, and no restart comes back armed. `STOPPING` is a reason inside `TX_ACTIVE`, not a state.

## Variants and power table

`variants` refuses a request before anything is prepared ([variants.json](../schemas/conformance/variants.json)). It uses the DAC module that was
read, never the declared one; FM and DAB together are refused unless the profile of that module says it allows them. The channel maximum is the
smaller of the variant profile and the capabilities of the loaded bitstream; a missing figure refuses. With a PA, the power table must hold a row
for exactly that case: nothing is interpolated.

No figure of a unit is kept in the repository. `variants.load` reads them from a private file of the installation, named by
`SYNWAVE_VARIANTS_FILE`: `{"variants": {"<module>": {"max_fm", "max_dab", "both_bands", "released"}}, "pa": {"released", "rows": [...]}}`.
Without the file there is no profile and every request is refused. The figures of the cases are invented. This is a host model; the server does not call it yet.

## Equipment profile

What the factory fixes for a unit: what it is for (`FM`, `DAB` or `FM_DAB`), its DAC module and its power model. Module `synwave_core.equipment`, catalog
[equipment.json](../schemas/catalog/equipment.json) and the cases every implementation reproduces, [equipment-cases.json](../schemas/catalog/equipment-cases.json).
The server answers it at `GET /api/v1/equipment`; clients show what `features`, `outputs` and `setting_groups` say.

- Until the factory fixes a profile every function is available. This is what development and tests use.
- A profile hides or disables. It removes no code, no route and no stored value.
- No channel of an excluded band can be put in use or armed (`MODE_NOT_SUPPORTED`). Taking one out of use is always allowed.
- Fixing it is an operation of the factory, apart from the normal users: a switch of the server, off as shipped, and the permission `factory`, which no
  role holds as shipped. A stored profile that cannot be understood makes nothing that goes on air available.
- No figure of a real power model is in this repository. `max_fm_w`, `max_dab_w` and `max_level_dbm` are set with the profile; only `max_level_dbm` is
  checked today, against the ceiling of the output level. The power table of the PA is in `synwave_core.variants`.

## Reference and holdover

`reference` says what refuses to arm and what stops. A profile with DAB, or in a single frequency network, needs an external reference (GNSS,
10 MHz or 1 PPS) to arm: `REFERENCE_REQUIRED`, which is not `CLOCK_UNLOCKED`, and the condition `REFERENCE_OK`. Going from FM alone to DAB has
to stop and arm again. Without a reference emission goes on for a limited time, counted from the loss and kept over restarts, or until the
frequency error passes its limit: then `HOLDOVER_LIMIT` and the alarm `CLOCK_HOLDOVER_LIMIT`. FM starts again only by order of a person, with a
new period. That order is `POST /api/v1/clock/holdover/renew`: FM only (refused while a DAB channel is enabled), with the permission `arm`, a
confirmation and an audit entry. It arms and starts nothing. `GET /api/v1/clock` also says `time_quality`, the quality of the time of day: `SYNCED`, `HOLDOVER` or `UNSYNCED`.

## Single frequency network

`sfn` keeps three things apart: the frequency reference, the time reference and the arrival of time-stamped frames. To arm a site all three have to be good, with a run of `sfn_resync_frames` frames in time (`TIME_REFERENCE`, `FREQUENCY_REFERENCE`, `FRAMES_NOT_IN_TIME`). An armed site that loses a reference goes on only inside the holdover limits and then stops (`HOLDOVER_LIMIT`); a frame that is late or missing starts the run again. The time stamps are those of EDI (ETSI TS 102 693); the rules are a method of this project. Host model only: nothing arms, the causes are not part of the messages of the server and the frames are simulated in SYNWAVE-MUX.

## Power cut and standby unit

`autonomy` holds the only two emissions that could start without a person, both off unless switched on: resuming after a power cut and the
takeover of a standby unit. It only lists what refuses them: the "local only" lock (taken as set when it cannot be read), latched faults, a
recent update, the reference, an old copy of the configuration, too many times in a window. The service returns to the principal unit only after
it has been stable for a while, and a limited number of times. `copyable` leaves out what belongs to each unit: network, serial number, keys,
calibration, limits, faults and the like. Host model only: nothing arms.

## Times and limits

No time, count or frequency limit of these rules is in the repository. `timing.load` reads them from a private file of the installation, named by
`SYNWAVE_TIMING_FILE`, with the fields of `timing.Timing`. A figure that is missing permits nothing. Those of the tests are invented.

## Mute confirmation

A request to mute is not a mute. It is confirmed only when three readings agree: the mute command held by the FPGA, the permit feedback of
the inhibit circuit (no permit) and the RF detector after the switch (silence). A reading that contradicts the others is a mismatch: the latched
`CRITICAL` alarm `RF_MUTE_FEEDBACK_MISMATCH`, once the time to confirm has passed. A missing reading never confirms. Every combination is listed
under `mute_confirmation` in `model.json`.

## Programme timetable

The OpenAPI contract has the routes of the server for the programme information (service labels, RadioText, DLS, audio source and announcements): a weekly grid, one-off events, a preview and a manual override with its own permission, `programme`. It is apart from the configuration transaction and nothing in it reaches the transmitter.

## Programs, streams and input modules

The OpenAPI contract also has a small model of what feeds the signal: the programs of the unit (FM stations and DAB ensembles) with a primary and a backup stream and an emergency file, the content streams, and the network input modules that an administrator authorizes by their fingerprint (permission `administer`). `source` says what the rules would choose: the stream while it arrives, then the emergency file, then nothing. It is a simulated model: no stream is opened, no file is read or played and nothing in it reaches the transmitter. Only the description of an emergency file is kept.

## MQTT messages

The topics and their messages are in [synwave-server-async.yaml](../openapi/synwave-server-async.yaml). The retained status carries the version of
that contract (`contract`, major and minor). A change a reader could not follow raises the major; an addition raises the minor. The server only
publishes and subscribes to nothing: no MQTT message orders anything, and nothing reaches the RF by this way.

## Not decided yet

These are left out on purpose, not filled with a guess:

- serialisation, byte order, message size limits, integrity algorithm and the format of a deadline;
- the link between the compute module and the FPGA: framing, message identifiers and register map;
- inter-process communication;
- messaging topics (MQTT and WebSocket), API paths and API error codes, which are defined with SYNWAVE-SERVER;
- freshness limits and timeouts, which come from measurement and safety analysis;
- severity, retry and latching of each error code of the hardware and software contract;
- the permissions of the operations that do not exist yet;
- schemas for transmission profiles, installation and hardware inventory, measurements, power amplifier modules and release manifests.

## Link to the FPGA

[frame.json](../schemas/catalog/frame.json) is the only place where the frame between the compute module and the FPGA
is defined; [FRAME.md](FRAME.md) is its readable form. `synwave_core.frame` reads and writes frames, and every
implementation accepts or refuses [frame-cases.json](../schemas/catalog/frame-cases.json) in the same way. It is
checked on a host and in simulation only.
