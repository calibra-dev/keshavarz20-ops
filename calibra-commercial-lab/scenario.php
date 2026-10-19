<?php
if (!defined('WP_CLI') || !defined('ABSPATH')) { exit(2); }
$checks = [];
$check = static function ($name,$ok,$details=[]) use (&$checks) { $checks[]=['name'=>$name,'pass'=>(bool)$ok,'details'=>$details]; };
$check('wordpress_installed',is_multisite()===false);
$check('woocommerce_active',class_exists('WooCommerce') && function_exists('wc_create_order'));
$hpos = class_exists('Automattic\\WooCommerce\\Utilities\\OrderUtil') && \\Automattic\\WooCommerce\\Utilities\\OrderUtil::custom_orders_table_usage_is_enabled();
$check('hpos_setting', $hpos === (get_option('woocommerce_custom_orders_table_enabled') === 'yes'), ['hpos'=>$hpos]);
$plugin = defined('K20D_VERSION') && K20D_VERSION === '1.8.12';
$check('calibra_exact_version', $plugin);
if ($plugin) {
  $admin=get_user_by('login','labadmin');
  wp_set_current_user((int)$admin->ID);
  $p=new WC_Product_Simple();
  $p->set_name('Synthetic Test Product');
  $p->set_regular_price('1000000');
  $p->set_status('publish');
  $p->save();
  $o=wc_create_order();
  $o->add_product($p,1);
  $o->set_currency('IRT');
  $o->set_billing_country('IR');
  $o->set_billing_state('THR');
  $o->set_status('completed');
  $o->calculate_totals();
  $o->save();
  $check('woocommerce_order_saved', (float)wc_get_order($o->get_id())->get_total()===1000000.0);
  $req=new WP_REST_Request('GET','/k20-dashboard/v1/snapshot');
  $req->set_param('section','kpis'); $req->set_param('range',0);
  $response=rest_do_request($req);
  $data=$response->get_data();
  $check('calibra_rest_kpi_200',$response->get_status()===200,['http'=>$response->get_status()]);
  $check('calibra_has_revenue',isset($data['data']['revenue_today']),['data_keys'=>array_keys($data['data']??[])]);
}
echo json_encode(['checks'=>$checks,'passed'=>count(array_filter($checks,fn($x)=>$x['pass'])),'failed'=>count(array_filter($checks,fn($x)=>!$x['pass'])),'hpos'=>$hpos,'php'=>PHP_VERSION,'wp'=>get_bloginfo('version'),'wc'=>defined('WC_VERSION')?WC_VERSION:null],JSON_UNESCAPED_SLASHES|JSON_PRETTY_PRINT)."\n";
if (count(array_filter($checks,fn($x)=>!$x['pass']))) { exit(1); }
