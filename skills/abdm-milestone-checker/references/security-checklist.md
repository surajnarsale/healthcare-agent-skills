# ABDM security checklist

Use in workflow step 5. Each row becomes a report row with `pass` / `fail` / `unknown` and evidence.
Status column: **official** means confirmed on an ABDM/NHA page; **forum** means stated on the ABDM dev forum or a community guide and not re-confirmed on an official page when this skill was written. Report forum-only items with `(unverified)`.

| # | Check | How to look | Source / status |
|---|---|---|---|
| S1 | **No ABDM calls from browser or mobile client.** Gateway, ABHA and HIE-CM calls go through the team's backend. The client never holds the client secret or gateway session token. | `rg -n -i "abdm.gov.in|abha|gateway|clientSecret|client_secret" <frontend dirs>`; check bundled env vars (`NEXT_PUBLIC_`, `VITE_`, `REACT_APP_`) | Security basic (secrets in clients are extractable). Not tied to one ABDM page. |
| S2 | **Token handling.** Gateway access token fetched server-side, cached until expiry, never logged, never returned to the client. Refresh on 401. | Find the session/token call; check logger calls near it | Security basic |
| S3 | **Secrets not in repo.** Client ID/secret, private keys, `.pem` in env or secret store, not git. | `rg -n -i "client_?secret|BEGIN (RSA )?PRIVATE KEY" <repo>`; `git log -p -S <keyword>` | Security basic. A hit is a red flag (rotate). |
| S4 | **Aadhaar number and OTP RSA-encrypted on the server** with the public key from the ABDM certificate endpoint (V3: `/v3/profile/public/certificate`), using `RSA/ECB/OAEPWithSHA-1AndMGF1Padding`. Plain Aadhaar never leaves the server unencrypted and is never stored. | Find encrypt helper; check padding/hash; check it runs server-side; check no DB column stores Aadhaar | Forum: https://devforum.abdm.gov.in/t/creation-of-abha-number-using-aadhaar-otp/8276 , https://devforum.abdm.gov.in/t/unable-to-use-apis-which-require-rsa-encrypted-data/6326 `(unverified)` |
| S5 | **Certificate not hard-coded forever.** Public key fetched and cached with refresh, since it can rotate. | Look for a hard-coded PEM | Community guide `(unverified)` |
| S6 | **Health-information payload encrypted end-to-end** with the HIU's key material from the health-information request (ECDH key exchange on Curve25519 + AES-GCM, the "Fidelius" scheme). Bundles are never pushed in clear text. | Find the encryption helper or library (e.g. a Fidelius port); check nonce handling | Sandbox docs mirror `(unverified)`; confirm on the team's V3 spec |
| S7 | **Consent artefact verified before any data push** (HIP) or fetch (HIU): artefact ID known, status GRANTED, not expired, `hiTypes` and date range cover what is sent, purpose matches. | Read the health-information request handler | Health Data Management Policy (consent, purpose limitation): https://abdm.gov.in:8081/uploads/health_management_policy_bac9429a79.pdf |
| S8 | **Revocation and expiry enforced**: consents deleted/ignored on revoke, expiry, or ABHA opt-out (see M2 items HIP_INIT_REVOKE/EXPIRE/OPTOUT, M3 HIU_FLOW_202/301). | Handler + test | Test-case mirror `(unverified)` |
| S9 | **Callback authenticity.** Incoming gateway callbacks are checked (token / signature per the team's API version) before processing. | Middleware on callback routes | Team's API spec `(unverified)` |
| S10 | **No identifiers in logs.** Aadhaar, ABHA number, ABHA address, mobile, OTP and health payloads are masked or omitted in app logs, APM traces and error trackers. | `rg -n -i "log.*(aadhaar|abha|otp|mobile)" <repo>`; inspect redaction config | DPDP Act 2023 (personal data) + red-flag rule. A real identifier found is a red flag. |
| S11 | **Transport.** Public callback endpoints on HTTPS with a valid certificate. | Config / deployment | Security basic |
| S12 | **Data minimisation and retention** for stored consents and pulled records, documented. | Retention policy doc or job | DPDP Act 2023; HDMP |

## Grep pack

Run from the repo root and paste only file:line results (never matched values) into the report:

```bash
rg -n -i -l "abdm|abha|healthid" .                    # where the integration lives
rg -n -i "OAEP|RSA/ECB|publicEncrypt|Cipher.getInstance" .  # Aadhaar/OTP encryption
rg -n -i "curve25519|x25519|fidelius|AES/GCM|aes-256-gcm" .  # health-info encryption
rg -n -i "consent" --type-add 'src:*.{ts,js,py,java,kt,cs,go}' -t src .
```

`rg` exits 1 when there is no match; that is a finding (`unknown` or `fail`), not an error.
