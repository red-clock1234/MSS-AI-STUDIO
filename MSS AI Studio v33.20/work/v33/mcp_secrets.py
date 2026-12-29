"""Store MCP credentials in Windows Credential Manager."""
import ctypes as c
from ctypes import wintypes as w
import json
import hashlib
import re
import uuid
from threading import RLock

LOCK=RLock()
LIMIT=2500

class Credential(c.Structure):
    _fields_=[("Flags",w.DWORD),("Type",w.DWORD),("TargetName",w.LPWSTR),("Comment",w.LPWSTR),
              ("LastWritten",w.FILETIME),("BlobSize",w.DWORD),("Blob",c.POINTER(c.c_ubyte)),
              ("Persist",w.DWORD),("AttributeCount",w.DWORD),("Attributes",c.c_void_p),
              ("TargetAlias",w.LPWSTR),("UserName",w.LPWSTR)]

def target(profile,server):
    return "MSS AI Studio/MCP/"+profile+"/"+hashlib.sha256(server.encode()).hexdigest()

def api():
    lib=c.WinDLL("advapi32",use_last_error=True)
    pointer=c.POINTER(Credential)
    lib.CredWriteW.argtypes=[pointer,w.DWORD]
    lib.CredReadW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,c.POINTER(pointer)]
    lib.CredDeleteW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD]
    lib.CredFree.argtypes=[c.c_void_p]
    lib.CredFree.restype=None
    return lib

def read_blob(lib,name):
    entry=c.POINTER(Credential)()
    if not lib.CredReadW(name,1,0,c.byref(entry)):
        if c.get_last_error()==1168:return None
        raise c.WinError(c.get_last_error())
    try:
        record=entry.contents
        return c.string_at(record.Blob,record.BlobSize)
    finally:
        lib.CredFree(entry)

def write_blob(lib,name,payload):
    blob=(c.c_ubyte*len(payload)).from_buffer_copy(payload)
    entry=Credential(Type=1,TargetName=name,BlobSize=len(payload),Blob=blob,Persist=2,UserName="MSS AI Studio")
    if not lib.CredWriteW(c.byref(entry),0):raise c.WinError(c.get_last_error())


def remove_blob(lib,name):
    if not lib.CredDeleteW(name,1,0) and c.get_last_error()!=1168:
        raise c.WinError(c.get_last_error())

def pieces(name,manifest):
    generation=manifest.get("_mss_credential_generation","")
    count=manifest.get("parts",0)
    if isinstance(generation,str) and re.fullmatch(r"[a-f0-9]{32}",generation) and isinstance(count,int) and 1<=count<=64:
        return [f"{name}/{generation}/{i}" for i in range(count)]
    return []

def read(profile,server):
    with LOCK:
        lib=api()
        name=target(profile,server)
        record=json.loads(read_blob(lib,name) or b"{}")
        chunks=pieces(name,record)
        if not chunks:return record
        payload=[read_blob(lib,chunk) for chunk in chunks]
        if any(value is None for value in payload):
            raise ValueError("A stored MCP credential is incomplete. Sign in again.")
        return json.loads(b"".join(payload))

def write(profile,server,values):
    with LOCK:
        lib=api()
        name=target(profile,server)
        prior=pieces(name,json.loads(read_blob(lib,name) or b"{}"))
        if not values:
            remove_blob(lib,name)
        else:
            payload=json.dumps(values,ensure_ascii=False).encode()
            if len(payload)>LIMIT*64:raise ValueError("MCP credentials are too large.")
            if len(payload)<=LIMIT:write_blob(lib,name,payload)
            else:
                manifest={"_mss_credential_generation":uuid.uuid4().hex,"parts":(len(payload)+LIMIT-1)//LIMIT}
                written=[]
                try:
                    for i,part in enumerate(pieces(name,manifest)):
                        write_blob(lib,part,payload[i*LIMIT:(i+1)*LIMIT])
                        written.append(part)
                    write_blob(lib,name,json.dumps(manifest).encode())
                except OSError:
                    for part in written:remove_blob(lib,part)
                    raise
        for part in prior:remove_blob(lib,part)
