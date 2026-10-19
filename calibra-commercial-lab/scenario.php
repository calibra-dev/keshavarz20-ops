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
    $assert('wordpress_installed', !is_multisite());
    $assert('woocommerce_active', class_exists('WooCommerce') && function_exists('wc_create_order'));
    $actual_hpos = class_exists('Automattic\\WooCommerce\\Utilities\\OrderUtil') &&
        \Automattic\WooCommerce\Utilities\OrderUtil::custom_orders_table_usage_is_enabled();
    $declared_hpos = get_option('woocommerce_custom_orders_table_enabled') === 'yes';
    $assert('order_storage_mode_matches', $actual_hpos === $declared_hpos, ['hpos' => $actual_hpos]);
    $assert('calibra_exact_version', defined('K20D_VERSION') && K20D_VERSION === '1.8.12');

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
