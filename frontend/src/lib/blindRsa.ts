// Client-side Blind RSA utilities (Web Crypto SHA-256 + BigInt modular arithmetic)
// Ensures the Credential Issuer never learns the voter's unblinded token serial.

export function modPow(base: bigint, exp: bigint, mod: bigint): bigint {
  let result = 1n;
  let b = ((base % mod) + mod) % mod;
  let e = exp;
  while (e > 0n) {
    if (e & 1n) result = (result * b) % mod;
    e >>= 1n;
    b = (b * b) % mod;
  }
  return result;
}

export function gcd(a: bigint, b: bigint): bigint {
  let x = a, y = b;
  while (y !== 0n) { const t = x % y; x = y; y = t; }
  return x;
}

export function modInverse(a: bigint, m: bigint): bigint {
  let m0 = m, x0 = 0n, x1 = 1n, aa = ((a % m) + m) % m;
  while (aa > 1n) {
    const q = aa / m0;
    [m0, aa] = [aa % m0, m0];
    [x0, x1] = [x1 - q * x0, x0];
  }
  return x1 < 0n ? x1 + m : x1;
}

export function generateTokenSerial(): string {
  const bytes = new Uint8Array(32);
  crypto.getRandomValues(bytes);
  return Array.from(bytes).map((b) => b.toString(16).padStart(2, "0")).join("");
}

export async function hashCredentialMessage(electionId: string, tokenSerial: string, n: bigint): Promise<bigint> {
  const bitLen = n.toString(2).length;
  const targetBytes = Math.floor((bitLen - 8) / 8);
  const encoder = new TextEncoder();
  const seed = encoder.encode(`AMANATVOTE_BLIND_CRED_V1|${electionId}|${tokenSerial}`);
  const out = new Uint8Array(targetBytes);
  let offset = 0, counter = 0;
  while (offset < targetBytes) {
    const buf = new Uint8Array(seed.length + 4);
    buf.set(seed);
    new DataView(buf.buffer).setUint32(seed.length, counter, false);
    const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", buf));
    const take = Math.min(digest.length, targetBytes - offset);
    out.set(digest.subarray(0, take), offset);
    offset += take;
    counter += 1;
  }
  const hex = Array.from(out).map((b) => b.toString(16).padStart(2, "0")).join("");
  let m = BigInt("0x" + hex) % n;
  if (m <= 1n || gcd(m, n) !== 1n) m = (m + 3n) % n;
  return m;
}

export function blindMessage(m: bigint, e: bigint, n: bigint): { blindedHex: string; r: bigint } {
  let r = 0n;
  const byteLen = Math.ceil(n.toString(16).length / 2);
  while (true) {
    const bytes = new Uint8Array(byteLen);
    crypto.getRandomValues(bytes);
    const cand = BigInt("0x" + Array.from(bytes).map((b) => b.toString(16).padStart(2, "0")).join("")) % (n - 2n) + 2n;
    if (gcd(cand, n) === 1n) { r = cand; break; }
  }
  const blinded = (m * modPow(r, e, n)) % n;
  return { blindedHex: blinded.toString(16), r };
}

export function unblindSignature(blindSigHex: string, r: bigint, n: bigint): string {
  const blindSig = BigInt("0x" + blindSigHex);
  const rInv = modInverse(r, n);
  return ((blindSig * rInv) % n).toString(16);
}
