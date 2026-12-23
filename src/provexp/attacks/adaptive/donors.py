"""
Donor material (sections, stubs, header fields, checksums, imports, certificates) from the goodware.
"""

from __future__ import annotations


import pefile

from provexp.attacks.adaptive.levels import HDR_FIELDS
from provexp.attacks.adaptive.levels import SECURITY_ENTRY


class Donors:
    """Section names and contents, DOS stubs, header-field values, checksums, and imports taken from the goodware."""

    def __init__(self, goodware: list[tuple[str, bytes]]) -> None:
        self.sections: list[tuple[str, bytes, int]] = []
        self.stubs: list[bytes] = []
        self.fields: list[dict[str, int]] = []
        self.checksums: list[int] = []
        self.imports: list[tuple[str, list[str]]] = []
        self.libraries: dict[str, list[str]] = {}  # every function the donors import, per library (lower case)
        self.certificates: list[bytes] = []  # WIN_CERTIFICATE blobs from signed donors (for signature cloning, `ent`)
        for _, data in goodware:
            try:
                pe = pefile.PE(data=data)
            except Exception:
                continue
            for s in pe.sections:
                body = s.get_data()[:65536]
                if body:
                    self.sections.append((s.Name.rstrip(b"\x00").decode(errors="ignore"), body, int(s.Characteristics)))
            self.stubs.append(data[2:pe.DOS_HEADER.e_lfanew])
            self.fields.append({f"{h}.{f}": int(getattr(getattr(pe, h), f)) for h, f in HDR_FIELDS})
            self.checksums.append(int(pe.OPTIONAL_HEADER.CheckSum))
            dd = pe.OPTIONAL_HEADER.DATA_DIRECTORY
            if len(dd) > SECURITY_ENTRY and dd[SECURITY_ENTRY].VirtualAddress and dd[SECURITY_ENTRY].Size:
                cert = data[dd[SECURITY_ENTRY].VirtualAddress: dd[SECURITY_ENTRY].VirtualAddress + dd[SECURITY_ENTRY].Size]
                if cert:
                    self.certificates.append(cert)
            for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
                names = [i.name.decode() for i in entry.imports if i.name]
                if names:
                    self.imports.append((entry.dll.decode(), names[:20]))
                    library = entry.dll.decode().lower()
                    self.libraries[library] = list(dict.fromkeys(self.libraries.get(library, []) + names))
        if not (self.sections and self.stubs and self.imports):
            raise RuntimeError("The donor pool has no sections, stubs, or imports.")
