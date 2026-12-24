# =============================================================================
# SYNWAVE - tools/frame_code.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The one file of definitions of the FPGA link (schemas/catalog/frame.json) written as a C++ header, a SystemVerilog
package, the tables of docs/FRAME.md and the test vectors as plain text (used by export_model.py)."""
from __future__ import annotations

from shared_code import NOTICE, OWNER, _banner, _camel

_DOC_NOTE = "Generated from schemas/catalog/frame.json by tools/export_model.py - do not edit."


def cpp(data: dict) -> str:
    block, messages = data["block"], data["messages"]
    out = _banner("//", "frame definitions") + ["#pragma once", "", "#include <cstddef>", "#include <cstdint>", "",
                                                "namespace synwave::frame {", ""]
    out += [f"inline constexpr char kMagic[5] = \"{data['magic']}\";"]
    for name, value in (("ProtocolMajor", data["protocol_major"]), ("ProtocolMinor", data["protocol_minor"])):
        out += [f"inline constexpr std::uint16_t k{name} = {value};"]
    for name, value in (("HeaderBytes", data["header_bytes"]), ("TrailerBytes", data["trailer_bytes"]),
                        ("MaxPayloadBytes", data["max_payload_bytes"])):
        out += [f"inline constexpr std::size_t k{name} = {value};"]
    out += ["inline constexpr std::size_t kMinFrameBytes = kHeaderBytes + kTrailerBytes;",
            "inline constexpr std::size_t kMaxFrameBytes = kMinFrameBytes + kMaxPayloadBytes;",
            f"inline constexpr std::uint32_t kCrc32cPolynomial = 0x{data['crc32c_reflected_polynomial']:08X}u;"]
    out += [f"inline constexpr std::uint16_t kFlag{_camel(name)} = {value};" for name, value in data["flags"].items()]
    out += ["", "enum class Message : std::uint16_t {"]
    out += [f"    {_camel(m['name'])} = 0x{m['id']:04X}," for m in messages] + ["};", ""]
    out += ["// `payload_bytes` is exact, or the least when data follows. `proposed` messages may still change.",
            "struct MessageRule {", "    Message id;", "    const char* name;", "    std::size_t payload_bytes;",
            "    bool data_follows;", "    bool proposed;", "};", "inline constexpr MessageRule kMessages[] = {"]
    out += [f"    {{Message::{_camel(m['name'])}, \"{m['name']}\", {m['payload_bytes']}, "
            f"{'true' if m.get('data_follows') else 'false'}, {'true' if m.get('proposed') else 'false'}}},"
            for m in messages] + ["};", ""]
    out += ["enum class Result : std::uint16_t {"] + [f"    {_camel(r)} = {i}," for i, r in enumerate(data["results"])]
    out += ["};", "inline constexpr const char* kResultNames[] = {"] + [f"    \"{r}\"," for r in data["results"]]
    out += ["};", "constexpr const char* name(Result value) {",
            "    const auto index = static_cast<std::size_t>(value);",
            f"    return index < {len(data['results'])} ? kResultNames[index] : \"?\";", "}", ""]
    out += [f"inline constexpr std::size_t kDescriptorBytes = {block['descriptor_bytes']};"]
    out += [f"inline constexpr std::size_t kDescriptor{_camel(f['name'])}Offset = {f['offset']};"
            for f in block["descriptor"]]
    out += [f"inline constexpr std::uint64_t kAddressAlignment = {block['address_alignment']};",
            f"inline constexpr std::uint64_t kAddressBoundary = {block['address_boundary']};", "",
            "enum class Format : std::uint8_t {"] + [f"    {_camel(n)} = {v}," for n, v in block["formats"].items()] + ["};"]
    out += [f"inline constexpr std::uint16_t kBlock{_camel(n)} = {v};" for n, v in block["flags"].items()]
    for kind, key in (("ChannelState", "channel_states"), ("ChannelCause", "channel_causes")):
        out += ["", f"enum class {kind} : std::uint8_t {{"] + [f"    {_camel(v)} = {i}," for i, v in enumerate(data[key])]
        out += ["};"]
    out += ["", "}  // namespace synwave::frame"]
    return "\n".join(out) + "\n"


def systemverilog(data: dict) -> str:
    rule = "// " + "=" * 77
    out = [rule, "// SYNWAVE - frame definitions", *(f"// {line}" for line in OWNER), rule, f"// {NOTICE}",
           "package synwave_frame_pkg;"]

    def param(name: str, value: str, kind: str = "int") -> None:
        out.append(f"    localparam {kind} {name} = {value};")

    param("MAGIC", "32'h" + data["magic"].encode("ascii")[::-1].hex(), "logic [31:0]")
    for key in ("protocol_major", "protocol_minor", "header_bytes", "trailer_bytes", "max_payload_bytes"):
        param(key.upper(), str(data[key]))
    param("CRC32C_POLYNOMIAL", f"32'h{data['crc32c_reflected_polynomial']:08x}", "logic [31:0]")
    for name, value in data["flags"].items():
        param(f"FLAG_{name.upper()}", f"16'h{value:04x}", "logic [15:0]")
    for message in data["messages"]:
        param(f"MSG_{message['name']}", f"16'h{message['id']:04x}", "logic [15:0]")
    for index, result in enumerate(data["results"]):
        param(f"RESULT_{result}", f"16'd{index}", "logic [15:0]")
    block = data["block"]
    param("DESCRIPTOR_BYTES", str(block["descriptor_bytes"]))
    for field in block["descriptor"]:
        param(f"DESC_{field['name'].upper()}_OFFSET", str(field["offset"]))
    for name, value in block["formats"].items():
        param(f"FORMAT_{name.upper()}", f"8'd{value}", "logic [7:0]")
    for name, value in block["flags"].items():
        param(f"BLOCK_{name.upper()}", f"16'h{value:04x}", "logic [15:0]")
    for prefix, key in (("CH", "channel_states"), ("CAUSE", "channel_causes")):
        for index, name in enumerate(data[key]):
            param(f"{prefix}_{name}", f"8'd{index}", "logic [7:0]")
    out += ["", "    // {known, data follows, payload bytes} of a message type.",
            "    function automatic logic [17:0] message_rule(input logic [15:0] kind);", "        case (kind)"]
    out += [f"            MSG_{m['name']}: message_rule = {{1'b1, 1'b{int(bool(m.get('data_follows')))}, "
            f"16'd{m['payload_bytes']}}};" for m in data["messages"]]
    out += ["            default: message_rule = 18'd0;", "        endcase", "    endfunction", "endpackage"]
    return "\n".join(out) + "\n"


def document(data: dict) -> str:
    block = data["block"]
    out = ["# Frame between the compute module and the FPGA", "", _DOC_NOTE, "",
           "A design checked on a host and in simulation only: nothing has run on hardware and no PCIe transport exists yet.",
           "All integers are little-endian. A CRC detects errors; it does not authenticate.", "",
           "## Frame", "",
           f"A header of {data['header_bytes']} bytes, a payload of 0 to {data['max_payload_bytes']} bytes in words of 4 "
           f"and a final CRC-32C over both (reflected polynomial 0x{data['crc32c_reflected_polynomial']:08X}, initial "
           "value and final XOR 0xFFFFFFFF).", "",
           "| Offset | Bytes | Field |", "|---:|---:|---|",
           f"| 0 | 4 | magic `{data['magic']}` |", f"| 4 | 2 | protocol major, {data['protocol_major']} |",
           f"| 6 | 2 | protocol minor, {data['protocol_minor']}; a greater one is accepted |", "| 8 | 2 | message type |",
           "| 10 | 2 | flags: " + ", ".join(f"{name} {value}" for name, value in data["flags"].items()) + " |",
           "| 12 | 4 | payload length |", "| 16 | 4 | sequence |", "| 20 | 4 | transaction, 0 for none |",
           "| 24 | 8 | boot identifier of the FPGA |", "| 32 | 4 | configuration generation |",
           "| 36 | 4 | CRC-32C of the header with this field at zero |", "",
           "A receiver checks size, magic, header CRC, declared length and final CRC, in this order, and drops what fails "
           "without answering. Then version, type, reserved flags and length of the message, which are answered with a "
           "refusal.", "", "## Messages", "", "| Type | Message | Payload bytes | State |", "|---|---|---:|---|"]
    for m in data["messages"]:
        size = f"{m['payload_bytes']} or more" if m.get("data_follows") else str(m["payload_bytes"])
        out.append(f"| 0x{m['id']:04X} | `{m['name']}` | {size} | {'proposed' if m.get('proposed') else 'base'} |")
    out += ["", "## Result codes", "", "| Code | Name |", "|---:|---|"]
    out += [f"| {i} | `{name}` |" for i, name in enumerate(data["results"])]
    out += ["", "## Block descriptor", "",
            f"{block['descriptor_bytes']} bytes per block of signal. The address is a multiple of "
            f"{block['address_alignment']} and the block does not cross a boundary of {block['address_boundary']} bytes.",
            "", "| Offset | Bytes | Field |", "|---:|---:|---|"]
    out += [f"| {f['offset']} | {f['bytes']} | `{f['name']}` |" for f in block["descriptor"]]
    out += ["", "Formats: " + ", ".join(f"{v} `{n}`" for n, v in block["formats"].items()) + ". Block flags: "
            + ", ".join(f"{v} `{n}`" for n, v in block["flags"].items()) + ".", "",
            "## Channel states and causes", "", "States: "
            + ", ".join(f"{i} `{n}`" for i, n in enumerate(data["channel_states"])) + ".", "", "Last cause: "
            + ", ".join(f"{i} `{n}`" for i, n in enumerate(data["channel_causes"])) + ".", "",
            "The register offsets, sizes and times of a unit are not part of these definitions."]
    return "\n".join(out) + "\n"


def vectors(data: dict, cases: list[dict]) -> str:
    """One line per case: id result answerable type sequence transaction boot generation flags frame."""
    types = {m["name"]: m["id"] for m in data["messages"]}
    out = [f"# {NOTICE}"]
    for case in cases:
        fields = [types.get(case.get("message"), 0)] + [case.get(key, 0) for key in
                  ("sequence", "transaction_id", "boot_id", "config_generation", "flags")]
        out.append(" ".join(str(value) for value in (case["id"], case["result"], int(case.get("answerable", False)),
                                                     *fields, case["frame"])))
    return "\n".join(out) + "\n"
