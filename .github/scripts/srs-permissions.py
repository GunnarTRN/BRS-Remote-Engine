"""Apply after prepare-srs.py; compile twice with SRS_ROLE=receiver/controller."""
from pathlib import Path
import os
import sys

root = Path(sys.argv[1]).resolve()
role = os.environ.get('SRS_ROLE')
if role not in ('receiver', 'controller'):
    raise SystemExit('SRS_ROLE must be receiver or controller')
changed = {}
path = root / 'libs/hbb_common/src/config.rs'
text = path.read_text()
if role == 'controller':
    old = 'RwLock::new("SRS".to_owned())'
    assert text.count(old) == 1
    text = text.replace(old, 'RwLock::new("SRSConsole".to_owned())', 1)
for name, build_role in [('is_incoming_only', 'receiver'), ('is_outgoing_only', 'controller')]:
    old = f'pub fn {name}() -> bool {{\n'
    assert text.count(old) == 1
    text = text.replace(old, old + f'    if option_env!("SRS_ROLE") == Some("{build_role}") {{ return true; }}\n', 1)
old = '    pub fn get_option(k: &str) -> String {\n'
assert text.count(old) == 2  # Config and LocalConfig have separate getters.
new = old + '''        if matches!(option_env!("SRS_ROLE"), Some("receiver") | Some("controller")) {
            if option_env!("SRS_ROLE") == Some("controller") {
                match k {
                    "allow-websocket" => return "Y".to_owned(),
                    "api-server" => return "https://sotecno.mx".to_owned(),
                    "allow-insecure-tls-fallback" => return "N".to_owned(),
                    _ => {}
                }
            }
            match k {
                "custom-rendezvous-server" => return "sotecno.mx:22116".to_owned(),
                "relay-server" => return "sotecno.mx:22117".to_owned(),
                "key" => return "cPBM5MvuxmdU6o9Z+Jr+wTa6uoi0f4oS6yV5NgqqiE8=".to_owned(),
                "direct-server" | "enable-lan-discovery" => return "N".to_owned(),
                _ => {}
            }
        }
'''
text = text.replace(old, new, 1)
changed[path] = text

path = root / 'src/client.rs'
text = path.read_text()
text += '''
// Per-target Windows-logon-session grant; separate from peer passwords/profiles.
#[cfg(target_os = "windows")]
fn srs_connection_grant(peer: &str) -> Option<String> {
    use winapi::um::wincred::{CredReadW, CredFree, CRED_TYPE_GENERIC, PCREDENTIALW};
    let name: Vec<u16> = format!("Burzam/BRS/SRS/ConnectionGrant/{}", peer)
        .encode_utf16().chain(std::iter::once(0)).collect();
    let mut credential: PCREDENTIALW = std::ptr::null_mut();
    unsafe {
        if CredReadW(name.as_ptr(), CRED_TYPE_GENERIC, 0, &mut credential) == 0 {
            return None;
        }
        let result = if (*credential).CredentialBlobSize == 64 && !(*credential).CredentialBlob.is_null() {
            String::from_utf8(std::slice::from_raw_parts((*credential).CredentialBlob, 64).to_vec()).ok()
        } else { None };
        CredFree(credential as *mut _);
        result
    }
}
#[cfg(not(target_os = "windows"))]
fn srs_connection_grant(_peer: &str) -> Option<String> { None }
'''
old = '        debug_assert!(peer == interface.get_id());'
new = '''        // Only an authorized BRS request supplies a short-lived per-target grant.
        // It is a separate credential, never the BRS application-session token.
        let srs_grant;
        let token = if option_env!("SRS_ROLE") == Some("controller") {
            if !(6..=16).contains(&peer.len()) || !peer.bytes().all(|b| b.is_ascii_digit()) {
                bail!("SRS requires a numeric client ID");
            }
            srs_grant = srs_connection_grant(peer).unwrap_or_default();
            if srs_grant.len() != 64 || !srs_grant.bytes().all(|b| b.is_ascii_hexdigit()) {
                bail!("Open the SRS connection from BRS Technician");
            }
            srs_grant.as_str()
        } else { token };
        debug_assert!(peer == interface.get_id());'''
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '        if interface.is_force_relay() || conn.is_err() {'
new = '        if option_env!("SRS_ROLE") == Some("controller") || interface.is_force_relay() || conn.is_err() {'
assert text.count(old) == 1
text = text.replace(old, new, 1)
changed[path] = text

path = root / 'Cargo.toml'
text = path.read_text()
old = 'winapi = { version = "0.3", features = [\n'
assert text.count(old) == 1
changed[path] = text.replace(old, old + '    "wincred",\n', 1)

path = root / 'src/rendezvous_mediator.rs'
text = path.read_text()
for declaration in ['Some(rendezvous_message::Union::PunchHole(ph)) => {',
                    'Some(rendezvous_message::Union::FetchLocalAddr(fla)) => {']:
    assert text.count(declaration) == 1
    text = text.replace(declaration, declaration + '''
                // The receiver is served exclusively through the authorized SRS relay.
                if option_env!("SRS_ROLE") == Some("receiver") { return Ok(()); }
''', 1)
changed[path] = text

for path, text in changed.items():
    path.write_text(text)
(root / 'SRS_DERIVATIVE.md').write_text((root / 'SRS_DERIVATIVE.md').read_text() +
    f'\nSRS 1.1.0 role: {role}. Receiver-only and centrally authorized controller builds.\n'
    'Peer password checks and native transport cryptography remain unchanged.\n')
print('Prepared receiver/controller restrictions; compilation and functional validation pending')
