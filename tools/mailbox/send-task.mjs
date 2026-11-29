#!/usr/bin/env node
/**
 * send-task.mjs — Arena mailbox signing tool for Jinus 1.1.0
 * Implements docs/JINUS-PLAYBOOK.md §2/§3/§4 (no external dependencies).
 *
 * Identity (private, NEVER in git):
 *   ~/.arena-mailbox/home/agent-identity-private.json  (chmod 600)
 *   { v, createdAt, branch, exchangePrivateJwk, signingPrivateJwk }
 *
 * Public identity (in git):
 *   marketing-app-mailbox-110/agent-identity.json
 *   { v:1, exchange:<SPKI b64>, signing:<SPKI b64>, fingerprint, label, updatedAt }
 *
 * Fingerprint (official, from mailbox.cjs):
 *   sha256( exchangePubSPKI_base64 + "|" + signingPubSPKI_base64 ).hex[0:16]
 *   grouped as xxxx:xxxx:xxxx:xxxx
 *
 * Envelope signing (ECDSA P-256 / SHA-256, IEEE-P1363, base64):
 *   payload = `${id}\n${cmd}\n${canonicalJson(args)}`
 *   canonicalJson = recursive sort_keys, no spaces, non-ASCII raw
 *   (equivalent to Python json.dumps(..., sort_keys=True, separators=(",",":"), ensure_ascii=False))
 *
 * Subcommands:
 *   keygen
 *   fingerprint
 *   verifysanity
 *   identity-public <label> [outPath]
 *   sign <id> <cmd> <argsJSON>
 *   envelope <id> <cmd> <argsJSON> [note] [outPath]
 *   recovery [outPath]   — build Drive recovery file (both JWK + base64-DER)
 */
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execSync } from 'node:child_process';

const HOME_DIR = path.join(os.homedir(), '.arena-mailbox', 'home');
const PRIV_PATH = path.join(HOME_DIR, 'agent-identity-private.json');

function repoRoot() {
  try {
    return execSync('git rev-parse --show-toplevel', { encoding: 'utf8' }).trim();
  } catch {
    return process.cwd();
  }
}

function currentBranch() {
  try {
    return execSync('git rev-parse --abbrev-ref HEAD', { encoding: 'utf8' }).trim();
  } catch {
    return 'arena/e84d42e4-publish-studio';
  }
}

function defaultMailboxDir() {
  return path.join(repoRoot(), 'marketing-app-mailbox-110');
}

function loadPrivate() {
  if (!fs.existsSync(PRIV_PATH)) {
    console.error(`ERROR: private identity not found at ${PRIV_PATH}`);
    console.error('Run: node tools/mailbox/send-task.mjs keygen   (only if no recoverable identity exists)');
    process.exit(1);
  }
  return JSON.parse(fs.readFileSync(PRIV_PATH, 'utf8'));
}

function savePrivate(obj) {
  fs.mkdirSync(HOME_DIR, { recursive: true });
  fs.writeFileSync(PRIV_PATH, JSON.stringify(obj, null, 2) + '\n', { mode: 0o600 });
  try { fs.chmodSync(PRIV_PATH, 0o600); } catch {}
}

function pubSpkiB64FromPrivateJwk(jwk) {
  const priv = crypto.createPrivateKey({ key: jwk, format: 'jwk' });
  const pub = crypto.createPublicKey(priv);
  return pub.export({ format: 'der', type: 'spki' }).toString('base64');
}

function fingerprintFromPubs(exchangeB64, signingB64) {
  const hex = crypto.createHash('sha256').update(`${exchangeB64}|${signingB64}`, 'utf8').digest('hex').slice(0, 16);
  return [hex.slice(0, 4), hex.slice(4, 8), hex.slice(8, 12), hex.slice(12, 16)].join(':');
}

function identityParts(privObj) {
  const exchange = pubSpkiB64FromPrivateJwk(privObj.exchangePrivateJwk);
  const signing = pubSpkiB64FromPrivateJwk(privObj.signingPrivateJwk);
  return { exchange, signing, fingerprint: fingerprintFromPubs(exchange, signing) };
}

function canonicalJson(value) {
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) return '[' + value.map(canonicalJson).join(',') + ']';
  const keys = Object.keys(value).sort();
  return '{' + keys.map((k) => JSON.stringify(k) + ':' + canonicalJson(value[k])).join(',') + '}';
}

function parseArgs(raw) {
  if (raw === undefined || raw === null || raw === '') return {};
  if (typeof raw === 'object') return raw;
  return JSON.parse(raw);
}

function signPayload(id, cmd, argsObj, signingPrivateJwk) {
  const payload = `${id}\n${cmd}\n${canonicalJson(argsObj)}`;
  const priv = crypto.createPrivateKey({ key: signingPrivateJwk, format: 'jwk' });
  const sig = crypto.sign('sha256', Buffer.from(payload, 'utf8'), { key: priv, dsaEncoding: 'ieee-p1363' });
  return sig.toString('base64');
}

const cmd = process.argv[2];

if (cmd === 'keygen') {
  if (fs.existsSync(PRIV_PATH)) {
    console.error(`ERROR: identity already exists at ${PRIV_PATH} — refusing to overwrite.`);
    console.error('Recover from Drive instead (JINUS-PLAYBOOK §3). Move old file away manually if you really need a new key.');
    process.exit(1);
  }
  const mk = () => crypto.generateKeyPairSync('ec', { namedCurve: 'P-256' });
  const ex = mk();
  const sg = mk();
  const branch = currentBranch();
  const obj = {
    v: 1,
    createdAt: new Date().toISOString(),
    branch,
    exchangePrivateJwk: ex.privateKey.export({ format: 'jwk' }),
    signingPrivateJwk: sg.privateKey.export({ format: 'jwk' }),
  };
  savePrivate(obj);
  const { fingerprint } = identityParts(obj);
  console.log(JSON.stringify({ ok: true, branch, fingerprint, privatePath: PRIV_PATH }));
} else if (cmd === 'fingerprint') {
  const privObj = loadPrivate();
  console.log(identityParts(privObj).fingerprint);
} else if (cmd === 'verifysanity') {
  const privObj = loadPrivate();
  // Throws if JWKs are invalid
  const parts = identityParts(privObj);
  // Self-test: sign + verify a probe envelope
  const probeId = 'probe-sanity';
  const probeCmd = 'ping';
  const probeArgs = {};
  const sig = signPayload(probeId, probeCmd, probeArgs, privObj.signingPrivateJwk);
  const pub = crypto.createPublicKey(crypto.createPrivateKey({ key: privObj.signingPrivateJwk, format: 'jwk' }));
  const payload = `${probeId}\n${probeCmd}\n${canonicalJson(probeArgs)}`;
  const okVerify = crypto.verify('sha256', Buffer.from(payload, 'utf8'), { key: pub, dsaEncoding: 'ieee-p1363' }, Buffer.from(sig, 'base64'));
  if (!okVerify) {
    console.error(JSON.stringify({ ok: false, error: 'self-verify failed' }));
    process.exit(1);
  }
  console.log(JSON.stringify({ ok: true, fingerprint: parts.fingerprint, branch: privObj.branch || currentBranch() }));
} else if (cmd === 'identity-public') {
  const label = process.argv[3];
  if (!label) { console.error('Usage: send-task.mjs identity-public <label> [outPath]'); process.exit(1); }
  const outPath = process.argv[4] || path.join(defaultMailboxDir(), 'agent-identity.json');
  const privObj = loadPrivate();
  const { exchange, signing, fingerprint } = identityParts(privObj);
  const pubObj = { v: 1, exchange, signing, fingerprint, label, updatedAt: new Date().toISOString() };
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(pubObj) + '\n');
  console.log(JSON.stringify({ ok: true, fingerprint, outPath }));
} else if (cmd === 'sign') {
  const id = process.argv[3];
  const c = process.argv[4];
  const argsObj = parseArgs(process.argv[5]);
  if (!id || !c) { console.error('Usage: send-task.mjs sign <id> <cmd> <argsJSON>'); process.exit(1); }
  const privObj = loadPrivate();
  console.log(signPayload(id, c, argsObj, privObj.signingPrivateJwk));
} else if (cmd === 'envelope') {
  const id = process.argv[3];
  const c = process.argv[4];
  const argsObj = parseArgs(process.argv[5]);
  const note = process.argv[6] || '';
  const outPath = process.argv[7] || path.join(defaultMailboxDir(), 'inbox', `${id}.json`);
  if (!id || !c) { console.error('Usage: send-task.mjs envelope <id> <cmd> <argsJSON> [note] [outPath]'); process.exit(1); }
  const privObj = loadPrivate();
  const { fingerprint } = identityParts(privObj);
  const sig = signPayload(id, c, argsObj, privObj.signingPrivateJwk);
  const envelope = { v: 1, id, from: fingerprint, cmd: c, args: argsObj, sig };
  if (note) envelope.note = note;
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, JSON.stringify(envelope) + '\n');
  console.log(JSON.stringify({ ok: true, id, cmd: c, from: fingerprint, outPath }));
} else if (cmd === 'recovery') {
  const outPath = process.argv[3] || path.join(repoRoot(), '.recovery-tmp.json');
  const privObj = loadPrivate();
  const { exchange, signing, fingerprint } = identityParts(privObj);
  const derB64 = (jwk) => crypto.createPrivateKey({ key: jwk, format: 'jwk' }).export({ format: 'der', type: 'pkcs8' }).toString('base64');
  const recovery = {
    v: 1,
    createdAt: privObj.createdAt || new Date().toISOString(),
    branch: privObj.branch || currentBranch(),
    fingerprint,
    exchangePrivateJwk: privObj.exchangePrivateJwk,
    signingPrivateJwk: privObj.signingPrivateJwk,
    exchangePrivateDerBase64: derB64(privObj.exchangePrivateJwk),
    signingPrivateDerBase64: derB64(privObj.signingPrivateJwk),
    exchangePublicSpkiBase64: exchange,
    signingPublicSpkiBase64: signing,
  };
  fs.writeFileSync(outPath, JSON.stringify(recovery, null, 2) + '\n', { mode: 0o600 });
  try { fs.chmodSync(outPath, 0o600); } catch {}
  console.log(JSON.stringify({ ok: true, fingerprint, outPath }));
} else {
  console.error('Usage: send-task.mjs <keygen|fingerprint|verifysanity|identity-public|sign|envelope|recovery> [args...]');
  process.exit(1);
}
