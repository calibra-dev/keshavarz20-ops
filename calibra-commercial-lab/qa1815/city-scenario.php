<?php
/** Synthetic 1.8.15 city additions QA for disposable WP/WC Docker ONLY. */
if (!defined('WP_CLI') || !defined('ABSPATH')) { exit(2); }
$checks = [];
$assert = static function (string $name, bool $ok, array $details = []) use (&$checks): void {
    $checks[] = ['name' => $name, 'pass' => $ok, 'details' => $details];
};
try {
    $admin = get_user_by('login', 'labadmin');
    if (!$admin) { throw new RuntimeException('Missing lab admin'); }
    wp_set_current_user((int)$admin->ID);
    $p = new WC_Product_Simple();
    $p->set_name('Synthetic city regression test item');
    $p->set_regular_price('1234567');
    $p->set_status('publish');
    $p->save();
    $make = static function (string $state, string $city, int $total, string $status) use ($p): WC_Order {
        $o = wc_create_order();
        if (is_wp_error($o)) throw new RuntimeException($o->get_error_message());
        $o->add_product($p, 1, ['subtotal'=>$total,'total'=>$total]);
        $o->set_currency('IRT');
        $o->set_billing_country('IR');
        $o->set_billing_state($state);
        $o->set_billing_city($city);
        $o->set_date_created(time()-600);
        $o->set_status($status);
        $o->calculate_totals();
        $o->save();
        return $o;
    };
    $a=$make('MKZ','غرق آباد',1234567,'completed');
    $b=$make('GIL','آستانه اشرفیه',2345678,'completed');
    $c=$make('MKZ','قورچی باشی',700000,'cancelled');
    $request=new WP_REST_Request('GET','/k20-dashboard/v1/snapshot');
    $request->set_param('section','regional');
    $request->set_param('range',0);
    $response=rest_do_request($request);
    $assert('regional_http_200',$response->get_status()===200,['http'=>$response->get_status()]);
    $payload=$response->get_data();
    $data=$payload['data']??[];
    $prov=$data['provinces']??[];
    $byCode=[];
    foreach($prov as $row){if(isset($row['code']))$byCode[$row['code']]=$row;}
    $find=static function (string $code,string $name) use ($byCode): ?array {
      foreach(($byCode[$code]['cities']??[]) as $city){if(trim((string)($city['name']??''))===$name)return $city;}
      return null;
    };
    $mkz=$find('IR-01','غرق آباد');
    $gil=$find('IR-02','آستانه اشرفیه');
    $cancel=$find('IR-01','قورچی باشی');
    $assert('new_city_markazi_attributed',is_array($mkz),['city'=>$mkz]);
    $assert('new_city_gilan_attributed',is_array($gil),['city'=>$gil]);
    $assert('new_city_markazi_orders',is_array($mkz)&&(int)($mkz['orders']??0)===1,['orders'=>$mkz['orders']??null]);
    $assert('new_city_gilan_orders',is_array($gil)&&(int)($gil['orders']??0)===1,['orders'=>$gil['orders']??null]);
    $assert('new_city_markazi_revenue',is_array($mkz)&&abs((float)($mkz['revenue']??0)-1234567)<0.01);
    $assert('new_city_gilan_revenue',is_array($gil)&&abs((float)($gil['revenue']??0)-2345678)<0.01);
    $assert('cancelled_new_city_excluded',$cancel===null||((int)($cancel['orders']??0)===0),['city'=>$cancel]);
    $assert('provinces_include_new_sales',isset($byCode['IR-01'],$byCode['IR-02']) && (float)($byCode['IR-01']['revenue']??0)>=1234567 && (float)($byCode['IR-02']['revenue']??0)>=2345678);
    $assert('both_test_orders_saved',($a->get_id()>0)&&($b->get_id()>0));
} catch (Throwable $e) {
    $assert('runtime_exception',false,['type'=>get_class($e),'message'=>$e->getMessage()]);
}
$failed=count(array_filter($checks,static fn($x)=>!$x['pass']));
echo json_encode(['source'=>'Disposable WordPress/WooCommerce Docker city tests','checks'=>$checks,'passed'=>count($checks)-$failed,'failed'=>$failed,'php'=>PHP_VERSION,'wp'=>get_bloginfo('version'),'wc'=>defined('WC_VERSION')?WC_VERSION:null],JSON_PRETTY_PRINT|JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES)."\n";
if($failed)exit(1);
