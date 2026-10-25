<?php
/**
 * End-to-end commercial smoke suite. ONLY the disposable lab containers.
 * Each run creates synthetic orders, no production database or customer data.
 */
if (!defined('WP_CLI') || !defined('ABSPATH')) { exit(2); }

$checks = [];
$assert = static function (string $name, bool $ok, array $details = []) use (&$checks): void {
    $checks[] = ['name' => $name, 'pass' => $ok, 'details' => $details];
};
$rest = static function (string $section): array {
    $request = new WP_REST_Request('GET', '/k20-dashboard/v1/snapshot');
    $request->set_param('section', $section);
    $request->set_param('range', 0);
    $response = rest_do_request($request);
    return ['http' => $response->get_status(), 'data' => $response->get_data()];
};
$make_product = static function (int $price): WC_Product_Simple {
    $p = new WC_Product_Simple();
    $p->set_name('Calibra test product ' . $price);
    $p->set_regular_price((string) $price);
    $p->set_status('publish');
    $p->save();
    return $p;
};
$make_order = static function (WC_Product $p, int $total, string $state, string $city, string $status): WC_Order {
    $order = wc_create_order();
    if (is_wp_error($order)) { throw new RuntimeException($order->get_error_message()); }
    $order->add_product($p, 1, ['subtotal' => $total, 'total' => $total]);
    $order->set_currency('IRT');
    $order->set_billing_country('IR');
    $order->set_billing_state($state);
    $order->set_billing_city($city);
    $order->set_date_created(time() - 3600);
    $order->set_status($status);
    $order->calculate_totals();
    $order->save();
    return $order;
};

try {
    add_filter('pre_wp_mail', static fn() => true, 1000);
    $assert('wordpress_installed', !is_multisite());
    $assert('woocommerce_active', class_exists('WooCommerce') && function_exists('wc_create_order'));
    $actual_hpos = class_exists('Automattic\\WooCommerce\\Utilities\\OrderUtil') &&
        \Automattic\WooCommerce\Utilities\OrderUtil::custom_orders_table_usage_is_enabled();
    $declared_hpos = get_option('woocommerce_custom_orders_table_enabled') === 'yes';
    $assert('order_storage_mode_matches', $actual_hpos === $declared_hpos, ['hpos' => $actual_hpos]);
    $assert('calibra_exact_version', defined('K20D_VERSION') && K20D_VERSION === '1.8.15');

    wp_set_current_user(0);
    $guest = $rest('kpis');
    $assert('guest_rejected', in_array($guest['http'], [401, 403], true), ['http' => $guest['http']]);
    $admin = get_user_by('login', 'labadmin');
    if (!$admin) { throw new RuntimeException('Synthetic lab administrator missing'); }
    wp_set_current_user((int)$admin->ID);

    $p1 = $make_product(1000000);
    $p2 = $make_product(2000000);
    $o1 = $make_order($p1, 1000000, 'THR', 'Tehran', 'completed');
    $o2 = $make_order($p2, 2000000, 'ESF', 'Isfahan', 'completed');
    $cancelled = $make_order($p1, 700000, 'THR', 'Tehran', 'cancelled');
    $refund = wc_create_refund([
        'amount' => 500000,
        'reason' => 'Synthetic refund for Calibra release QA',
        'order_id' => $o2->get_id(),
        'refund_payment' => false,
        'restock_items' => false,
    ]);
    $assert('refund_created', !is_wp_error($refund) && $refund instanceof WC_Order_Refund);

    $o2 = wc_get_order($o2->get_id());
    $cancelled = wc_get_order($cancelled->get_id());
    $source_net = (float)$o1->get_total() + (float)$o2->get_total() - (float)$o2->get_total_refunded();
    $assert('authoritative_net_is_2500000', abs($source_net - 2500000.0) < 0.01,
        ['woocommerce_net' => $source_net]);
    $assert('cancelled_is_nonzero_test_order', (float)$cancelled->get_total() === 700000.0);

    $kpi = $rest('kpis');
    $assert('admin_kpis_http200', $kpi['http'] === 200, ['http' => $kpi['http']]);
    $k = $kpi['data']['data'] ?? [];
    $actual_net = array_key_exists('revenue_today', $k) ? (float)$k['revenue_today'] : null;
    $assert('financial_net_matches_woocommerce',
        $actual_net !== null && abs($actual_net - $source_net) < 0.01,
        ['woocommerce_net' => $source_net, 'calibra_net' => $actual_net]);
    $assert('paid_orders_excludes_cancelled', isset($k['paid_orders']) && (int)$k['paid_orders'] === 2,
        ['paid_orders' => $k['paid_orders'] ?? null]);
    $assert('refund_exposed_without_double_counting',
        isset($k['revenue_refunded']) && abs((float)$k['revenue_refunded'] - 500000) < 0.01,
        ['calibra_refunded' => $k['revenue_refunded'] ?? null]);

    $region = $rest('regional');
    $assert('admin_regional_http200', $region['http'] === 200, ['http' => $region['http']]);
    $g = $region['data']['data'] ?? [];
    $region_net = isset($g['total_revenue']) ? (float)$g['total_revenue'] : null;
    $assert('regional_net_matches_woocommerce',
        $region_net !== null && abs($region_net - $source_net) < 0.01,
        ['woocommerce_net' => $source_net, 'region_net' => $region_net]);
    $assert('regional_has_31_provinces', isset($g['provinces']) && count($g['provinces']) === 31);
    $assert('api_excludes_raw_customer_order_data',
        !isset($kpi['data']['orders']) && !isset($region['data']['orders']));

    // Isolated security/permission regression: only synthetic users and orders.
    $request_as = static function (int $user_id, string $method, string $path, array $params = []): int {
        wp_set_current_user($user_id);
        $request = new WP_REST_Request($method, $path);
        foreach ($params as $key => $value) {
            $request->set_param($key, $value);
        }
        return (int) rest_do_request($request)->get_status();
    };
    $subscriber_id = wp_create_user('calibra_lab_subscriber', 'lab-only-password', 'subscriber@example.test');
    if (is_wp_error($subscriber_id)) {
        throw new RuntimeException('Could not create synthetic subscriber: ' . $subscriber_id->get_error_message());
    }
    (new WP_User($subscriber_id))->set_role('subscriber');
    $manager_id = wp_create_user('calibra_lab_manager', 'lab-only-password', 'manager@example.test');
    if (is_wp_error($manager_id)) {
        throw new RuntimeException('Could not create synthetic shop manager: ' . $manager_id->get_error_message());
    }
    (new WP_User($manager_id))->set_role('shop_manager');

    $protected = [
        ['GET', '/k20-dashboard/v1/snapshot', ['section' => 'kpis']],
        ['GET', '/k20-dashboard/v1/analytics', ['start' => '2026-01-01', 'end' => '2026-01-30']],
        ['GET', '/k20-dashboard/v1/detail/order/' . $o1->get_id(), []],
        ['GET', '/k20-dashboard/v1/drilldown', ['metric' => 'revenue_today', 'range' => 0]],
        ['GET', '/k20-dashboard/v1/report', []],
        ['GET', '/k20-dashboard/v1/server', []],
        ['GET', '/k20-dashboard/v1/diagnostics', []],
        ['GET', '/k20-dashboard/v1/order-notifier/poll', []],
        ['POST', '/k20-dashboard/v1/order-notifier/ack', ['token' => 'not-a-real-token']],
        ['POST', '/k20-dashboard/v1/order-notifier/preview', []],
        ['POST', '/k20-dashboard/v1/server-renewal', ['date' => '2026-01-01']],
    ];
    foreach ($protected as $case) {
        [$method, $path, $params] = $case;
        $guest_code = $request_as(0, $method, $path, $params);
        $subscriber_code = $request_as((int)$subscriber_id, $method, $path, $params);
        $assert('rest_guest_denied_' . $method . '_' . basename($path),
            in_array($guest_code, [401, 403], true), ['http' => $guest_code, 'route' => $path]);
        $assert('rest_subscriber_denied_' . $method . '_' . basename($path),
            in_array($subscriber_code, [401, 403], true), ['http' => $subscriber_code, 'route' => $path]);
    }
    $manager_kpi = $request_as((int)$manager_id, 'GET', '/k20-dashboard/v1/snapshot', ['section' => 'kpis']);
    $assert('shop_manager_can_read_kpis', $manager_kpi === 200, ['http' => $manager_kpi]);
    $manager_diagnostics = $request_as((int)$manager_id, 'GET', '/k20-dashboard/v1/diagnostics');
    $assert('shop_manager_cannot_read_admin_diagnostics', $manager_diagnostics === 403,
        ['http' => $manager_diagnostics]);
    $admin_id = (int)$admin->ID;
    $missing_cursor = $request_as($admin_id, 'GET', '/k20-dashboard/v1/snapshot',
        ['section' => 'recent_orders', 'range' => 0, 'page' => 2]);
    $assert('pagination_without_cursor_rejected', $missing_cursor === 400, ['http' => $missing_cursor]);
    wp_set_current_user($admin_id);

    // Repeatable, bounded synthetic load. This is NOT a 100,000-order benchmark.
    $bulk_count = 201;
    $unit_value = 1000;
    $seed_start = microtime(true);
    for ($i = 0; $i < $bulk_count; ++$i) {
        $order = wc_create_order();
        if (is_wp_error($order)) {
            throw new RuntimeException('Could not create synthetic bulk order');
        }
        $order->add_product($p1, 1, ['subtotal' => $unit_value, 'total' => $unit_value]);
        $order->set_currency('IRT');
        $order->set_billing_country('IR');
        $order->set_billing_state(($i % 2) === 0 ? 'THR' : 'ESF');
        $order->set_billing_city(($i % 2) === 0 ? 'Tehran' : 'Isfahan');
        $order->set_date_created(time() - 3600);
        $order->set_status('completed');
        $order->calculate_totals();
        $order->save();
    }
    $seed_seconds = round(microtime(true) - $seed_start, 3);
    $expected_net = $source_net + $bulk_count * $unit_value;
    $kpi_start = microtime(true);
    $after_kpi = $rest('kpis');
    $kpi_seconds = round(microtime(true) - $kpi_start, 3);
    $actual = $after_kpi['data']['data']['revenue_today'] ?? null;
    $assert('bulk_201_kpi_http200', $after_kpi['http'] === 200, ['http' => $after_kpi['http']]);

    // Differential diagnosis: cached response vs forced calculation vs invalidated generation.
    $before_bulk_key = $kpi['cache_hit'] ?? 'unknown';
    $generation_before = get_option('k20d_cache_generation', 'unset');
    $calibra = new K20_Dashboard_Data();
    $forced_before = $calibra->get_section('kpis', 0, true);
    $force_actual = $forced_before['data']['revenue_today'] ?? null;
    $region_forced = $calibra->get_section('regional', 0, true);
    $force_region_net = $region_forced['data']['total_revenue'] ?? null;
    $lookup_key = 'k20d_lookup_health_' . K20D_VERSION;
    $lookup_before = get_transient($lookup_key);
    $calibra->invalidate_cache();
    $generation_after = get_option('k20d_cache_generation', 'unset');
    $after_recheck = $rest('kpis');
    $after_invalidation = $after_recheck['data']['data']['revenue_today'] ?? null;
    $region_recheck = $rest('regional');
    $region_after_invalidation = $region_recheck['data']['data']['total_revenue'] ?? null;
    global $wpdb;
    $lookups = $wpdb->get_row("SELECT COUNT(*) AS order_rows,
      COALESCE(SUM(CASE WHEN status IN ('wc-processing','wc-completed') THEN total_sales ELSE 0 END),0) AS source_sum,
      COALESCE(SUM(CASE WHEN parent_id > 0 THEN total_sales ELSE 0 END),0) AS refund_rows_sum,
      MIN(date_created) AS earliest, MAX(date_created) AS latest
      FROM {$wpdb->prefix}wc_order_stats", ARRAY_A);
    $orders_raw = wc_get_orders(['limit' => -1, 'type' => 'shop_order','status'=>['processing','completed','cancelled'], 'return'=>'objects']);
    $crud_revenue_sum = 0.0;
    $crud_statuses = [];
    foreach ($orders_raw as $one) {
      $st = $one->get_status();
      $crud_statuses[$st] = ($crud_statuses[$st] ?? 0) + 1;
      if (in_array($st, ['processing', 'completed'], true)) {
        $crud_revenue_sum += $one->get_total() - $one->get_total_refunded();
      }
    }
    $diagnostics = [
      'requested_scenario' => getenv('LAB_SCENARIO') ?: '',
      'previous_initial_cache_hit' => $before_bulk_key,
      'cache_hit_before' => $after_kpi['data']['cache_hit'] ?? null,
      'source_before' => $after_kpi['data']['source'] ?? null,
      'cache_generation_before' => $generation_before,
      'cache_generation_after' => $generation_after,
      'lookup_health_before' => $lookup_before,
      'forced_kpi' => $force_actual,
      'forced_region' => $force_region_net,
      'after_invalidation_kpi' => $after_invalidation,
      'after_invalidation_region' => $region_after_invalidation,
      'after_invalidation_cache_hit' => $after_recheck['data']['cache_hit'] ?? null,
      'after_invalidation_source' => $after_recheck['data']['source'] ?? null,
      'order_count' => count($orders_raw),
      'status_counts' => $crud_statuses,
      'crud_order_net_total' => $crud_revenue_sum,
      'stats_lookup_table' => $lookups,
      'wc_currency' => get_woocommerce_currency(),
    ];
    [$calibra_start, $calibra_end] = (static function () {
      $tz = wp_timezone();
      $oldest = wc_get_orders(['limit'=>1,'type'=>'shop_order','parent'=>0,'orderby'=>'date','order'=>'ASC','return'=>'objects']);
      $first = isset($oldest[0]) ? $oldest[0]->get_date_created()->date('Y-m-d 00:00:00') : current_datetime()->format('Y-m-d 00:00:00');
      return [(new DateTimeImmutable($first,$tz))->getTimestamp(), current_datetime()->getTimestamp()];
    })();

    // Investigate unstable page boundaries where 100+ orders have close/same timestamps.
    $all_completed = wc_get_orders([
      'limit' => -1, 'status' => ['completed'], 'type' => 'shop_order', 'orderby' => 'date',
      'order' => 'DESC', 'return' => 'ids'
    ]);
    $paged_ids = [];
    $page_sizes = [];
    for ($page_no = 1; $page_no <= 4; ++$page_no) {
      $batch = wc_get_orders([
        'limit' => 100, 'page' => $page_no, 'paginate' => true,
        'type' => 'shop_order', 'parent' => 0, 'status' => ['completed'],
        'date_created' => $calibra_start . '...' . $calibra_end,
        'orderby' => 'ID', 'order' => 'DESC', 'return' => 'objects'
      ]);
      $ids = is_object($batch) && isset($batch->orders)
        ? array_map(static fn($o) => $o->get_id(), $batch->orders) : [];
      $page_sizes[] = count($ids);
      foreach($ids as $id) { $paged_ids[] = $id; }
      if (count($ids) < 100) break;
    }
    $dups = array_values(array_unique(array_diff_assoc($paged_ids, array_unique($paged_ids))));
    $missing = array_values(array_diff(array_map('intval',$all_completed), $paged_ids));
    $assert('pagination_order_ids_unique_and_complete', count($dups) === 0 && count($missing) === 0 && count($all_completed) === count($paged_ids) && count(array_unique($paged_ids)) === count($paged_ids), ['pagination' => [
        'full_count' => count($all_completed), 'paged_count' => count($paged_ids),
        'unique_paged_count' => count(array_unique($paged_ids)),
        'duplicates' => $dups, 'missing_count' => count($missing),
        'missing_examples' => array_slice($missing,0,10),
        'page_sizes' => $page_sizes
    ]]);

    $assert('diagnostic_witness_recorded', true, ['diagnostics' => $diagnostics]);

    $assert('bulk_201_financial_match', $actual !== null && abs((float)$actual - $expected_net) < 0.01,
        ['expected' => $expected_net, 'actual' => $actual]);
    $assert('bulk_201_kpi_under_20s', $kpi_seconds <= 20.0,
        ['seconds' => $kpi_seconds, 'seed_seconds' => $seed_seconds]);
    $reg_start = microtime(true);
    $after_regional = $rest('regional');
    $reg_seconds = round(microtime(true) - $reg_start, 3);
    $regional_total = $after_regional['data']['data']['total_revenue'] ?? null;
    $assert('bulk_201_region_http200', $after_regional['http'] === 200,
        ['http' => $after_regional['http']]);
    $assert('bulk_201_region_financial_match',
        $regional_total !== null && abs((float)$regional_total - $expected_net) < 0.01,
        ['expected' => $expected_net, 'actual' => $regional_total]);
    $assert('bulk_201_region_under_20s', $reg_seconds <= 20.0, ['seconds' => $reg_seconds]);

} catch (Throwable $error) {
    $assert('no_uncaught_runtime_exception', false,
        ['exception_type' => get_class($error), 'exception_message' => $error->getMessage()]);
}
$failed = count(array_filter($checks, static fn($x) => !$x['pass']));
echo json_encode([
    'source' => 'REAL disposable WordPress WooCommerce MariaDB (WP-CLI)',
    'checks' => $checks,
    'passed' => count($checks) - $failed,
    'failed' => $failed,
    'hpos' => $actual_hpos ?? null,
    'php' => PHP_VERSION,
    'wp' => get_bloginfo('version'),
    'wc' => defined('WC_VERSION') ? WC_VERSION : null,
], JSON_UNESCAPED_SLASHES | JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE) . "\n";
if ($failed) { exit(1); }
