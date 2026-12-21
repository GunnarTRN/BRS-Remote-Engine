"""Build the SRS edition from the verified RustDesk/BRS branding baseline."""
from pathlib import Path
import hashlib
import re
import urllib.request

ROOT = Path.cwd()
HOST = "sotecno.mx:22116"
RELAY = "sotecno.mx:22117"
PUBLIC_KEY = "cPBM5MvuxmdU6o9Z+Jr+wTa6uoi0f4oS6yV5NgqqiE8="
SVG_SHA = "c6397ce40fc0ae89e0210fa0091ed03e1853b060f539e67e91be1cbaec724483"
PNG_SHA = "6a9d4fa06e013df005ff956272f564312890079a183b8bfdbb6ebdcc62534f93"

# The private BRS consent extension is deliberately not part of this new
# edition. Authentication remains the unmodified upstream password/consent flow.
client = (ROOT / "src/client.rs").read_text(encoding="utf-8")
assert "BRS client consent unavailable" not in client
assert not (ROOT / "src/brs_consent.rs").exists()
changed = []
roots = ["src", "flutter/lib", "flutter/windows", "libs/hbb_common/src", "libs/portable"]
extensions = {".rs", ".dart", ".cpp", ".h", ".rc", ".toml", ".manifest"}
for name in roots:
    for path in (ROOT / name).rglob("*"):
        if not path.is_file() or path.suffix not in extensions:
            continue
        old = path.read_text(encoding="utf-8-sig")
        new = old.replace("Burzam Remote Support", "Sotecno Remote Support")
        new = new.replace("Burzam.BRS", "Sotecno.SRS")
        new = new.replace("BRS", "SRS").replace("brs-", "srs-")
        new = new.replace("brs.exe", "srs.exe")
        if new != old:
            path.write_text(new, encoding="utf-8")
            changed.append(str(path.relative_to(ROOT)))

config = ROOT / "libs/hbb_common/src/config.rs"
text = config.read_text(encoding="utf-8")
assert 'RwLock::new("SRS".to_owned())' in text
text, n = re.subn(r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]+\];',
                 'pub const RENDEZVOUS_SERVERS: &[&str] = &["' + HOST + '"];', text)
assert n == 1
text, n = re.subn(r'pub const RS_PUB_KEY: &str = "[^"]+";',
                 'pub const RS_PUB_KEY: &str = "' + PUBLIC_KEY + '";', text)
assert n == 1
config.write_text(text, encoding="utf-8")

# Stop automatic update checks in the SRS user interface. MSI delivery is manual.
main = ROOT / "flutter/lib/main.dart"
text = main.read_text(encoding="utf-8")
assert "checkUpdate();" in text
main.write_text(text.replace("checkUpdate();", "// SRS: updates delivered manually as MSI."),
                encoding="utf-8")

# Keep the upstream ID and temporary-password widgets in their original order.
home = ROOT / "flutter/lib/desktop/pages/desktop_home_page.dart"
text = home.read_text(encoding="utf-8")
old = "child: loadLogo(),"
assert text.count(old) == 1
text = text.replace(old, """child: Column(children: [
          Container(
            margin: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: const Color(0xfff4f7fa),
              borderRadius: BorderRadius.circular(8)),
            child: Image.asset('assets/sotecno-logo.png',
              width: 230, height: 42, fit: BoxFit.contain,
              semanticLabel: 'Sotecno')),
          const Text('Sotecno Remote Support',
            textAlign: TextAlign.center),
          const Padding(
            padding: EdgeInsets.only(top: 5, bottom: 8),
            child: Text('SRS · Canal independiente',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 11))),
        ]),""", 1)
# Give ID/password enough width for readable credentials and clipboard buttons.
text = text.replace("width: isIncomingOnly ? 280.0 : 200.0,",
                    "width: isIncomingOnly ? 320.0 : 280.0,")
assert "buildIDBoard(context)" in text and "buildPasswordBoard(context)" in text
home.write_text(text, encoding="utf-8")

# Canonical Sotecno navy and red, retaining the existing contrast of text/surfaces.
for name in ["flutter/lib/common.dart", "flutter/lib/consts.dart",
             "flutter/lib/desktop/pages/desktop_home_page.dart",
             "flutter/lib/desktop/pages/server_page.dart"]:
    path = ROOT / name
    text = path.read_text(encoding="utf-8")
    text = text.replace("0xff17648d", "0xff15394f").replace("0xFF17648D", "0xFF15394F")
    text = text.replace("0xff70b9ff", "0xff77b7db").replace("0xFF70B9FF", "0xFF77B7DB")
    path.write_text(text, encoding="utf-8")

# Preserve upstream attribution; only change Windows product/company identity.
runner = ROOT / "flutter/windows/runner/Runner.rc"
text = runner.read_text(encoding="utf-8")
text = text.replace("SRS Remote Engine", "SRS - Sotecno Remote Support")
text = text.replace('"Burzam"', '"Sotecno"')
runner.write_text(text, encoding="utf-8")
portable = ROOT / "libs/portable/Cargo.toml"
text = portable.read_text(encoding="utf-8")
text = text.replace('ProductName = "SRS Remote Engine"',
                    'ProductName = "SRS - Sotecno Remote Support"')
text = text.replace('FileDescription = "SRS Remote Engine"',
                    'FileDescription = "SRS - Sotecno Remote Support"')
text = text.replace("SRS modifications © 2026 Burzam", "SRS modifications © 2026 Sotecno")
portable.write_text(text, encoding="utf-8")

for url, dest, digest in [
    ("https://sotecno.mx/assets/sotecno-logo.svg", "flutter/assets/sotecno-logo.svg", SVG_SHA),
    ("https://sotecno.mx/sotecno-logo.png", "flutter/assets/sotecno-logo.png", PNG_SHA),
]:
    data = urllib.request.urlopen(url, timeout=30).read()
    assert hashlib.sha256(data).hexdigest() == digest, "Official logo changed"
    (ROOT / dest).write_bytes(data)
# Existing Flutter icon.svg slot: official full vector mark, no generated substitute.
(ROOT / "flutter/assets/icon.svg").write_bytes(
    (ROOT / "flutter/assets/sotecno-logo.svg").read_bytes())

# Namespace and channel invariants checked before compiling.
for value in ['RwLock::new("SRS".to_owned())', HOST, PUBLIC_KEY]:
    assert value in config.read_text(encoding="utf-8")
assert "rs-ny.rustdesk.com" not in re.search(
    r"pub const RENDEZVOUS_SERVERS[^;]+;", config.read_text(encoding="utf-8")).group(0)
(ROOT / "SRS_DERIVATIVE.md").write_text(
    "# Sotecno Remote Support 1.0.0\n\n"
    "Engine base: RustDesk OSS 1.4.9 and the verified BRS branding patch stack.\n"
    "SRS uses its own application namespace, Windows service, profiles, IPC and server data.\n"
    "The private BRS enrollment/consent extension is not included in SRS.\n"
    "Upstream password verification, transport encryption and signature verification remain intact.\n"
    f"Self-hosted ID server: {HOST}; relay: {RELAY}.\n"
    "Official Sotecno wordmark is preserved; Windows icon derives from its red E glyph.\n"
    "Automatic update notifications are disabled; install updates manually via MSI.\n"
    "RustDesk and applicable third-party components retain their licenses, including GNU AGPL v3.\n"
    "Corresponding source and build inputs accompany this release.\n", encoding="utf-8")
print("SRS identity, classic ID/password home, branding and self-host defaults prepared")
print("Changed baseline files:", len(changed))
