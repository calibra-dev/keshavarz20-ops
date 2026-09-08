<?php
/**
 * Plugin Name: Keshavarz20 IndexNow Bootstrap
 * Description: One-shot, auditable IndexNow sitemap bootstrap companion for keshavarz20.com. It does not replace the official Microsoft/Bing IndexNow plugin.
 * Version: 1.0.0
 * Author: keshavarz20.com Operations
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const K20_INDEXNOW_BOOTSTRAP_VERSION = '1.0.0';
const K20_INDEXNOW_RESULT_OPTION = 'k20_indexnow_bootstrap_last_result';
const K20_INDEXNOW_HISTORY_OPTION = 'k20_indexnow_bootstrap_history';
const K20_INDEXNOW_CRON_HOOK = 'k20_indexnow_bootstrap_cron';
const K20_INDEXNOW_MAX_URLS_PER_BATCH = 10000;
const K20_INDEXNOW_MAX_SITEMAPS = 100;

function k20_indexnow_active_plugin_file() {
	$active = (array) get_option( 'active_plugins', array() );
	foreach ( $active as $plugin_file ) {
		if ( 0 === strpos( (string) $plugin_file, 'indexnow/' ) ) {
			return (string) $plugin_file;
		}
	}
	return '';
}

function k20_indexnow_get_key_state() {
	$encoded = get_option( 'indexnow-admin_api_key', '' );
	$key = is_string( $encoded ) && '' !== $encoded ? base64_decode( $encoded, true ) : '';
	if ( false === $key ) {
		$key = '';
	}
	$key = is_string( $key ) ? trim( $key ) : '';

	return array(
		'key' => $key,
		'key_present' => (bool) preg_match( '/^[a-z0-9]{32}$/i', $key ),
		'key_marked_valid' => '1' === (string) get_option( 'indexnow-is_valid_api_key', '' ),
		'auto_submission' => '1' === (string) get_option( 'indexnow-auto_submission_enabled', '' ),
	);
}

function k20_indexnow_http_get( $url, $timeout = 30 ) {
	$response = wp_remote_get(
		$url,
		array(
			'timeout' => $timeout,
			'redirection' => 5,
			'user-agent' => 'Keshavarz20-IndexNow-Bootstrap/' . K20_INDEXNOW_BOOTSTRAP_VERSION,
		)
	);

	if ( is_wp_error( $response ) ) {
		return array(
			'ok' => false,
			'http_code' => 0,
			'body' => '',
			'error' => $response->get_error_message(),
		);
	}

	$code = (int) wp_remote_retrieve_response_code( $response );
	return array(
		'ok' => $code >= 200 && $code < 300,
		'http_code' => $code,
		'body' => (string) wp_remote_retrieve_body( $response ),
		'error' => '',
	);
}

function k20_indexnow_extract_locs( $xml_string ) {
	$locs = array();
	$xml_string = (string) $xml_string;
	if ( '' === trim( $xml_string ) ) {
		return $locs;
	}

	if ( function_exists( 'simplexml_load_string' ) ) {
		$previous = libxml_use_internal_errors( true );
		$xml = simplexml_load_string( $xml_string, 'SimpleXMLElement', LIBXML_NOCDATA | LIBXML_NONET );
		libxml_clear_errors();
		libxml_use_internal_errors( $previous );
		if ( false !== $xml ) {
			$nodes = $xml->xpath( '//*[local-name()="loc"]' );
			if ( is_array( $nodes ) ) {
				foreach ( $nodes as $node ) {
					$value = trim( html_entity_decode( (string) $node, ENT_QUOTES | ENT_XML1, 'UTF-8' ) );
					if ( '' !== $value ) {
						$locs[] = $value;
					}
				}
			}
		}
	}

	if ( empty( $locs ) && preg_match_all( '#<loc>\s*(.*?)\s*</loc>#is', $xml_string, $matches ) ) {
		foreach ( $matches[1] as $value ) {
			$value = trim( html_entity_decode( wp_strip_all_tags( $value ), ENT_QUOTES | ENT_XML1, 'UTF-8' ) );
			if ( '' !== $value ) {
				$locs[] = $value;
			}
		}
	}

	return array_values( array_unique( $locs ) );
}

function k20_indexnow_xml_root_name( $xml_string ) {
	if ( preg_match( '#<\s*(sitemapindex|urlset)\b#i', (string) $xml_string, $match ) ) {
		return strtolower( $match[1] );
	}
	return '';
}

function k20_indexnow_same_site_url( $url, $site_host ) {
	$parts = wp_parse_url( $url );
	if ( ! is_array( $parts ) || empty( $parts['host'] ) || empty( $parts['scheme'] ) ) {
		return false;
	}
	if ( ! in_array( strtolower( $parts['scheme'] ), array( 'http', 'https' ), true ) ) {
		return false;
	}
	return strtolower( $parts['host'] ) === strtolower( $site_host );
}

function k20_indexnow_discover_urls( $candidate_sitemaps = array() ) {
	$home = home_url( '/' );
	$home_parts = wp_parse_url( $home );
	$site_host = is_array( $home_parts ) && ! empty( $home_parts['host'] ) ? $home_parts['host'] : '';

	if ( empty( $candidate_sitemaps ) ) {
		$candidate_sitemaps = array(
		home_url( '/sitemap_index.xml' ),
		home_url( '/wp-sitemap.xml' ),
		);
	}

	$queue = array_values( array_unique( array_filter( array_map( 'esc_url_raw', (array) $candidate_sitemaps ) ) ) );
	$seen = array();
	$urls = array();
	$sources = array();

	while ( ! empty( $queue ) && count( $seen ) < K20_INDEXNOW_MAX_SITEMAPS ) {
		$sitemap_url = array_shift( $queue );
		if ( isset( $seen[ $sitemap_url ] ) ) {
			continue;
		}
		$seen[ $sitemap_url ] = true;

		$fetch = k20_indexnow_http_get( $sitemap_url, 45 );
		$source = array(
			'url' => $sitemap_url,
			'http_code' => (int) $fetch['http_code'],
			'root' => '',
			'loc_count' => 0,
			'urls_added' => 0,
		);

		if ( ! $fetch['ok'] ) {
			$source['error'] = $fetch['error'];
			$sources[] = $source;
			continue;
		}

		$root = k20_indexnow_xml_root_name( $fetch['body'] );
		$locs = k20_indexnow_extract_locs( $fetch['body'] );
		$source['root'] = $root;
		$source['loc_count'] = count( $locs );
		$before = count( $urls );

		if ( 'sitemapindex' === $root ) {
			foreach ( $locs as $loc ) {
				if ( k20_indexnow_same_site_url( $loc, $site_host ) && ! isset( $seen[ $loc ] ) ) {
					$queue[] = $loc;
				}
			}
		} elseif ( 'urlset' === $root ) {
			foreach ( $locs as $loc ) {
				if ( k20_indexnow_same_site_url( $loc, $site_host ) ) {
					$urls[ $loc ] = true;
				}
			}
		}

		$source['urls_added'] = count( $urls ) - $before;
		$sources[] = $source;
	}

	ksort( $urls, SORT_STRING );
	return array(
		'urls' => array_keys( $urls ),
		'sources' => $sources,
		'sitemaps_seen' => count( $seen ),
	);
}

function k20_indexnow_submit_batch( $urls, $key ) {
	$home = home_url( '/' );
	$parts = wp_parse_url( $home );
	$host = is_array( $parts ) && ! empty( $parts['host'] ) ? $parts['host'] : '';
	$key_url = home_url( '/' . rawurlencode( $key ) . '.txt' );

	$payload = wp_json_encode(
		array(
			'host' => $host,
			'key' => $key,
			'keyLocation' => $key_url,
			'urlList' => array_values( $urls ),
		),
		JSON_UNESCAPED_SLASHES
	);

	$response = wp_remote_post(
		'https://api.indexnow.org/indexnow',
		array(
			'timeout' => 90,
			'headers' => array(
				'Content-Type' => 'application/json; charset=utf-8',
				'User-Agent' => 'Keshavarz20-IndexNow-Bootstrap/' . K20_INDEXNOW_BOOTSTRAP_VERSION,
			),
			'body' => $payload,
		)
	);

	if ( is_wp_error( $response ) ) {
		return array(
			'ok' => false,
			'http_code' => 0,
			'error' => $response->get_error_message(),
		);
	}

	$code = (int) wp_remote_retrieve_response_code( $response );
	return array(
		'ok' => in_array( $code, array( 200, 202 ), true ),
		'http_code' => $code,
		'error' => in_array( $code, array( 200, 202 ), true ) ? '' : (string) wp_remote_retrieve_response_message( $response ),
	);
}

function k20_indexnow_store_result( $result ) {
	update_option( K20_INDEXNOW_RESULT_OPTION, $result, false );
	$history = get_option( K20_INDEXNOW_HISTORY_OPTION, array() );
	if ( ! is_array( $history ) ) {
		$history = array();
	}
	array_unshift( $history, $result );
	$history = array_slice( $history, 0, 5 );
	update_option( K20_INDEXNOW_HISTORY_OPTION, $history, false );
}

function k20_indexnow_run_bootstrap() {
	$started = gmdate( 'c' );
	$key_state = k20_indexnow_get_key_state();
	$plugin_file = k20_indexnow_active_plugin_file();
	$robots = k20_indexnow_http_get( home_url( '/robots.txt' ), 30 );
	$sitemap_probe = k20_indexnow_http_get( home_url( '/sitemap_index.xml' ), 45 );

	$result = array(
		'ok' => false,
		'version' => K20_INDEXNOW_BOOTSTRAP_VERSION,
		'started_utc' => $started,
		'completed_utc' => null,
		'site' => home_url( '/' ),
		'official_plugin_active' => '' !== $plugin_file,
		'official_plugin_file' => $plugin_file,
		'auto_submission' => (bool) $key_state['auto_submission'],
		'api_key_present' => (bool) $key_state['key_present'],
		'api_key_marked_valid' => (bool) $key_state['key_marked_valid'],
		'key_file_http' => 0,
		'key_file_verified' => false,
		'robots_http' => (int) $robots['http_code'],
		'sitemap_index_http' => (int) $sitemap_probe['http_code'],
		'sitemaps_seen' => 0,
		'sitemap_sources' => array(),
		'discovered_urls' => 0,
		'submitted_urls' => 0,
		'batches' => array(),
		'errors' => array(),
	);

	if ( ! $result['official_plugin_active'] ) {
		$result['errors'][] = 'Official IndexNow plugin is not active.';
	}
	if ( ! $result['auto_submission'] ) {
		$result['errors'][] = 'Official IndexNow automatic submission is not enabled.';
	}
	if ( ! $result['api_key_present'] || ! $result['api_key_marked_valid'] ) {
		$result['errors'][] = 'Official IndexNow API key is missing or not marked valid.';
	}

	if ( $result['api_key_present'] ) {
		$key_url = home_url( '/' . rawurlencode( $key_state['key'] ) . '.txt' );
		$key_fetch = k20_indexnow_http_get( $key_url, 30 );
		$result['key_file_http'] = (int) $key_fetch['http_code'];
		$result['key_file_verified'] = $key_fetch['ok'] && hash_equals( $key_state['key'], trim( (string) $key_fetch['body'] ) );
		if ( ! $result['key_file_verified'] ) {
			$result['errors'][] = 'Public IndexNow key file verification failed.';
		}
	}

	$discovery = k20_indexnow_discover_urls();
	$result['sitemaps_seen'] = (int) $discovery['sitemaps_seen'];
	$result['sitemap_sources'] = $discovery['sources'];
	$result['discovered_urls'] = count( $discovery['urls'] );
	if ( 0 === $result['discovered_urls'] ) {
		$result['errors'][] = 'No same-host public URLs were discovered from sitemap sources.';
	}

	$preflight_ok = $result['official_plugin_active'] && $result['auto_submission'] && $result['api_key_present'] && $result['api_key_marked_valid'] && $result['key_file_verified'] && 200 === $result['robots_http'] && $result['sitemap_index_http'] >= 200 && $result['sitemap_index_http'] < 300 && $result['discovered_urls'] > 0;

	if ( $preflight_ok ) {
		$chunks = array_chunk( $discovery['urls'], K20_INDEXNOW_MAX_URLS_PER_BATCH );
		foreach ( $chunks as $index => $chunk ) {
			$batch = k20_indexnow_submit_batch( $chunk, $key_state['key'] );
			$result['batches'][] = array(
				'batch' => $index + 1,
				'url_count' => count( $chunk ),
				'http_code' => (int) $batch['http_code'],
				'ok' => (bool) $batch['ok'],
				'error' => (string) $batch['error'],
			);
			if ( ! $batch['ok'] ) {
				$result['errors'][] = sprintf( 'IndexNow batch %d failed with HTTP %d.', $index + 1, (int) $batch['http_code'] );
				break;
			}
			$result['submitted_urls'] += count( $chunk );
		}
	}

	$all_batches_ok = ! empty( $result['batches'] );
	foreach ( $result['batches'] as $batch ) {
		if ( empty( $batch['ok'] ) || ! in_array( (int) $batch['http_code'], array( 200, 202 ), true ) ) {
			$all_batches_ok = false;
			break;
		}
	}

	$result['ok'] = $preflight_ok && $all_batches_ok && $result['submitted_urls'] === $result['discovered_urls'];
	$result['completed_utc'] = gmdate( 'c' );
	k20_indexnow_store_result( $result );

	return $result;
}

function k20_indexnow_cron_callback() {
	k20_indexnow_run_bootstrap();
}
add_action( K20_INDEXNOW_CRON_HOOK, 'k20_indexnow_cron_callback' );

function k20_indexnow_activation() {
	if ( ! wp_next_scheduled( K20_INDEXNOW_CRON_HOOK ) ) {
		wp_schedule_single_event( time() + 30, K20_INDEXNOW_CRON_HOOK );
	}
}
register_activation_hook( __FILE__, 'k20_indexnow_activation' );

function k20_indexnow_admin_permission() {
	return current_user_can( 'manage_options' );
}

function k20_indexnow_status_payload() {
	$result = get_option( K20_INDEXNOW_RESULT_OPTION, array() );
	return is_array( $result ) ? $result : array();
}

function k20_indexnow_health_payload() {
	$result = k20_indexnow_status_payload();
	$key_state = k20_indexnow_get_key_state();
	return array(
		'version' => K20_INDEXNOW_BOOTSTRAP_VERSION,
		'site' => home_url( '/' ),
		'official_plugin_active' => '' !== k20_indexnow_active_plugin_file(),
		'auto_submission' => (bool) $key_state['auto_submission'],
		'api_key_present' => (bool) $key_state['key_present'],
		'api_key_marked_valid' => (bool) $key_state['key_marked_valid'],
		'last_result_ok' => ! empty( $result['ok'] ),
		'key_file_http' => isset( $result['key_file_http'] ) ? (int) $result['key_file_http'] : null,
		'key_file_verified' => ! empty( $result['key_file_verified'] ),
		'robots_http' => isset( $result['robots_http'] ) ? (int) $result['robots_http'] : null,
		'sitemap_index_http' => isset( $result['sitemap_index_http'] ) ? (int) $result['sitemap_index_http'] : null,
		'discovered_urls' => isset( $result['discovered_urls'] ) ? (int) $result['discovered_urls'] : 0,
		'submitted_urls' => isset( $result['submitted_urls'] ) ? (int) $result['submitted_urls'] : 0,
		'batch_http_codes' => isset( $result['batches'] ) && is_array( $result['batches'] ) ? array_values( array_map( static function( $batch ) { return isset( $batch['http_code'] ) ? (int) $batch['http_code'] : 0; }, $result['batches'] ) ) : array(),
		'completed_utc' => isset( $result['completed_utc'] ) ? $result['completed_utc'] : null,
	);
}

function k20_indexnow_register_rest_routes() {
	register_rest_route(
		'keshavarz20-indexnow/v1',
		'/bootstrap',
		array(
			'methods' => WP_REST_Server::CREATABLE,
			'callback' => function() {
				return rest_ensure_response( k20_indexnow_run_bootstrap() );
			},
			'permission_callback' => 'k20_indexnow_admin_permission',
		)
	);

	register_rest_route(
		'keshavarz20-indexnow/v1',
		'/status',
		array(
			'methods' => WP_REST_Server::READABLE,
			'callback' => function() {
				return rest_ensure_response( k20_indexnow_status_payload() );
			},
			'permission_callback' => 'k20_indexnow_admin_permission',
		)
	);

	register_rest_route(
		'keshavarz20-indexnow/v1',
		'/health',
		array(
			'methods' => WP_REST_Server::READABLE,
			'callback' => function() {
				return rest_ensure_response( k20_indexnow_health_payload() );
			},
			'permission_callback' => '__return_true',
		)
	);
}
add_action( 'rest_api_init', 'k20_indexnow_register_rest_routes' );
