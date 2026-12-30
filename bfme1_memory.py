"""
BFME1 Patch 2.22v7.0.24 Memory Engine & Code-Cave Manager
Target: F:\BFME1\lotrbfme.exe (32-bit SAGE Engine, ImageBase 0x00400000)

All toggle cheats are local-player-only (verified against ThePlayerList->m_local)
and restore their exact original bytes on toggle-off, F12 Restore All, or exit.
"""

import ctypes
from ctypes import wintypes
import struct
import time

# Win32 Constants
PROCESS_ALL_ACCESS = 0x001F0FFF
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_ACCESS = PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION | PROCESS_QUERY_INFORMATION

MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_EXECUTE_READWRITE = 0x40

TH32CS_SNAPPROCESS = 0x00000002

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(wintypes.ULONG)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


# Configure Win32 signatures for 64-bit Python -> 32-bit target safety
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE

kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL

kernel32.ReadProcessMemory.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)
]
kernel32.ReadProcessMemory.restype = wintypes.BOOL

kernel32.WriteProcessMemory.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)
]
kernel32.WriteProcessMemory.restype = wintypes.BOOL

kernel32.VirtualProtectEx.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)
]
kernel32.VirtualProtectEx.restype = wintypes.BOOL

kernel32.VirtualAllocEx.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD
]
kernel32.VirtualAllocEx.restype = ctypes.c_void_p

kernel32.VirtualFreeEx.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD
]
kernel32.VirtualFreeEx.restype = wintypes.BOOL

kernel32.FlushInstructionCache.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t]
kernel32.FlushInstructionCache.restype = wintypes.BOOL

kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE

kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL

kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL

kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.GetExitCodeProcess.restype = wintypes.BOOL


# ==============================================================================
# BFME1 Patch 2.22v7.0.24 Addresses & Signatures
# ==============================================================================
ADDR_THE_PLAYER_LIST = 0x012ED748       # PlayerList* ThePlayerList
OFF_LOCAL_PLAYER = 0x0C                 # ThePlayerList->m_local (Player*)
OFF_PLAYER_CP_LIMIT = 0x34              # Player->m_commandPoints.m_total (int32)
OFF_PLAYER_CP_USED = 0x38               # Player->m_commandPoints.m_used (int32)
OFF_PLAYER_MONEY = 0x4C                 # Player->m_money.m_money (int32)
OFF_PLAYER_POWER_POINTS = 0x264         # Player->m_sciencePurchasePoints (int32)

ADDR_CALC_TIME_TO_BUILD = 0x0044B01F    # ThingTemplate::calcTimeToBuild thunk

# Exact hook sites & verified original bytes for Patch 2.22v7.0.24
HOOK_SPECS = {
    "immortality": [
        (0x00611D86, bytes.fromhex("8A8697000000")),             # ActiveBody::attemptDamage (6B)
    ],
    "instant_units": [
        (0x0069E6F6, bytes.fromhex("83F80189442410")),           # ProductionUpdate::update (7B)
    ],
    "instant_buildings": [
        (0x005FED50, bytes.fromhex("E8CAC2E4FF89470C")),         # GettingBuiltBehavior (8B)
        (0x006B946C, bytes.fromhex("E8AE1BD9FF89442430")),       # DozerAIUpdate (9B)
    ],
    "instant_powers": [
        (0x00669368, bytes.fromhex("8BF885FF7427")),             # SpecialPowerModule::isReady (6B)
        (0x004D28F0, bytes.fromhex("53558B6C240C")),             # Player::getSpecialPowerReadyFrame (6B)
    ],
    "instant_veterancy": [
        (0x005B29A0, bytes.fromhex("D94424088B44241C")),         # ExperienceTracker::addExperiencePoints (8B)
    ],
}


def find_process_pid(exe_name: str = "lotrbfme.exe"):
    """Return PID of the first matching process, or None."""
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == wintypes.HANDLE(-1).value:
        return None
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snap, ctypes.byref(entry)):
            return None
        target = exe_name.lower()
        while True:
            if entry.szExeFile.lower() == target:
                return entry.th32ProcessID
            if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                break
        return None
    finally:
        kernel32.CloseHandle(snap)


class AsmBuilder:
    """Tiny x86-32 machine code builder with local labels and absolute CALL/JMP helpers."""

    def __init__(self, base_addr: int):
        self.base = base_addr
        self.buf = bytearray()
        self.labels = {}
        self.fixups = []  # (offset_of_rel, size, label_name)

    @property
    def ip(self) -> int:
        return self.base + len(self.buf)

    def emit(self, data: bytes):
        self.buf.extend(data)

    def label(self, name: str):
        self.labels[name] = len(self.buf)

    def jz_short(self, label: str):
        self.buf.append(0x74)
        self.fixups.append((len(self.buf), 1, label))
        self.buf.append(0x00)

    def jnz_short(self, label: str):
        self.buf.append(0x75)
        self.fixups.append((len(self.buf), 1, label))
        self.buf.append(0x00)

    def jmp_abs(self, target_va: int):
        rel = target_va - (self.ip + 5)
        self.buf.append(0xE9)
        self.buf.extend(struct.pack("<i", rel))

    def call_abs(self, target_va: int):
        rel = target_va - (self.ip + 5)
        self.buf.append(0xE8)
        self.buf.extend(struct.pack("<i", rel))

    def finalize(self) -> bytes:
        for off, size, name in self.fixups:
            target = self.labels[name]
            rel = target - (off + size)
            if size == 1:
                if not (-128 <= rel <= 127):
                    raise ValueError(f"Short jump out of range for label {name}: {rel}")
                self.buf[off] = rel & 0xFF
            else:
                self.buf[off:off + 4] = struct.pack("<i", rel)
        return bytes(self.buf)


# ==============================================================================
# Code Cave Generators (Verified with Capstone)
# ==============================================================================
def build_cave_immortality(cave_va: int) -> bytes:
    """
    Hook @ 0x00611D86 (6B: mov al, [esi+0x97]) in ActiveBody::attemptDamage.
    ebp = Object*, esi = ActiveBody*.
    If Object belongs to localPlayer, jump to 0x00612431 (0 damage exit).
    """
    a = AsmBuilder(cave_va)
    a.emit(b"\x51\x52")                                 # push ecx; push edx
    a.emit(b"\x85\xED")                                 # test ebp, ebp
    a.jz_short("not_local")
    a.emit(b"\x8B\x85" + struct.pack("<I", 0x23C))      # mov eax, [ebp + 0x23C] (m_team)
    a.emit(b"\x85\xC0")                                 # test eax, eax
    a.jz_short("not_local")
    a.emit(b"\x8B\x40\x04")                             # mov eax, [eax + 0x04] (m_proto)
    a.emit(b"\x85\xC0")                                 # test eax, eax
    a.jz_short("not_local")
    a.emit(b"\x8B\x40\x08")                             # mov eax, [eax + 0x08] (Player*)
    a.emit(b"\x8B\x15" + struct.pack("<I", ADDR_THE_PLAYER_LIST))  # mov edx, [ThePlayerList]
    a.emit(b"\x85\xD2")                                 # test edx, edx
    a.jz_short("not_local")
    a.emit(b"\x3B\x42\x0C")                             # cmp eax, [edx + 0x0C] (localPlayer)
    a.jnz_short("not_local")
    # Allow dummy/egg objects (MaxHealth <= 1.0f, e.g. ElvenAlliesSummonEgg / RohanAlliesSummonEgg)
    a.emit(b"\x81\x7E\x10" + struct.pack("<f", 1.0))    # cmp dword ptr [esi + 0x10], 0x3F800000 (1.0f)
    a.emit(b"\x76")                                     # jbe not_local (IEEE-754 positive float order)
    a.fixups.append((len(a.buf), 1, "not_local"))
    a.buf.append(0x00)
    # Allow KINDOF_UNATTACKABLE objects to hatch normally
    a.emit(b"\xF7\x85" + struct.pack("<II", 0x94, 0x08000000))  # test dword ptr [ebp+0x94], 0x08000000
    a.jnz_short("not_local")
    # Allow internal engine self-kills with no attacker (m_sourceID == 0 and m_kill != 0 or DAMAGE_UNRESISTABLE)
    a.emit(b"\x83\x7B\x08\x00")                         # cmp dword ptr [ebx + 0x08], 0 (m_sourceID)
    a.jnz_short("make_immortal")
    a.emit(b"\x80\x7B\x20\x00")                         # cmp byte ptr [ebx + 0x20], 0 (m_kill)
    a.jnz_short("not_local")
    a.emit(b"\x83\x7B\x10\x08")                         # cmp dword ptr [ebx + 0x10], 8 (DAMAGE_UNRESISTABLE)
    a.jz_short("not_local")
    a.label("make_immortal")
    a.emit(b"\x8B\x46\x10")                             # mov eax, [esi + 0x10] (m_maxHealth)
    a.emit(b"\x89\x46\x08")                             # mov [esi + 0x08], eax (m_currentHealth = m_maxHealth)
    a.emit(b"\x5A\x59")                                 # pop edx; pop ecx
    a.jmp_abs(0x00612431)                               # exit attemptDamage with 0 damage & full health
    a.label("not_local")
    a.emit(b"\x5A\x59")                                 # pop edx; pop ecx
    a.emit(b"\x8A\x86\x97\x00\x00\x00")                 # mov al, byte ptr [esi + 0x97]
    a.jmp_abs(0x00611D8C)
    return a.finalize()


def build_cave_instant_units(cave_va: int) -> bytes:
    """
    Hook @ 0x0069E6F6 (7B: cmp eax, 1; mov [esp+0x10], eax) in ProductionUpdate::update.
    [esp+0x1C] = Player*, eax = buildFrames.
    """
    a = AsmBuilder(cave_va)
    a.emit(b"\x52")                                     # push edx
    a.emit(b"\x8B\x15" + struct.pack("<I", ADDR_THE_PLAYER_LIST))  # mov edx, [ThePlayerList]
    a.emit(b"\x85\xD2")                                 # test edx, edx
    a.jz_short("not_local")
    a.emit(b"\x8B\x52\x0C")                             # mov edx, [edx + 0x0C]
    a.emit(b"\x3B\x54\x24\x20")                         # cmp edx, [esp + 0x20] (+4 for push edx)
    a.jnz_short("not_local")
    a.emit(b"\xB8\x01\x00\x00\x00")                     # mov eax, 1
    a.label("not_local")
    a.emit(b"\x5A")                                     # pop edx
    a.emit(b"\x83\xF8\x01")                             # cmp eax, 1
    a.emit(b"\x89\x44\x24\x10")                         # mov [esp + 0x10], eax
    a.jmp_abs(0x0069E6FD)
    return a.finalize()


def build_cave_instant_buildings_plot(cave_va: int) -> bytes:
    """
    Hook @ 0x005FED50 (8B: call 0x44B01F; mov [edi+0x0C], eax) in GettingBuiltBehavior.
    ebp = Player*.
    """
    a = AsmBuilder(cave_va)
    a.call_abs(ADDR_CALC_TIME_TO_BUILD)                 # call ThingTemplate::calcTimeToBuild
    a.emit(b"\x52")                                     # push edx
    a.emit(b"\x8B\x15" + struct.pack("<I", ADDR_THE_PLAYER_LIST))
    a.emit(b"\x85\xD2")                                 # test edx, edx
    a.jz_short("not_local")
    a.emit(b"\x3B\x6A\x0C")                             # cmp ebp, [edx + 0x0C]
    a.jnz_short("not_local")
    a.emit(b"\xB8\x01\x00\x00\x00")                     # mov eax, 1
    a.label("not_local")
    a.emit(b"\x5A")                                     # pop edx
    a.emit(b"\x89\x47\x0C")                             # mov [edi + 0x0C], eax
    a.jmp_abs(0x005FED58)
    return a.finalize()


def build_cave_instant_buildings_dozer(cave_va: int) -> bytes:
    """
    Hook @ 0x006B946C (9B: call 0x44B01F; mov [esp+0x30], eax) in DozerAIUpdate.
    edi = building Object*.
    """
    a = AsmBuilder(cave_va)
    a.call_abs(ADDR_CALC_TIME_TO_BUILD)                 # call ThingTemplate::calcTimeToBuild
    a.emit(b"\x51\x52")                                 # push ecx; push edx
    a.emit(b"\x85\xFF")                                 # test edi, edi
    a.jz_short("not_local")
    a.emit(b"\x8B\x8F" + struct.pack("<I", 0x23C))      # mov ecx, [edi + 0x23C]
    a.emit(b"\x85\xC9")                                 # test ecx, ecx
    a.jz_short("not_local")
    a.emit(b"\x8B\x49\x04")                             # mov ecx, [ecx + 0x04]
    a.emit(b"\x85\xC9")                                 # test ecx, ecx
    a.jz_short("not_local")
    a.emit(b"\x8B\x49\x08")                             # mov ecx, [ecx + 0x08]
    a.emit(b"\x8B\x15" + struct.pack("<I", ADDR_THE_PLAYER_LIST))
    a.emit(b"\x85\xD2")                                 # test edx, edx
    a.jz_short("not_local")
    a.emit(b"\x3B\x4A\x0C")                             # cmp ecx, [edx + 0x0C]
    a.jnz_short("not_local")
    a.emit(b"\xB8\x01\x00\x00\x00")                     # mov eax, 1
    a.label("not_local")
    a.emit(b"\x5A\x59")                                 # pop edx; pop ecx
    a.emit(b"\x89\x44\x24\x30")                         # mov [esp + 0x30], eax
    a.jmp_abs(0x006B9475)
    return a.finalize()


def build_cave_instant_powers_module(cave_va: int) -> bytes:
    """
    Hook @ 0x00669368 (6B: mov edi, eax; test edi, edi; je 0x669395) in SpecialPowerModule::isReady.
    eax = Player*.
    """
    a = AsmBuilder(cave_va)
    a.emit(b"\x8B\xF8")                                 # mov edi, eax
    a.emit(b"\x85\xFF")                                 # test edi, edi
    a.jz_short("is_null")
    a.emit(b"\x52")                                     # push edx
    a.emit(b"\x8B\x15" + struct.pack("<I", ADDR_THE_PLAYER_LIST))
    a.emit(b"\x85\xD2")                                 # test edx, edx
    a.jz_short("not_local")
    a.emit(b"\x3B\x7A\x0C")                             # cmp edi, [edx + 0x0C]
    a.jnz_short("not_local")
    a.emit(b"\x5A")                                     # pop edx
    a.jmp_abs(0x006693AA)                               # return true (ready!)
    a.label("not_local")
    a.emit(b"\x5A")                                     # pop edx
    a.jmp_abs(0x0066936E)
    a.label("is_null")
    a.jmp_abs(0x00669395)
    return a.finalize()


def build_cave_instant_powers_spellbook(cave_va: int) -> bytes:
    """
    Hook @ 0x004D28F0 (6B: push ebx; push ebp; mov ebp, [esp+0x0C]) in Player::getSpecialPowerReadyFrame.
    ecx = Player*.
    """
    a = AsmBuilder(cave_va)
    a.emit(b"\x52")                                     # push edx
    a.emit(b"\x8B\x15" + struct.pack("<I", ADDR_THE_PLAYER_LIST))
    a.emit(b"\x85\xD2")                                 # test edx, edx
    a.jz_short("not_local")
    a.emit(b"\x3B\x4A\x0C")                             # cmp ecx, [edx + 0x0C]
    a.jnz_short("not_local")
    a.emit(b"\x5A")                                     # pop edx
    a.emit(b"\x33\xC0")                                 # xor eax, eax (readyFrame = 0)
    a.emit(b"\xC2\x04\x00")                             # ret 4
    a.label("not_local")
    a.emit(b"\x5A")                                     # pop edx
    a.emit(b"\x53\x55\x8B\x6C\x24\x0C")                 # push ebx; push ebp; mov ebp, [esp+0x0C]
    a.jmp_abs(0x004D28F6)
    return a.finalize()


def build_cave_instant_veterancy(cave_va: int) -> bytes:
    """
    Hook @ 0x005B29A0 (8B: fld [esp+8]; mov eax, [esp+0x1C]) in ExperienceTracker::addExperiencePoints.
    esi = ExperienceTracker*, [esi+4] = Object*, [esp+8] = float xpGain.
    """
    a = AsmBuilder(cave_va)
    a.emit(b"\x51\x52")                                 # push ecx; push edx
    a.emit(b"\x8B\x4E\x04")                             # mov ecx, [esi + 0x04] (Object*)
    a.emit(b"\x85\xC9")                                 # test ecx, ecx
    a.jz_short("not_local")
    a.emit(b"\x8B\x89" + struct.pack("<I", 0x23C))      # mov ecx, [ecx + 0x23C]
    a.emit(b"\x85\xC9")                                 # test ecx, ecx
    a.jz_short("not_local")
    a.emit(b"\x8B\x49\x04")                             # mov ecx, [ecx + 0x04]
    a.emit(b"\x85\xC9")                                 # test ecx, ecx
    a.jz_short("not_local")
    a.emit(b"\x8B\x49\x08")                             # mov ecx, [ecx + 0x08] (Player*)
    a.emit(b"\x8B\x15" + struct.pack("<I", ADDR_THE_PLAYER_LIST))
    a.emit(b"\x85\xD2")                                 # test edx, edx
    a.jz_short("not_local")
    a.emit(b"\x3B\x4A\x0C")                             # cmp ecx, [edx + 0x0C]
    a.jnz_short("not_local")
    # [esp + 0x08 + 8 (ecx, edx)] = [esp + 0x10] = 1,000,000.0f (0x49742400)
    a.emit(b"\xC7\x44\x24\x10" + struct.pack("<f", 1000000.0))
    a.label("not_local")
    a.emit(b"\x5A\x59")                                 # pop edx; pop ecx
    a.emit(b"\xD9\x44\x24\x08")                         # fld dword ptr [esp + 8]
    a.emit(b"\x8B\x44\x24\x1C")                         # mov eax, dword ptr [esp + 0x1C]
    a.jmp_abs(0x005B29A8)
    return a.finalize()


CAVE_BUILDERS = {
    "immortality": [build_cave_immortality],
    "instant_units": [build_cave_instant_units],
    "instant_buildings": [build_cave_instant_buildings_plot, build_cave_instant_buildings_dozer],
    "instant_powers": [build_cave_instant_powers_module, build_cave_instant_powers_spellbook],
    "instant_veterancy": [build_cave_instant_veterancy],
}


class BFME1Memory:
    def __init__(self):
        self.pid = None
        self.proc_name = ""
        self.handle = None
        self.verified = False
        self.last_error = ""
        self.active_hooks = {}  # key -> list of (patch_addr, orig_bytes, cave_addr)

    @property
    def is_attached(self) -> bool:
        if not self.handle:
            return False
        code = wintypes.DWORD(0)
        if not kernel32.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            return False
        return code.value == 259  # STILL_ACTIVE

    def detach(self, restore: bool = True):
        if restore and self.is_attached:
            self.restore_all()
        if self.handle:
            kernel32.CloseHandle(self.handle)
        self.handle = None
        self.pid = None
        self.verified = False
        self.active_hooks.clear()

    def attach(self) -> bool:
        if self.is_attached:
            return True
        if self.handle:
            self.detach(restore=False)

        pid = None
        proc_name = ""
        for candidate in ("lotrbfme.exe", "game.dat"):
            pid = find_process_pid(candidate)
            if pid:
                proc_name = candidate
                break
        if not pid:
            self.last_error = "Waiting for lotrbfme.exe / game.dat..."
            return False

        h = kernel32.OpenProcess(PROCESS_ACCESS, False, pid)
        if not h:
            err = ctypes.get_last_error()
            if err == 5:
                self.last_error = "Access denied (run trainer as Administrator)"
            else:
                self.last_error = f"OpenProcess failed (Win32 error {err})"
            return False

        self.pid = pid
        self.proc_name = proc_name
        self.handle = h
        self.verified = self._verify_signatures()
        if not self.verified:
            self.last_error = "Version mismatch: expected Patch 1.08 / 2.22v7.0.24"
        else:
            self.last_error = ""
        return True

    def read_bytes(self, addr: int, size: int):
        if not self.handle:
            return None
        buf = ctypes.create_string_buffer(size)
        read = ctypes.c_size_t(0)
        if not kernel32.ReadProcessMemory(self.handle, ctypes.c_void_p(addr), buf, size, ctypes.byref(read)):
            return None
        if read.value != size:
            return None
        return buf.raw

    def read_u32(self, addr: int):
        data = self.read_bytes(addr, 4)
        if data is None:
            return None
        return struct.unpack("<I", data)[0]

    def read_i32(self, addr: int):
        data = self.read_bytes(addr, 4)
        if data is None:
            return None
        return struct.unpack("<i", data)[0]

    def write_bytes(self, addr: int, data: bytes, protect: bool = False) -> bool:
        if not self.handle:
            return False
        old_prot = wintypes.DWORD(0)
        if protect:
            if not kernel32.VirtualProtectEx(
                self.handle, ctypes.c_void_p(addr), len(data), PAGE_EXECUTE_READWRITE, ctypes.byref(old_prot)
            ):
                return False
        try:
            written = ctypes.c_size_t(0)
            ok = kernel32.WriteProcessMemory(
                self.handle, ctypes.c_void_p(addr), data, len(data), ctypes.byref(written)
            )
            if ok and protect:
                kernel32.FlushInstructionCache(self.handle, ctypes.c_void_p(addr), len(data))
            return bool(ok and written.value == len(data))
        finally:
            if protect:
                tmp = wintypes.DWORD(0)
                kernel32.VirtualProtectEx(
                    self.handle, ctypes.c_void_p(addr), len(data), old_prot.value, ctypes.byref(tmp)
                )

    def write_i32(self, addr: int, val: int) -> bool:
        return self.write_bytes(addr, struct.pack("<i", val), protect=False)

    def _verify_signatures(self) -> bool:
        """Verify all hook sites contain either original bytes or our JMP (0xE9)."""
        for specs in HOOK_SPECS.values():
            for addr, expected in specs:
                cur = self.read_bytes(addr, len(expected))
                if cur is None:
                    return False
                if cur != expected and cur[0] != 0xE9:
                    return False
        return True

    def get_local_player(self):
        """Return local Player* address when in a match, or None."""
        pl = self.read_u32(ADDR_THE_PLAYER_LIST)
        if not pl or pl < 0x10000:
            return None
        lp = self.read_u32(pl + OFF_LOCAL_PLAYER)
        if not lp or lp < 0x10000:
            return None
        return lp

    def get_player_stats(self):
        """Return dict with resources, cp_used, cp_limit, power_points, or None if not in match."""
        lp = self.get_local_player()
        if not lp:
            return None
        res = self.read_i32(lp + OFF_PLAYER_MONEY)
        cp_lim = self.read_i32(lp + OFF_PLAYER_CP_LIMIT)
        cp_used = self.read_i32(lp + OFF_PLAYER_CP_USED)
        pp = self.read_i32(lp + OFF_PLAYER_POWER_POINTS)
        if None in (res, cp_lim, cp_used, pp):
            return None
        return {
            "resources": res,
            "cp_used": cp_used,
            "cp_limit": cp_lim,
            "power_points": pp,
        }

    # --- One-Shot Economy Cheats ---
    def add_resources(self, delta: int = 100000) -> bool:
        lp = self.get_local_player()
        if not lp:
            return False
        cur = self.read_i32(lp + OFF_PLAYER_MONEY)
        if cur is None:
            return False
        return self.write_i32(lp + OFF_PLAYER_MONEY, min(cur + delta, 99999999))

    def add_command_points(self, delta: int = 100) -> bool:
        lp = self.get_local_player()
        if not lp:
            return False
        cur = self.read_i32(lp + OFF_PLAYER_CP_LIMIT)
        if cur is None:
            return False
        return self.write_i32(lp + OFF_PLAYER_CP_LIMIT, min(cur + delta, 99999))

    def add_power_points(self, delta: int = 20) -> bool:
        lp = self.get_local_player()
        if not lp:
            return False
        cur = self.read_i32(lp + OFF_PLAYER_POWER_POINTS)
        if cur is None:
            return False
        return self.write_i32(lp + OFF_PLAYER_POWER_POINTS, min(cur + delta, 999))

    # --- Toggle Code-Cave Hooks ---
    def is_hook_active(self, key: str) -> bool:
        return key in self.active_hooks

    def enable_hook(self, key: str) -> bool:
        if key in self.active_hooks:
            return True
        if not self.is_attached or not self.verified:
            return False

        specs = HOOK_SPECS[key]
        builders = CAVE_BUILDERS[key]
        installed = []

        try:
            for (patch_addr, orig_bytes), builder in zip(specs, builders):
                cur = self.read_bytes(patch_addr, len(orig_bytes))
                if cur != orig_bytes:
                    raise RuntimeError(f"Unexpected bytes at 0x{patch_addr:08X}")

                cave_addr = kernel32.VirtualAllocEx(
                    self.handle, None, 0x100, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE
                )
                if not cave_addr:
                    raise RuntimeError("VirtualAllocEx failed")

                cave_code = builder(cave_addr)
                if not self.write_bytes(cave_addr, cave_code, protect=False):
                    kernel32.VirtualFreeEx(self.handle, ctypes.c_void_p(cave_addr), 0, MEM_RELEASE)
                    raise RuntimeError("Failed writing code cave")
                kernel32.FlushInstructionCache(self.handle, ctypes.c_void_p(cave_addr), len(cave_code))

                rel = cave_addr - (patch_addr + 5)
                patch = b"\xE9" + struct.pack("<i", rel) + (b"\x90" * (len(orig_bytes) - 5))
                if not self.write_bytes(patch_addr, patch, protect=True):
                    kernel32.VirtualFreeEx(self.handle, ctypes.c_void_p(cave_addr), 0, MEM_RELEASE)
                    raise RuntimeError("Failed patching hook site")

                installed.append((patch_addr, orig_bytes, cave_addr))

            self.active_hooks[key] = installed
            return True
        except Exception as exc:
            self.last_error = str(exc)
            # Roll back partial installation
            for patch_addr, orig_bytes, cave_addr in reversed(installed):
                self.write_bytes(patch_addr, orig_bytes, protect=True)
                kernel32.VirtualFreeEx(self.handle, ctypes.c_void_p(cave_addr), 0, MEM_RELEASE)
            return False

    def disable_hook(self, key: str) -> bool:
        if key not in self.active_hooks:
            return True
        installed = self.active_hooks.pop(key)
        ok = True
        caves_to_free = []
        for patch_addr, orig_bytes, cave_addr in reversed(installed):
            if self.is_attached:
                if not self.write_bytes(patch_addr, orig_bytes, protect=True):
                    ok = False
                caves_to_free.append(cave_addr)
        if caves_to_free and self.is_attached:
            time.sleep(0.05)  # Ensure no game thread is still executing inside the cave
            for cave_addr in caves_to_free:
                kernel32.VirtualFreeEx(self.handle, ctypes.c_void_p(cave_addr), 0, MEM_RELEASE)
        return ok

    def toggle_hook(self, key: str):
        """Toggle hook and return new state (True=ON, False=OFF), or None on failure."""
        if self.is_hook_active(key):
            self.disable_hook(key)
            return False
        else:
            if self.enable_hook(key):
                return True
            return None

    def restore_all(self):
        """Disable all active hooks and restore original game code."""
        for key in list(self.active_hooks.keys()):
            self.disable_hook(key)
