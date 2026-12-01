<?php

namespace DrupalMcp\Browser\Tools;

use DrupalMcp\Browser\Adapter\BrowserAdapter;
use DrupalMcp\Browser\Adapter\AdapterException;
use DrupalMcp\Browser\Support\Envelope;
use Mcp\Attribute\Schema;

class OpenPageSession {
    private BrowserAdapter $adapter;

    public function __construct(BrowserAdapter $adapter) {
        $this->adapter = $adapter;
    }

    public function execute(
        #[Schema(description: "Target URL to open.")]
        string $url,
        #[Schema(description: "Navigation wait condition: load, domcontentloaded, networkidle, or commit.")]
        ?string $wait_until = 'networkidle',
        #[Schema(description: "Viewport width in pixels.")]
        ?int $width = 1280,
        #[Schema(description: "Viewport height in pixels.")]
        ?int $height = 720
    ): array {
        $parsed = parse_url($url);
        $scheme = strtolower($parsed['scheme'] ?? '');
        if ($scheme !== 'http' && $scheme !== 'https') {
            return Envelope::error('INVALID_ARGUMENT', "Invalid URL scheme '{$scheme}': only http and https are permitted.", 'Use an http or https URL.', ['tool' => 'open_page_session']);
        }
        $host = strtolower($parsed['host'] ?? '');
        if ($host === '169.254.169.254' || str_starts_with($host, '169.254.') || $host === 'metadata.google.internal') {
            return Envelope::error('SECURITY_VIOLATION', 'Access to link-local metadata addresses is prohibited.', 'Target a valid project host.', ['tool' => 'open_page_session']);
        }

        try {
            $res = $this->adapter->command('open_session', [
                'url'        => $url,
                'wait_until' => $wait_until ?? 'networkidle',
                'width'      => $width ?? 1280,
                'height'     => $height ?? 720,
            ]);
            return Envelope::ok(
                "Opened session {$res['session_id']} at $url",
                [$res],
                ['returned' => 1, 'total' => 1],
                ['tool' => 'open_page_session']
            );
        } catch (AdapterException $e) {
            return Envelope::error('ENV_NOT_READY', $e->getMessage(), 'Ensure Node.js and Playwright are installed', ['tool' => 'open_page_session']);
        } catch (\Exception $e) {
            return Envelope::error('UNEXPECTED_ERROR', $e->getMessage(), 'Check server logs', ['tool' => 'open_page_session']);
        }
    }
}
