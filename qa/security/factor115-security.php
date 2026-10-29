<?php
if (!defined('ABSPATH') || !defined('WP_CLI') || !WP_CLI) exit(1);
if (!function_exists('wp_delete_user')) require_once ABSPATH.'wp-admin/includes/user.php';
if (!defined('K20_FACTOR_PRIVATE_DIR')) define('K20_FACTOR_PRIVATE_DIR', sys_get_temp_dir().'/calibra-factor-security-qa');
$pass=0; $fail=0;
$check=function($ok,$label) use (&$pass,&$fail) {if($ok){$pass++;WP_CLI::log("SEC_PASS ".$label);} else {$fail++;WP_CLI::warning("SEC_FAIL ".$label);}};
wp_set_current_user(0);
$check(!K20F_Authorization::can_manage(),'anon_cannot_manage');
$check(!K20F_Authorization::can_settings(),'anon_cannot_settings');
foreach(['/k20-factor/v1/documents','/k20-factor/v1/settings','/k20-factor/v1/customers','/k20-factor/v1/reports'] as $path){
 $response=rest_do_request(new WP_REST_Request('GET',$path));
 $check(in_array($response->get_status(),[401,403],true),'anon_rest_'.$path);
}
if(!function_exists('wp_delete_user')) require_once ABSPATH.'wp-admin/includes/user.php';
$shop=wp_create_user('cf_qa_manager_'.wp_rand(1000,99999),wp_generate_password(32),'cf_mgr_'.wp_rand(1000,99999).'@example.test');
if(!is_wp_error($shop)){
 (new WP_User($shop))->set_role('shop_manager');
 wp_set_current_user($shop);
 $check(K20F_Authorization::can_manage(),'shop_manager_can_manage_documents');
 $check(!K20F_Authorization::can_settings(),'shop_manager_cannot_settings');
 $check(K20F_Authorization::can_lookup_customers(),'shop_manager_customer_lookup');
 wp_set_current_user(1);wp_delete_user($shop);
}
wp_set_current_user(1);
$normal=wc_create_order(['status'=>'pending']);
$check($normal instanceof WC_Order,'nonfactor_order_fixture');
if($normal instanceof WC_Order){
 $request=new WP_REST_Request('GET','/k20-factor/v1/documents/'.$normal->get_id());
 $request->set_param('id',$normal->get_id());
 $p=K20F_Authorization::can_manage_document($request);
 $check(is_wp_error($p)&&$p->get_error_data()['status']===404,'nonfactor_id_not_readable');
 $normal->delete(true);
}
$order=wc_create_order(['status'=>'pending','created_via'=>'calibra-factor']);
if(!$order instanceof WC_Order){$check(false,'factor_order_fixture');}
else {
 $line=new WC_Order_Item_Fee();
 $line->set_name('Security test payment line');
 $line->set_amount(10000); $line->set_total(10000); $line->set_tax_status('none');
 $order->add_item($line); $order->calculate_totals();
 $check($order->needs_payment(),'fixture_has_nonzero_payable_total');
 $token=K20F_Security::new_public_token();
 $meta=['_k20f_document'=>'1','_k20f_kind'=>'invoice','_k20f_document_number'=>'SEC-QA-'.$order->get_id(),
  '_k20f_public_token_hash'=>K20F_Security::token_hash($token),
  '_k20f_public_token_enc'=>K20F_Security::encrypt($token),
  '_k20f_expires_at'=>time()+7200,'_k20f_expiry_hours'=>2,'_k20f_revision'=>1,'_k20f_send_mode'=>'draft'];
 foreach($meta as $key=>$value)$order->update_meta_data($key,$value);
 $order->save(); $old=$order->get_order_key();$url=$order->get_checkout_payment_url(false);
 wp_set_current_user(0);
 $request=new WP_REST_Request('GET','/k20-factor/v1/documents/'.$order->get_id()); $request->set_param('id',$order->get_id());
 $check(is_wp_error(K20F_Authorization::can_manage_document($request)),'anon_document_id_denied');
 $r=rest_do_request(new WP_REST_Request('GET','/k20-factor/v1/documents/'.$order->get_id()));
 $check(in_array($r->get_status(),[401,403],true),'anon_document_rest_denied');
 $r=rest_do_request(new WP_REST_Request('POST','/k20-factor/v1/documents/'.$order->get_id().'/mark-paid'));
 $check(in_array($r->get_status(),[401,403],true),'anon_mark_paid_denied');
 wp_set_current_user(1);
 $renew=K20F_Order_Service::renew_link($order->get_id(),3,1);
 $fresh=wc_get_order($order->get_id());
 $check(!is_wp_error($renew),'renew_operation');
 if(!is_wp_error($renew)){
  $check($fresh->get_meta('_k20f_public_token_hash',true)!==K20F_Security::token_hash($token),'outer_token_rotated');
  $check($fresh->needs_payment(),'renewed_document_still_payable');
  $check($fresh->get_order_key()!==$old,'old_woocommerce_order_key_revoked');
  $has_key=new ReflectionMethod('K20F_Public','request_has_valid_order_key');
  $_GET['key']=$old;
  $check(!$has_key->invoke(null,$fresh),'old_order_key_rejected_by_plugin_auth');
  unset($_GET['key']);
  $check($fresh->get_checkout_payment_url(false)!==$url,'old_native_payment_url_revoked');
 }
 $basic="%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n";
 $encoded=str_replace('/Type /Catalog','/Type /Catalog /J#61vaScript 2 0 R',$basic);
 $valid=K20F_PDF::store($fresh,$basic);
 $check(!is_wp_error($valid),'basic_pdf_accepted');
 $check(is_wp_error(K20F_PDF::store($fresh,'not a PDF')),'non_pdf_rejected');
 $check(is_wp_error(K20F_PDF::store($fresh,str_replace('/Type /Catalog','/Type /Catalog /JavaScript 2 0 R',$basic))),'plain_active_pdf_rejected');
 $mal=K20F_PDF::store($fresh,$encoded);
 $check(is_wp_error($mal),'hex_encoded_active_pdf_rejected');
 $del=K20F_PDF::delete_for_order($fresh);
 if(!is_wp_error($del))$fresh->save();
 $fresh->delete(true);
}
WP_CLI::log('SEC_QA_SUMMARY pass='.$pass.' fail='.$fail);
if($fail) WP_CLI::warning('SEC_QA_RELEASE_BLOCKED');
