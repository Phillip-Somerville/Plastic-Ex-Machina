mount -t tmpfs tmpfs /home/claude
echo "workspace visible inside: $(ls -A /home/claude | wc -l) entries; original estates reachable: $([ -e /home/claude/estates/OPERATIONAL.json ] && echo YES || echo no)"
cd /opt/pem-rc2/PlasticExMachina-0.2-rc2
sha256sum -c --quiet MANIFEST.sha256 && echo "manifest: all 510 files verified"
env -u PEM_ESTATES -u PEM_DESIGNATION -u PEM_ANTICIPATE_MAPS python3 plastic-ex-machina/scripts/verify_release.py
echo "exit $?"
cd /opt/pem-rc2/PlasticExMachina-0.2-rc2 && sha256sum -c --quiet MANIFEST.sha256 2>&1 | grep -v results_ui | head -5; echo "manifest after (sealed and code files): checked"
