import { chromium } from 'playwright';
import { v4 as uuidv4 } from 'uuid';
const ANONYMOUS_ACTOR = {
    actor_type: 'anonymous',
    provenance: 'anonymous',
    role: null,
    environment_id: null,
    environment_class: null,
};
export class BrowserManager {
    static instance;
    browser = null;
    sessions = new Map();
    constructor() { }
    static getInstance() {
        if (!BrowserManager.instance) {
            BrowserManager.instance = new BrowserManager();
        }
        return BrowserManager.instance;
    }
    async ensureBrowser() {
        if (!this.browser) {
            this.browser = await chromium.launch({ headless: true });
        }
        return this.browser;
    }
    async openSession(url, options = {}) {
        const browser = await this.ensureBrowser();
        const context = await browser.newContext({
            viewport: options.viewport || { width: 1280, height: 720 },
            userAgent: 'Mozilla/5.0 (Forge MCP Server; Browser Observation)',
            ignoreHTTPSErrors: true,
        });
        const page = await context.newPage();
        try {
            if (options.authenticate) {
                await options.authenticate(page);
            }
            await page.goto(url, { waitUntil: options.wait_until || 'networkidle' });
        }
        catch (error) {
            // Tear down the context so a failed authenticated open never leaves a dangling,
            // partially-authenticated session behind.
            await context.close().catch(() => undefined);
            throw error;
        }
        const sessionId = uuidv4();
        const session = {
            id: sessionId,
            context,
            page,
            url,
            createdAt: new Date(),
            actor: options.actor ?? ANONYMOUS_ACTOR,
        };
        this.sessions.set(sessionId, session);
        return session;
    }
    async getSession(sessionId) {
        return this.sessions.get(sessionId);
    }
    getBrowserVersion() {
        return {
            name: 'chromium',
            version: this.browser?.version() ?? 'unknown',
        };
    }
    async closeSession(sessionId) {
        const session = this.sessions.get(sessionId);
        if (session) {
            await session.context.close();
            this.sessions.delete(sessionId);
            return true;
        }
        return false;
    }
    async shutdown() {
        for (const id of this.sessions.keys()) {
            await this.closeSession(id);
        }
        if (this.browser) {
            await this.browser.close();
            this.browser = null;
        }
    }
}
