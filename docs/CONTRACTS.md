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
| Alarm and event | `alarm`, `event` | `alarms` | Acknowledging does not clear; a gap in the sequence asks for a snapshot. |
| Command and first answer | `command`, `command-result` | none | Each command has an identifier of its own. |

## Severities and roles

Alarms and events are `INFO`, `WARNING`, `ERROR` or `CRITICAL`. The roles are viewer, operator, engineer, service and administrator.

The error codes here are those of the hardware and software contract. The API has a catalogue of its own, to be defined with SYNWAVE-SERVER.

## Configuration transaction

`CREATED` -> `STAGED` -> `VALIDATED` -> `PREPARED` -> `COMMITTED` -> `COMPLETE`

Before `COMMITTED` it may end as `REJECTED`, `ABORTED` or `EXPIRED`. A partial commit or a readback that differs ends as `ROLLBACK_REQUIRED`.
The commit needs, read at that moment: same boot, base generation equal to the active one, target equal to base plus one, same payload digest,
mute confirmed, disarmed, compatible hardware, no latched fault and a transaction that has not expired.

## Transmitter

`STOPPED` -> `VALIDATING` -> `PREPARING` -> `READY_MUTED` -> `TX_ACTIVE` -> `STOPPING` -> `STOPPED`

A critical fault leads to `FAULT_MUTED` from any state, then to `RECOVERY_REQUIRED`, never directly back to transmission. The software
permission is a diagnosis: the independent hardware interlock has its own and has the last word.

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

## Mute confirmation

A request to mute is not a mute. It is confirmed only when three readings agree: the mute command held by the FPGA, the permit feedback of
the inhibit circuit (no permit) and the RF detector after the switch (silence). A reading that contradicts the others is a mismatch: the latched
`CRITICAL` alarm `RF_MUTE_FEEDBACK_MISMATCH`, once the time to confirm has passed. A missing reading never confirms. Every combination is listed
under `mute_confirmation` in `model.json`.

## Not decided yet

These are left out on purpose, not filled with a guess:

- serialisation, byte order, message size limits, integrity algorithm and the format of a deadline;
- the link between the compute module and the FPGA: framing, message identifiers and register map;
- inter-process communication;
- messaging topics (MQTT and WebSocket), API paths and API error codes, which are defined with SYNWAVE-SERVER;
- freshness limits and timeouts, which come from measurement and safety analysis;
- severity, retry and latching of each error code;
- the permissions of each role;
- schemas for transmission profiles, installation and hardware inventory, measurements, power amplifier modules and release manifests.
