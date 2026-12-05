import hashlib, json, os, time, urllib.request

TRONGRID = "https://api.trongrid.io"
USDT = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"
HEADERS = {"Content-Type": "application/json", "User-Agent": "payout-bot/1.0"}
if os.getenv("TRONGRID_API_KEY"):
    HEADERS["TRON-PRO-API-KEY"] = os.environ["TRONGRID_API_KEY"]

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"

def to_hex20(address):
    """Base58 TRON address -> 20-byte hex (what ABI parameters need)."""
    n = 0
    for c in address:
        n = n * 58 + B58.index(c)
    raw = n.to_bytes(25, "big")
    body, checksum = raw[:-4], raw[-4:]
    if hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4] != checksum:
        raise ValueError(f"bad address: {address}")
    return body[1:].hex()

def post(path, body):
    req = urllib.request.Request(TRONGRID + path, data=json.dumps(body).encode(), headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def energy_for_usdt_transfer(sender, to, amount_usdt=1):
    """Dry-run the transfer on a node (nothing is broadcast or paid)."""
    param = to_hex20(to).rjust(64, "0") + hex(int(amount_usdt * 1_000_000))[2:].rjust(64, "0")
    res = post("/wallet/triggerconstantcontract", {
        "owner_address": sender,
        "contract_address": USDT,
        "function_selector": "transfer(address,uint256)",
        "parameter": param,
        "visible": True,
    })
    # "result": true only means the node ran it; a reverted transfer
    # (e.g. sender lacks the USDT) shows up as transaction.ret == FAILED
    ret = res.get("transaction", {}).get("ret", [{}])[0].get("ret")
    if not res.get("result", {}).get("result") or ret == "FAILED":
        raise RuntimeError(res.get("result"))
    return res["energy_used"]

def free_energy(address):
    """Energy the wallet can spend right now (own stake + delegated to it - used)."""
    r = post("/wallet/getaccountresource", {"address": address, "visible": True})
    return r.get("EnergyLimit", 0) - r.get("EnergyUsed", 0)

def energy_fee_sun():
    """What one burned Energy costs now, in sun (1 TRX = 1,000,000 sun)."""
    params = post("/wallet/getchainparameters", {})["chainParameter"]
    return next(p["value"] for p in params if p["key"] == "getEnergyFee")

def wait_for_energy(address, need, timeout_s=60):
    """After renting: poll until the delegated Energy shows up on chain."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if free_energy(address) >= need:
            return True
        time.sleep(3)
    return False

if __name__ == "__main__":
    sender = "TLaGjwhvA8XQYSxFAcAXy7Dvuue9eGYitv"   # any wallet that holds USDT
    holder = "TT3fy5iHYcphtEJTA6nKkNLbd88Yw8kUTX"   # already holds USDT
    fresh  = "TAYmLrLrJy9g6LLRVFQ7TVnBQEvp8bDES8"   # zero USDT balance
    fee = energy_fee_sun()
    for name, to in (("holder", holder), ("fresh", fresh)):
        e = energy_for_usdt_transfer(sender, to)
        print(f"{name}: {e:,} Energy = {e * fee / 1e6:.2f} TRX if burned")
