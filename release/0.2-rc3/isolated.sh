mount -t tmpfs tmpfs /home/claude
echo "workspace visible inside: $(ls -A /home/claude | wc -l) entries; original estates reachable: $([ -e /home/claude/estates/OPERATIONAL.json ] && echo YES || echo no)"
cd /opt/pem-rc3/PlasticExMachina-0.2-rc3
sha256sum -c --quiet MANIFEST.sha256 && echo "manifest: all $(wc -l < MANIFEST.sha256) files verified"
python3 - <<'P'
import re, importlib.metadata as md
pins = [l.split('==') for l in open('plastic-ex-machina/requirements.txt') if '==' in l]
print('installed versions equal the pins:', all(md.version(n) == v.strip() for n, v in pins), [(n, md.version(n)) for n, v in pins if md.version(n) != v.strip()])
P
echo "--- run 1 (full)"; env -u PEM_ESTATES -u PEM_DESIGNATION -u PEM_ANTICIPATE_MAPS python3 plastic-ex-machina/scripts/verify_release.py; echo "exit $?"
echo "--- run 2 (repeat, --no-ui)"; env -u PEM_ESTATES -u PEM_DESIGNATION -u PEM_ANTICIPATE_MAPS python3 plastic-ex-machina/scripts/verify_release.py --no-ui; echo "exit $?"
ls verify-work; sha256sum -c --quiet MANIFEST.sha256 && echo "manifest after both runs: all files still verified"
