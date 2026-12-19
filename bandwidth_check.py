"""Will this USDT (TRC-20) transfer burn TRX for Bandwidth?

Every TRON address gets 600 free Bandwidth bytes a day; a USDT transfer uses about 345.
This reads the free limit and the burn price from the chain, builds (never signs or sends)
the transfer to count its bytes, and checks what the sending wallet has left.
Standard library only: no SDK, no private key, no API key needed.

Usage: python3 bandwidth_check.py [SENDER_ADDRESS] [RECEIVER_ADDRESS]
"""
import hashlib, json, os, sys, urllib.request

TRONGRID = "https://api.trongrid.io"
USDT = "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t"
HEADERS = {"Content-Type": "application/json", "User-Agent": "payout-bot/1.0"}
if os.getenv("TRONGRID_API_KEY"):
    HEADERS["TRON-PRO-API-KEY"] = os.environ["TRONGRID_API_KEY"]

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
RESULT_BYTES = 64      # the node adds 64 bytes per contract for its result
SIGNATURE_BYTES = 67   # one 65-byte signature + its 2-byte protobuf header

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

def chain_params():
    """Free bandwidth per address per day, and what one burned byte costs (sun)."""
    p = {x["key"]: x.get("value") for x in post("/wallet/getchainparameters", {})["chainParameter"]}
    return p["getFreeNetLimit"], p["getTransactionFee"]

def usdt_transfer_bytes(sender, to, amount_usdt=1):
    """Build (not sign, not send) a USDT transfer and count the bandwidth it will use."""
    param = to_hex20(to).rjust(64, "0") + hex(int(amount_usdt * 1_000_000))[2:].rjust(64, "0")
    tx = post("/wallet/triggersmartcontract", {
        "owner_address": sender,
        "contract_address": USDT,
        "function_selector": "transfer(address,uint256)",
        "parameter": param,
        "fee_limit": 100_000_000,
        "visible": True,
    })["transaction"]
    return len(tx["raw_data_hex"]) // 2 + 3 + SIGNATURE_BYTES + RESULT_BYTES  # +3: raw_data's own tag + length

def bandwidth_left(address, free_limit):
    """Free daily bandwidth left + bandwidth from staked or delegated TRX left."""
    r = post("/wallet/getaccountresource", {"address": address, "visible": True})
    free_left = r.get("freeNetLimit", free_limit) - r.get("freeNetUsed", 0)
    staked_left = r.get("NetLimit", 0) - r.get("NetUsed", 0)
    return free_left, staked_left

def check(sender, to):
    free_limit, sun_per_byte = chain_params()
    need = usdt_transfer_bytes(sender, to)
    free_left, staked_left = bandwidth_left(sender, free_limit)
    print(f"free bandwidth per day: {free_limit} bytes; burn price: {sun_per_byte} sun per byte")
    print(f"this USDT transfer needs about {need} bytes")
    print(f"{sender}: {free_left} free + {staked_left} staked bytes left")
    # The node takes the whole amount from one source; it does not mix them
    if staked_left >= need:
        print("covered by staked/delegated bandwidth: burns 0 TRX")
    elif free_left >= need:
        print("covered by today's free bandwidth: burns 0 TRX")
    else:
        print(f"not covered: burns {need * sun_per_byte / 1e6:.3f} TRX for bandwidth")
    print(f"free bandwidth alone covers {free_limit // need} USDT transfer(s) a day")

if __name__ == "__main__":
    sender = sys.argv[1] if len(sys.argv) > 1 else "TLaGjwhvA8XQYSxFAcAXy7Dvuue9eGYitv"
    to = sys.argv[2] if len(sys.argv) > 2 else "TT3fy5iHYcphtEJTA6nKkNLbd88Yw8kUTX"
    check(sender, to)
