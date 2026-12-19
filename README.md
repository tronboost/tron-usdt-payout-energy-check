# TRON USDT payout energy check

Find out how much **Energy** a USDT (TRC-20) transfer on TRON will use, and what it would cost in burned TRX, **before** you send it.
One Python file, standard library only: no SDK, no private key, no API key needed.

## What it does

- `energy_for_usdt_transfer(sender, to)` dry-runs a 1 USDT transfer on a public node (`/wallet/triggerconstantcontract`). Nothing is signed, broadcast or paid.
- `energy_fee_sun()` reads today's burn price (`getEnergyFee`) from the chain.
- `free_energy(address)` tells you how much Energy a wallet can spend right now.
- `wait_for_energy(address, need)` polls until rented or delegated Energy shows up on chain.

## Run it

```
python3 payout_energy_check.py
```

Output on TRON mainnet, 5 December 2026 (TronGrid):

```
holder: 64,285 Energy = 6.43 TRX if burned
fresh: 130,285 Energy = 13.03 TRX if burned
```

`holder` already holds USDT; `fresh` holds zero USDT, so the USDT contract has to write a new balance slot and the transfer uses about twice the Energy.
TRON's dynamic energy model can change these numbers, so re-measure instead of hard-coding them.

## Notes

- Dry-run with your **real** sending wallet. If it does not hold the USDT, the node still answers `"result": true`, but the transfer reverts with only about 8,600 Energy. The code checks `transaction.ret` so a failing payout is not priced as cheap.
- The public TronGrid endpoint is rate-limited. A free key can be set as `TRONGRID_API_KEY`; it is sent in the `TRON-PRO-API-KEY` header.
- Some Cloudflare-fronted APIs refuse Python's default user agent, so the script sets its own.

## Bandwidth too: will the transfer burn TRX?

Energy is only half of the fee. A USDT transfer also uses about **345 bytes of Bandwidth**. Every address gets **600 free bytes a day**, so free Bandwidth covers one USDT transfer a day; a second one the same day burns the whole 345 bytes (0.345 TRX at 1,000 sun per byte), because the node never mixes free and burned Bandwidth in one transfer.

```
python3 bandwidth_check.py [SENDER_ADDRESS] [RECEIVER_ADDRESS]
```

It reads `getFreeNetLimit` and `getTransactionFee` from the chain, builds the transfer with `/wallet/triggersmartcontract` (never signed or sent) to count its bytes, and reads what the sender has left with `/wallet/getaccountresource`. Output on TRON mainnet, 19 December 2026 (TronGrid), for an address with no staked TRX:

```
free bandwidth per day: 600 bytes; burn price: 1000 sun per byte
this USDT transfer needs about 345 bytes
TAYmLrLrJy9g6LLRVFQ7TVnBQEvp8bDES8: 600 free + 0 staked bytes left
covered by today's free bandwidth: burns 0 TRX
free bandwidth alone covers 1 USDT transfer(s) a day
```

Cross-check the same day: of the 12 newest USDT transfers on chain, 11 used 345 bytes; 6 of those burned exactly 0.345 TRX and 5 burned nothing.

## Full walk-through

The article this code comes from, with the numbers behind it and when to stake, rent or burn:
[USDT payouts on TRON: measure the Energy before you send (Python, no SDK)](https://dev.to/tronboost/usdt-payouts-on-tron-measure-the-energy-before-you-send-python-no-sdk-56k8)

## Who made it

Made by [TronBoost](https://tronboost.io), a peer-to-peer marketplace for buying and selling TRON (TRC20) Energy and Bandwidth. Its API reference: [tronboost.io/docs/api](https://tronboost.io/docs/api/).

## License

[MIT](LICENSE)
