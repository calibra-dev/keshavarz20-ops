#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p results
scenario="${LAB_SCENARIO:-hpos}"
case "$scenario" in hpos|legacy|upgrade) ;; *) exit 2;; esac
dc(){ docker compose -p "calibra1812_${scenario}" "$@"; }
finalize(){ dc down -v --remove-orphans >/dev/null 2>&1 || true; }
trap finalize EXIT
echo "START real $scenario WordPress/WooCommerce/MariaDB"
dc up -d db wp
for i in $(seq 1 90); do
  if curl -fsS -o /dev/null http://127.0.0.1:18087/wp-login.php; then break; fi
  sleep 3
done
wpcli(){ dc --profile qa run --rm -T cli wp "$@"; }
wpcli core install --url=http://127.0.0.1:18087 --title=Calibra-Lab --admin_user=labadmin --admin_password=lab_only_secret --admin_email=lab@example.test --skip-email
wpcli plugin install woocommerce --activate
wpcli option update woocommerce_currency IRT
wpcli option update timezone_string Asia/Tehran
if [ "$scenario" = "hpos" ]; then wpcli option update woocommerce_custom_orders_table_enabled yes; else wpcli option update woocommerce_custom_orders_table_enabled no; fi
if [ "${PACKAGE_READY:-false}" = "true" ]; then
  bash qa1814/build.sh
  test "$(sha256sum qa1814/package/k20-dashboard/assets/js/admin.js | cut -d" " -f1)" = b38d415ef6a6e9389fff3d6b26a3d3e7621f0be10e67cf21d9b3eb8f82dd4615
  if [ "$scenario" = "upgrade" ]; then
    wpcli plugin install /lab/inputs/Calibra-Dashboard-1.8.9.zip --activate
    wpcli plugin install /lab/qa1814/Calibra-Dashboard-1.8.14.zip --force
    wpcli plugin activate k20-dashboard
  else
    wpcli plugin install /lab/qa1814/Calibra-Dashboard-1.8.14.zip --activate
  fi
  set +e
  wpcli eval-file /lab/scenario.php > "results/$scenario.json"
  status=$?
  set -e
  cat "results/$scenario.json"
  exit "$status"
else
  wpcli eval-file /lab/scenario.php > "results/$scenario-infrastructure.json" || true
  cat "results/$scenario-infrastructure.json"
  echo "BLOCKED: Calibra ZIP not present; infrastructure validation only." >&2
  exit 3
fi
