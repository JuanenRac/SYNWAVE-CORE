# Phones paired with the screen (phone link v1)

**Draft.** Tried with tests on a computer only: not with a screen, a radio, a phone or SYNWAVE hardware.

The screen of the equipment talks to the computer over its USB cable only. A phone reaches that computer through the Wi-Fi of the radio chip of the screen: the screen carries the bytes and the encrypted channel ends in the computer (`hmi-bridge` of SYNWAVE-SERVER). The screen holds no key.

```
phone  <- Wi-Fi ->  screen (carries bytes)  <- USB ->  hmi-bridge  <- 127.0.0.1 ->  SYNWAVE-SERVER
```

Pairing gives a phone a way to reach the server. It gives no rights: the person signs in with their own user, and the server decides what each request may do, as with any other client.

## Rules

* Off from the factory, in the computer (`SYNWAVE_HMI_PHONE`) and in the screen.
* Pairing needs a window opened at the screen: 30 to 600 s, one phone, closed after 5 wrong attempts.
* At most 8 paired phones; each can be revoked at the screen, and its connections end at once.
* Nothing is sent in clear but the two greetings, which hold no secret. There is no key in the firmware.

## The link of the QR

```
synwave://phone?v=1&h=<address of the screen>&p=<port>&w=<window, 8 hex>&s=<secret, 16 bytes>
```

`s` is base64url without padding, as every byte string here. The screen listens on TCP port 7443.

## Records

On the connection each record is its length in 4 bytes, high first, and that many bytes. At most 1024 bytes for a greeting, 512 KiB from a phone and 2 MiB to a phone.

## Greetings

The pre-shared key `psk` is the secret of the window (`mode` `pair`, `id` the window) or the key of the phone (`mode` `resume`, `id` the phone). Both ends make a new P-256 key pair and 16 random bytes for each connection.

Phone, in clear: `{"v":1,"mode":"pair","id":"...","epk":"<uncompressed point, 65 bytes>","nonce":"...","mac":"..."}`

`mac` = HMAC-SHA256(psk, `synwave-phone-v1|hello|mode|id|epk|nonce`)

Computer, in clear: `{"v":1,"epk":"...","nonce":"...","mac":"..."}`, with `mac` = HMAC-SHA256(psk, `synwave-phone-v1|reply|<mac of the phone>|epk|nonce`). Anything wrong is answered `{"v":1,"error":"refused"}` and the connection ends.

Keys: HKDF-SHA256 with the input `<x of the ECDH result> || psk`, the salt `<nonce of the phone> || <nonce of the computer>`, the info `synwave-phone-v1|keys` and 64 bytes: the first 32 from phone to computer, the rest the other way.

## Sealed records

AES-256-GCM, 16 byte tag after the text, nonce = 4 zero bytes and a 64 bit counter, high first, from 0, one counter for each direction. A record that does not open, is repeated or comes out of order ends the connection. The text is one JSON object.

| From | Message | Meaning |
|---|---|---|
| phone | `{"t":"name","name":"..."}` | first record when pairing |
| computer | `{"t":"paired","device":"<16 hex>","key":"<32 bytes>","control":true}` | the identity and key the phone keeps |
| phone | `{"t":"hello"}` | first record when coming back |
| computer | `{"t":"ready","control":true}` | |
| phone | `{"t":"req","n":1,"method":"GET","path":"/api/v1/system","authorization":"Bearer ...","body":""}` | `GET` or `POST`, only under `/api/`, no streams, body up to 256 KiB, 4 at a time |
| computer | `{"t":"res","n":1,"status":200,"body":"..."}` | or `"status":0,"error":"..."` |

Errors: `bad_request`, `path_not_allowed`, `too_large`, `not_text`, `busy`, `view_only`, `held_back` and `server_unreachable` (an order may or may not have been done: read the state). With `control` false a phone reads, signs in and out and switches the RF off, and nothing else. A connection ends after 10 s without finishing its greeting or 5 minutes without a record.

## Messages of the USB cable

Added to those of the screen (`docs/USB_PROTOCOL.md` of SYNWAVE-HMI). `HELLO_ACK` says `"phone":1` when the computer offers it. The command identifier names the connection.

| Type | Number | Direction | Payload |
|---|---:|---|---|
| `PHONE_ASK` | 36 | screen to computer | `{"ask":"state"}`, `{"ask":"open","seconds":120}`, `{"ask":"close"}` or `{"ask":"revoke","id":"..."}` (`all`: every phone) |
| `PHONE_STATE` | 37 | computer to screen | `{"on":true,"control":true,"window":{"id":"...","secret":"...","left_s":120},"phones":[{"id":"...","name":"...","paired":"...","seen":"...","connected":false}],"note":""}`; `window` null when closed; `note` `full` or `not_saved` |
| `PHONE_OPEN` | 38 | screen to computer | `{}`: a phone connected |
| `PHONE_DATA` | 39 | both | `{"d":"<bytes of the stream, standard base64, at most 2048 bytes>"}` |
| `PHONE_CLOSE` | 40 | both | `{}` |

## Test values

[phone_link_vectors.json](phone_link_vectors.json) holds fixed keys, both greetings and two sealed records. Every end checks them.

## Limits

* Who sees the QR or the screen while a window is open can pair a phone of their own: open it only with the screen in sight, and look at the list afterwards.
* A paired phone that is lost is revoked at the screen; signing in still needs the password of a user.
* The computer keeps the keys of the phones in a file readable by its service only, not encrypted.
* The Wi-Fi is that of the radio chip (ESP32-C6, `esp_hosted`) of the screen. Bluetooth is not done.
