# =============================================================================
# SYNWAVE - src/synwave_core/permissions.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The single list of the permissions of the API and the roles that hold each one by default.

Each list is explicit: no role inherits from another. An installation may replace the roles of a permission; it cannot
add a permission of its own. The server checks; a client only hides what it cannot do.
"""
from __future__ import annotations

from enum import StrEnum

from .states import Role


class Permission(StrEnum):
    READ = "read"
    ACKNOWLEDGE = "acknowledge"
    CONFIGURE = "configure"
    INHIBIT = "inhibit"
    CLEAR_FAULT = "clear_fault"
    AUDIT = "audit"
    SIMULATE = "simulate"
    # Manual override of the programme information; editing the timetable is "configure".
    PROGRAMME = "programme"
    # Trusting an input module of the network.
    ADMINISTER = "administer"
    # The two orders to be on air. Stopping needs neither: whoever may inhibit may stop.
    ARM = "arm"
    TRANSMIT = "transmit"
    # Changing the stored ceiling of the output level, in either direction. It gives no other RF permission.
    LEVEL_CEILING = "level_ceiling"
    # Fixing what the unit is for and its power model. An operation of the factory: no role holds it as shipped.
    FACTORY = "factory"


_R = Role
_STAFF = (_R.OPERATOR, _R.ENGINEER, _R.SERVICE, _R.ADMINISTRATOR)

DEFAULT_PERMISSIONS: dict[Permission, tuple[Role, ...]] = {
    Permission.READ: (_R.VIEWER, *_STAFF),
    Permission.ACKNOWLEDGE: _STAFF,
    Permission.CONFIGURE: (_R.ENGINEER,),
    Permission.INHIBIT: _STAFF,
    Permission.CLEAR_FAULT: (_R.SERVICE, _R.ADMINISTRATOR),
    Permission.AUDIT: (_R.ADMINISTRATOR, _R.AUDITOR),
    Permission.SIMULATE: (_R.ENGINEER, _R.SERVICE),
    Permission.PROGRAMME: (_R.OPERATOR, _R.ENGINEER, _R.ADMINISTRATOR),
    Permission.ADMINISTER: (_R.ADMINISTRATOR,),
    Permission.ARM: (_R.OPERATOR,),
    Permission.TRANSMIT: (_R.OPERATOR,),
    Permission.LEVEL_CEILING: (_R.ADMINISTRATOR,),
    Permission.FACTORY: (),
}
