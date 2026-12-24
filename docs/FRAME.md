# Frame between the compute module and the FPGA

Generated from schemas/catalog/frame.json by tools/export_model.py - do not edit.

A design checked on a host and in simulation only: nothing has run on hardware and no PCIe transport exists yet.
All integers are little-endian. A CRC detects errors; it does not authenticate.

## Frame

A header of 40 bytes, a payload of 0 to 4096 bytes in words of 4 and a final CRC-32C over both (reflected polynomial 0x82F63B78, initial value and final XOR 0xFFFFFFFF).

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 4 | magic `SWAV` |
| 4 | 2 | protocol major, 1 |
| 6 | 2 | protocol minor, 0; a greater one is accepted |
| 8 | 2 | message type |
| 10 | 2 | flags: response 1, event 2, retry 4 |
| 12 | 4 | payload length |
| 16 | 4 | sequence |
| 20 | 4 | transaction, 0 for none |
| 24 | 8 | boot identifier of the FPGA |
| 32 | 4 | configuration generation |
| 36 | 4 | CRC-32C of the header with this field at zero |

A receiver checks size, magic, header CRC, declared length and final CRC, in this order, and drops what fails without answering. Then version, type, reserved flags and length of the message, which are answered with a refusal.

## Messages

| Type | Message | Payload bytes | State |
|---|---|---:|---|
| 0x0001 | `HELLO` | 24 | base |
| 0x0002 | `HELLO_ACK` | 48 | base |
| 0x0003 | `HEARTBEAT` | 16 | base |
| 0x0010 | `GET_STATUS` | 0 | base |
| 0x0011 | `STATUS_REPLY` | 56 | base |
| 0x0020 | `CONFIG_STAGE` | 48 or more | base |
| 0x0021 | `CONFIG_STAGE_ACK` | 32 | base |
| 0x0022 | `CONFIG_COMMIT` | 32 | base |
| 0x0023 | `CONFIG_COMMIT_ACK` | 52 | base |
| 0x0024 | `CONFIG_ABORT` | 0 | base |
| 0x0025 | `CONFIG_ABORT_ACK` | 20 | base |
| 0x0030 | `ENGINE_ARM_REQUEST` | 8 | base |
| 0x0031 | `ENGINE_ARM_REPLY` | 28 | base |
| 0x0032 | `ENGINE_DISARM` | 4 | base |
| 0x0033 | `ENGINE_DISARM_ACK` | 20 | base |
| 0x0034 | `TX_ACTIVATE_REQUEST` | 4 | base |
| 0x0035 | `TX_ACTIVATE_REPLY` | 24 | base |
| 0x0036 | `FAULT_CLEAR_REQUEST` | 8 | proposed |
| 0x0037 | `FAULT_CLEAR_REPLY` | 28 | proposed |
| 0x0038 | `LEVEL_SET_REQUEST` | 16 | proposed |
| 0x0039 | `LEVEL_SET_REPLY` | 24 | proposed |
| 0x003A | `LEVEL_CEILING_SET_REQUEST` | 8 | proposed |
| 0x003B | `LEVEL_CEILING_SET_REPLY` | 24 | proposed |
| 0x0050 | `FAULT_EVENT` | 24 | base |
| 0x0060 | `REGISTER_READ` | 4 | base |
| 0x0061 | `REGISTER_READ_REPLY` | 28 | base |
| 0x007F | `NACK` | 20 | base |

## Result codes

| Code | Name |
|---:|---|
| 0 | `OK` |
| 1 | `BAD_MAGIC` |
| 2 | `BAD_VERSION` |
| 3 | `BAD_LENGTH` |
| 4 | `BAD_CRC` |
| 5 | `BAD_TYPE` |
| 6 | `BAD_SCHEMA` |
| 7 | `OUT_OF_RANGE` |
| 8 | `BAD_STATE` |
| 9 | `STALE_CONTEXT` |
| 10 | `TXN_CONFLICT` |
| 11 | `TXN_EXPIRED` |
| 12 | `SUBSYSTEM_BUSY` |
| 13 | `PREPARE_FAILED` |
| 14 | `COMMIT_FAILED` |
| 15 | `READBACK_MISMATCH` |
| 16 | `CLOCK_UNLOCKED` |
| 17 | `HW_PROFILE_MISMATCH` |
| 18 | `INTERLOCK_ACTIVE` |
| 19 | `FAULT_LATCHED` |
| 20 | `TX_NOT_MUTED` |
| 21 | `NOT_READY` |
| 22 | `MODE_NOT_SUPPORTED` |
| 23 | `INTERNAL_ERROR` |
| 24 | `EXTERNAL_REF_REQUIRED` |

## Block descriptor

32 bytes per block of signal. The address is a multiple of 64 and the block does not cross a boundary of 8192 bytes.

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 8 | `dma_addr` |
| 8 | 4 | `length` |
| 12 | 1 | `channel` |
| 13 | 1 | `format` |
| 14 | 2 | `flags` |
| 16 | 4 | `sequence` |
| 20 | 4 | `generation` |
| 24 | 8 | `emit_time` |

Formats: 1 `fm_mpx`, 2 `dab_frame`. Block flags: 1 `start`, 2 `end`, 4 `substitute`.

## Channel states and causes

States: 0 `OFF`, 1 `FILL`, 2 `READY`, 3 `RUN`, 4 `EMPTY`, 5 `FAULT`.

Last cause: 0 `NONE`, 1 `ALIGNMENT`, 2 `LENGTH`, 3 `CHANNEL`, 4 `FORMAT`, 5 `RESERVED_BITS`, 6 `ABSURD_TIME`, 7 `RING_OVERRUN`, 8 `PCIE_READ`, 9 `DDR`, 10 `DAB_CRC`, 11 `CU_OVERLAP`, 12 `PROTECTION`, 13 `DAB_LENGTH`, 14 `CIF_JUMP`, 15 `DESCRIPTOR_MISMATCH`.

The register offsets, sizes and times of a unit are not part of these definitions.
