#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
scenario="${LAB_SCENARIO:-hpos}"
case "$scenario" in hpos|legacy|upgrade) ;; *) echo "unknown scenario $scenario"; exit 2;; esac
mkdir -p results
bash qa1815/restore.sh
dc(){ docker compose -p "calibra1815_${scenario}" "$@"; }
finalize(){ dc down -v --remove-orphans >/dev/null 2>&1 || true; }
trap finalize EXIT
echo "Starting isolated Docker WordPress/WooCommerce/MariaDB scenario=$scenario"
dc up -d db wp
ready=0
for i in $(seq 1 90); do
  if curl -fsS -o /dev/null http://127.0.0.1:18087/wp-login.php; then ready=1; break; fi
  sleep 3
done
test "$ready" = 1 || { echo "WordPress not ready"; dc logs --tail=80; exit 3; }
wpcli(){ dc --profile qa run --rm -T cli wp "$@"; }
wpcli core install --url=http://127.0.0.1:18087 --title=Calibra-1815-Lab --admin_user=labadmin --admin_password=lab_only_secret --admin_email=lab@example.test --skip-email
wpcli plugin install woocommerce --activate
wpcli option update woocommerce_currency IRT
wpcli option update timezone_string Asia/Tehran
if [ "$scenario" = hpos ]; then
  wpcli option update woocommerce_custom_orders_table_enabled yes
else
  wpcli option update woocommerce_custom_orders_table_enabled no
fi
if [ "$scenario" = upgrade ]; then
  wpcli plugin install /lab/inputs/Calibra-Dashboard-1.8.13-Pagination-Fix.zip --activate
  wpcli plugin install /lab/inputs/Calibra-Dashboard-1.8.15-City-Catalog-QA-Fixed.zip --force
  wpcli plugin activate k20-dashboard
else
  wpcli plugin install /lab/inputs/Calibra-Dashboard-1.8.15-City-Catalog-QA-Fixed.zip --activate
fi
wpcli plugin status k20-dashboard
set +e
wpcli eval-file /lab/scenario.php > "results/${scenario}-regression.json"
primary=$?
wpcli eval-file /lab/qa1815/city-scenario.php > "results/${scenario}-city-orders.json"
cities=$?
set -e
cat "results/${scenario}-regression.json"
cat "results/${scenario}-city-orders.json"
if [ "$primary" -ne 0 ] || [ "$cities" -ne 0 ]; then
  echo "QA FAIL regression=$primary city_orders=$cities" >&2
  exit 1
fi
echo "QA PASS $scenario"
